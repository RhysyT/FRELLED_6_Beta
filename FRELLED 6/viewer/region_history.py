"""Human-readable, append-only operation histories. No settings restoration or UI."""
from datetime import datetime, timezone
from functools import wraps
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
import threading

import bpy

from . import project_folder
_lock = threading.RLock()
FIELDS = {
    'map': ('scaling','minimum','maximum','stretch','image_palette','reverse','brightness','contrast','display','opacity'),
    'contour': ('scaling','minimum','maximum','spacing','step','factor','thickness','palette','reverse','colour','colour_by','colour_range'),
    'renzogram': ('scaling','level','thickness','palette','colour','colour_range'),
    'surface': ('scaling','minimum','maximum','spacing','step','factor','palette','reverse','colour','display','iso_opacity'),
    'segmentation': ('filepath','palette','colour','display','iso_opacity'),
    'survey': ('survey','survey_format','survey_band','dataset','image_palette','reverse','invert','brightness','contrast','display','opacity'),
    'axes': ('label_size','line_width','colour','coordinate_mode','angular_offset','distance','distance_unit','use_systemic','hubble'),
}
LABELS = {'image_palette':'colour_scheme','palette':'colour_scheme','colour':'single_colour_rgb',
          'filepath':'segmentation_fits_file','dataset':'custom_hips_dataset','sky':'sky_coordinates',
          'iso_opacity':'opacity',
          'scaling':'data_scaling','minimum':'minimum','maximum':'maximum','stretch':'colour_stretch'}


def timestamp():
    return datetime.now(timezone.utc).isoformat(timespec='seconds').replace('+00:00','Z')


def filename(name):
    safe = re.sub(r'[<>:"/\\|?*\x00-\x1f]', '_', name).rstrip(' .')[:120] or 'Region'
    if safe != name:
        safe += '--'+hashlib.sha256(name.encode('utf-8')).hexdigest()[:12]
    return safe


def append(name, category, entry, root=None):
    """Keep a valid JSON document, replacing it atomically after a durable write."""
    if category not in ('maps','queries'): raise ValueError('Unknown region history category.')
    with _lock:
        root = root or project_folder.output_directory(bpy.context.scene, 'Regions')
        path = root/(filename(name)+'_'+category+'.json')
        if path.exists():
            content = json.loads(path.read_text(encoding='utf-8'))
            if content.get('region') != name:
                # Windows filenames ignore case. Keep distinct Blender names distinct.
                path = root/(filename(name)+'--'+hashlib.sha256(name.encode('utf-8')).hexdigest()[:12]+'_'+category+'.json')
                content = json.loads(path.read_text(encoding='utf-8')) if path.exists() else None
        else: content = None
        if content is None: content = dict(schema_version=1, region=name, category=category, history=[])
        if (content.get('schema_version') != 1 or content.get('region') != name or
                content.get('category') != category or not isinstance(content.get('history'),list)):
            raise ValueError('Existing history has an unrecognised format: '+str(path))
        content['history'].append(entry)
        text = json.dumps(content, indent=2, ensure_ascii=False, allow_nan=False)+'\n'
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=root, prefix='.history-', suffix='.tmp', delete=False) as stream:
                temporary = Path(stream.name)
                stream.write(text); stream.flush(); os.fsync(stream.fileno())
            os.replace(temporary,path)
        finally:
            if temporary is not None and temporary.exists(): temporary.unlink()
        return path


def analysis_settings(scene):
    p = scene.frelled_analysis
    from . import header_editor
    return dict(fits_file=bpy.path.abspath(p.filepath), rest_frequency=p.rest_frequency,
                spectral_coordinates=p.convention, sky_coordinates=p.sky,
                header_override=header_editor.record_for(scene, bpy.path.abspath(p.filepath)) if p.filepath else None)


def properties(props, fields):
    result = {}
    for name in fields:
        value = getattr(props,name)
        prop = props.bl_rna.properties[name]
        if prop.type == 'ENUM':
            item = prop.enum_items.get(value)
            value = dict(value=value, label=item.name if item else value)
        elif getattr(prop,'is_array',False): value = list(value)
        if name == 'filepath': value = bpy.path.abspath(value)
        result[LABELS.get(name,name)] = value
    return result


def map_parameters(scene, key):
    from . import mapping, survey_catalog
    p = getattr(scene.frelled_mapping,key.lower())
    family = mapping.SPEC[key][2]
    values = properties(p,FIELDS[family])
    if family in ('contour','surface'):
        values.pop('factor' if p.spacing=='ADD' else 'step')
    if family in ('contour','surface','renzogram','segmentation') and p.palette != 'SINGLE':
        values.pop('single_colour_rgb')
    if family == 'survey':
        values['survey_product'] = survey_catalog.product(p)
        if p.survey != 'CUSTOM': values.pop('custom_hips_dataset')
        if p.survey_format == 'RGB': values.pop('survey_band')
    return dict(analysis=analysis_settings(scene), map=values)


def write_records(scene, names, category, operation, parameters, when=None, state='completed'):
    # Casual internal analysis has no external history until a project is declared.
    if category == 'maps' and not scene.frelled_project.directory:
        return []
    errors = []
    when = when or timestamp()
    for name in dict.fromkeys(names):
        try:
            append(name,category,dict(timestamp_utc=when, operation=operation,
                state=state, parameters=parameters[name] if isinstance(parameters,PerRegion) else parameters),
                root=project_folder.output_directory(scene, 'Regions'))
        except Exception as exc:
            message = 'Region history could not be saved for '+name+': '+str(exc)
            print('FRELLED:',message)
            errors.append(message)
    if errors:
        props = scene.frelled_mapping if category=='maps' else scene.frelled_queries
        props.status += ' '+ ' '.join(errors)
    return errors


class PerRegion(dict):
    """Distinguish region-specific parameters from a shared parameter dictionary."""


def map_operation(key=None, submitted=False):
    def decorate(function):
        @wraps(function)
        def recorded(context,*args,**kwargs):
            if not context.scene.frelled_project.directory:
                return function(context,*args,**kwargs)
            from . import regions, mapping
            product = key or (args[0] if args else kwargs['key'])
            names = [owner.name for owner in regions.selected(context)]
            when = timestamp()
            try: parameters = map_parameters(context.scene,product)
            except Exception as exc: parameters = None; error = str(exc)
            result = function(context,*args,**kwargs)
            if parameters is not None:
                write_records(context.scene,names,'maps',mapping.SPEC[product][1],parameters,when,
                              'submitted' if submitted else 'completed')
            else:
                message = 'Region history could not capture map parameters: '+error
                context.scene.frelled_mapping.status += ' '+message
                print('FRELLED:',message)
            return result
        return recorded
    return decorate


def basic_query(scene, names, settings, links=None, appearance=None, source=None):
    p = scene.frelled_queries
    values = dict(settings)
    values.update(field_of_view=p.fov, field_of_view_units=p.fov_units,
                  import_catalogue_objects=appearance is not None)
    if p.images and p.image_server=='CUSTOM': values['custom_hips_dataset']=scene.frelled_mapping.survey.dataset
    params = dict(analysis=analysis_settings(scene), query=values)
    if source: params['analysis']['fits_file']=source[0]
    if appearance: params['marker_appearance']=appearance
    per_region = PerRegion()
    for name in names:
        per_region[name]=dict(params)
        if links is not None: per_region[name]['external_links']=links.get(name,[])
    return write_records(scene,names,'queries','Basic external query',per_region,state='submitted')


def advanced_query(scene, request, entries, apply=False, refresh=False, record=False):
    action = request['action']
    if action == 'DOWNLOAD':
        from . import catalogue_services
        params = PerRegion()
        for owner,bounds,field in entries:
            if owner is None: continue
            params[owner.name] = dict(analysis=analysis_settings(scene), query=request['spec'],
                action='Update and download' if refresh else 'Download',
                adql=request['spec']['adql'] if request['spec'].get('expert') else catalogue_services.builder(request['spec'],field),
                field_of_view=scene.frelled_queries.fov, field_of_view_units=scene.frelled_queries.fov_units)
    elif action == 'EVALUATE' and (apply or record):
        params = PerRegion()
        for session in request['sessions']:
            match = next((s for s in scene.frelled_catalogues.sessions if s.result_id==session['id']),None)
            if match is None or match.is_cursor or match.owner is None: continue
            manifest = json.loads(Path(session['manifest']).read_text(encoding='utf-8'))
            values = dict(analysis=analysis_settings(scene), action='Apply markers' if apply else 'Update cached query',
                catalogue=dict(provider=manifest['provider'],table=manifest['table'],adql=manifest['adql']),
                query=session['settings'], suppression=request['suppression'])
            params.setdefault(match.owner.name,dict(catalogues=[]))['catalogues'].append(values)
    else: return
    if params:
        errors=write_records(scene,list(params),'queries','Advanced external query',params,state='submitted')
        if errors: scene.frelled_catalogues.status+=' '+' '.join(errors)
