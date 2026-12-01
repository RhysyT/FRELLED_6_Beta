"""Native advanced-catalogue interface and transactional worker lifecycle."""
from . import runtime_locations
import atexit
from contextlib import contextmanager
from functools import wraps
import json
from pathlib import Path
import time
from uuid import uuid4
import webbrowser

import bpy
from bpy.props import (BoolProperty,CollectionProperty,EnumProperty,FloatProperty,
                       IntProperty,PointerProperty,StringProperty)
import numpy as np
from astropy.table import Table, MaskedColumn

from . import catalogue_results as science, catalogue_services as services
from . import coordinates, navigation, navigation_coordinates, query_footprint, query_links
from . import query_import, query_markers, region_axes, regions, survey_science, project_folder
from .process_tree import ProcessTree

ROOT=Path(__file__).resolve().parents[1]
DIALOG_WIDTH=1200
active=None
_DIALOG_REGIONS={}
ROLE_FIELDS=('ra','dec','name','id','prefix','type','spectral','brightness','aliases')
MAP_FIELDS=(*ROLE_FIELDS,'sky_frame','ra_unit','dec_unit','spectral_kind','spectral_unit',
            'spectral_frame','brightness_kind','brightness_key')
RULE_FIELDS=('id','parent','stage','kind','logic','column','op','value','upper','unit','region_range','auto_values')
ENUM_SERVICES=[(k,v['label'],'Query published catalogue tables') for k,v in services.SERVICES.items()]
ENUM_PRESETS=[('CUSTOM','Custom database','Choose a service and table yourself')]+[(k,v['label'],'Use a documented catalogue preset') for k,v in services.PRESETS.items()]
_ENUM_COLUMNS=[]
_PREVIEW_CACHE={}
_PREVIEW_HOLD=0
_SORT_ITEM_CACHE={}
QUERY_PROGRESS='Query in progress, please wait...\nQuery will continue in the background if this window is closed.'

@contextmanager
def hold_preview():
    global _PREVIEW_HOLD
    _PREVIEW_HOLD+=1
    try: yield
    finally: _PREVIEW_HOLD-=1

def suspend_preview(function):
    @wraps(function)
    def call(*args,**kwargs):
        with hold_preview(): return function(*args,**kwargs)
    return call
UNIT_OPTIONS={
    'ra_unit': [('', 'Column unit', 'Use the column unit, or degrees if absent'),
                ('deg','Degrees','Angles in degrees'),('hourangle','Hours','Right ascension in hours'),
                ('rad','Radians','Angles in radians'),('arcmin','Arcminutes','Angles in arcminutes'),
                ('arcsec','Arcseconds','Angles in arcseconds')],
    'dec_unit': [('', 'Column unit', 'Use the column unit, or degrees if absent'),
                 ('deg','Degrees','Angles in degrees'),('rad','Radians','Angles in radians'),
                 ('arcmin','Arcminutes','Angles in arcminutes'),('arcsec','Arcseconds','Angles in arcseconds')],
    'spectral_unit': [('', 'Column unit', 'Use the column unit, or km/s if absent'),
                      ('km/s','km/s','Kilometres per second'),('m/s','m/s','Metres per second'),
                      ('cm/s','cm/s','Centimetres per second')],
    'spectral_frame': [('', 'Not specified', 'No reference frame specified'),
                       ('heliocentric','Heliocentric','Relative to the Sun'),
                       ('barycentric','Barycentric','Relative to the Solar System barycentre'),
                       ('topocentric','Topocentric','Relative to the observer'),
                       ('geocentric','Geocentric','Relative to the centre of the Earth'),
                       ('lsrk','LSR (kinematic)','Kinematic local standard of rest'),
                       ('lsrd','LSR (dynamic)','Dynamic local standard of rest'),
                       ('galactocentric','Galactocentric','Relative to the Galactic centre')],
}
CHOICE_ITEMS={field:[(value or 'AUTO',label,description,i) for i,(value,label,description) in enumerate(options)]+
             [('CUSTOM','Custom','Enter a value below',len(options))] for field,options in UNIT_OPTIONS.items()}
RULE_UNITS=(('', 'Column unit', 'Use values in the unit supplied by the catalogue'),
            ('mag','Magnitudes','Astronomical magnitudes'),
            ('Jy','Jy','Janskys'),('mJy','mJy','Millijanskys'),('uJy','µJy','Microjanskys'),
            ('deg','Degrees','Angles in degrees'),('rad','Radians','Angles in radians'),
            ('hourangle','Hours','Angles in hours'),('arcmin','Arcminutes','Angles in arcminutes'),
            ('arcsec','Arcseconds','Angles in arcseconds'),
            ('km/s','km/s','Kilometres per second'),('m/s','m/s','Metres per second'),
            ('Hz','Hz','Hertz'),('kHz','kHz','Kilohertz'),('MHz','MHz','Megahertz'),('GHz','GHz','Gigahertz'),
            ('m','m','Metres'),('cm','cm','Centimetres'),('mm','mm','Millimetres'),
            ('um','µm','Micrometres'),('nm','nm','Nanometres'),('Angstrom','Å','Angstroms'))
RULE_UNIT_CATEGORIES={'magnitude':(1,), 'flux':(2,3,4), 'angle':(5,6,7,8,9),
                      'velocity':(10,11), 'frequency':(12,13,14,15),
                      'wavelength':(16,17,18,19,20,21)}
_RULE_UNIT_ITEM_CACHE={}


def rule_column(rule,context):
    if not context or not context.scene: return None
    return next((c for c in context.scene.frelled_catalogues.columns if c.name==rule.column),None)


def rule_unit_category(col):
    if col is None: return ''
    unit=(col.unit or '').lower().replace(' ',''); ucd=(col.ucd or '').lower(); name=col.name.lower()
    if 'mag' in unit or 'phot.mag' in ucd or 'mag' in name: return 'magnitude'
    if 'jy' in unit or 'phot.flux' in ucd or 'flux' in name: return 'flux'
    if 'em.freq' in ucd or unit.endswith('hz'): return 'frequency'
    if 'em.wl' in ucd or unit in ('m','cm','mm','um','nm','angstrom','å'): return 'wavelength'
    if 'spect.dopplerveloc' in ucd or unit in ('km/s','m/s','cm/s'): return 'velocity'
    if 'pos.' in ucd or unit in ('deg','rad','hourangle','arcmin','arcsec'): return 'angle'
    return ''


def rule_unit_items(rule,context):
    col=rule_column(rule,context)
    category=rule_unit_category(col) if col and col.unit else ''
    cache_key=(category,col.unit if col else '',rule.unit)
    if cache_key in _RULE_UNIT_ITEM_CACHE: return _RULE_UNIT_ITEM_CACHE[cache_key]
    selected={0,*RULE_UNIT_CATEGORIES.get(category,())}
    # Keep saved uncommon units visible even when the column metadata changes.
    selected.update(i for i,(value,_,_) in enumerate(RULE_UNITS) if value==rule.unit)
    items=[]
    for i in sorted(selected):
        value,label,description=RULE_UNITS[i]
        if i==0:
            label=col.unit if col and col.unit else 'No unit'
            description='Use the raw catalogue column values'+(' in '+col.unit if col and col.unit else ' (no unit supplied)')
        items.append((value or 'COLUMN',label,description,i))
    items.append(('CUSTOM','Custom','Enter another physical unit below',len(RULE_UNITS)))
    _RULE_UNIT_ITEM_CACHE[cache_key]=items
    return items


def rule_unit_get(rule):
    if rule.custom_unit: return len(RULE_UNITS)
    return next((i for i,(unit,_,_) in enumerate(RULE_UNITS) if unit==rule.unit),len(RULE_UNITS))


def rule_unit_set(rule,value):
    rule.custom_unit=value==len(RULE_UNITS)
    if not rule.custom_unit: rule.unit=RULE_UNITS[value][0]


def rule_stage_changed(rule,context):
    if not context or not context.scene or rule.kind!='GROUP': return
    p=context.scene.frelled_catalogues
    descendants={rule.id}
    while True:
        added={child.id for child in p.rules if child.parent in descendants}
        if added<=descendants: break
        descendants.update(added)
    for child in p.rules:
        if child.id in descendants and child.id!=rule.id and child.stage!=rule.stage:
            child.stage=rule.stage


def choice_get(field):
    def get(p):
        if p.get(field+'_custom',False): return len(UNIT_OPTIONS[field])
        value=getattr(p,'map_'+field).strip().lower()
        return next((i for i,(unit,_,_) in enumerate(UNIT_OPTIONS[field]) if unit==value),len(UNIT_OPTIONS[field]))
    return get


def choice_set(field):
    def set(p,value):
        p[field+'_custom']=value==len(UNIT_OPTIONS[field])
        if not p[field+'_custom']: setattr(p,'map_'+field,UNIT_OPTIONS[field][value][0])
    return set

def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))

def mapping(p):
    return {k:getattr(p,'map_'+k) for k in MAP_FIELDS}


def mapping_column_search(p, context, edit_text):
    """Keep mapping choices in the order supplied by the catalogue table."""
    query = edit_text.casefold()
    return [c.name for c in p.columns if query in c.name.casefold()]

def rules(p):
    return [{k:getattr(r,k) for k in RULE_FIELDS} for r in p.rules]

@suspend_preview
def set_mapping(p,values):
    defaults=dict(sky_frame='icrs',ra_unit='',dec_unit='',spectral_kind='REDSHIFT',
                  spectral_unit='',spectral_frame='',brightness_kind='MAGNITUDE',brightness_key='')
    for name in MAP_FIELDS: setattr(p,'map_'+name,values.get(name,defaults.get(name,'')))
    for field in UNIT_OPTIONS: p[field+'_custom']=False

@suspend_preview
def set_columns(p,columns,retrieve=(),display=None):
    display=set(display) if display is not None else {col['name'] for col in [c for c in columns if not c.get('array')][:6]}
    p.columns.clear()
    for col in columns:
        item=p.columns.add()
        for name in ('name','datatype','unit','description','ucd'):
            setattr(item,name,str(col.get(name,'') or ''))
        item.array=bool(col.get('array')); item.retrieve=col['name'] in retrieve
        item.display=col['name'] in display
    p.column_page=0; p.result_column_page=0

def metadata(p):
    return [{k:getattr(c,k) for k in ('name','datatype','unit','description','ucd','array')} for c in p.columns]

def selected_session(p):
    return p.sessions[p.session_index] if 0<=p.session_index<len(p.sessions) else None

def retained_basic_result(p):
    session=selected_session(p)
    if session is None or p.loaded_id!=session.result_id: return False
    path=Path(bpy.path.abspath(session.manifest))
    if not path.is_file(): return False
    manifest=read_json(path)
    return manifest.get('table')==p.table_name and manifest.get('adql','').startswith('Basic paged query.')

def session_settings(p,field=None):
    raw=rules(p)
    return dict(mapping=mapping(p),mapping_confirmed=bool(p.map_ra and p.map_dec),
        post_conditions=science.rule_tree(science.resolve_region_rules(raw,mapping(p),field or {}),'POST'),rules=raw,
        display=[c.name for c in p.columns if c.display],sort='',
        descending=False,page=0,detail=p.detail_index)

@suspend_preview
def load_session(p,session):
    manifest=read_json(bpy.path.abspath(session.manifest))
    if not Path(bpy.path.abspath(session.manifest)).with_name('table.vot').is_file():
        raise ValueError('Cached table is missing. Existing markers remain available.')
    settings=read_json(bpy.path.abspath(session.view))['settings'] if session.view and Path(bpy.path.abspath(session.view)).is_file() else dict(
        mapping=manifest['mapping'],mapping_confirmed=manifest.get('mapping_confirmed',False),
        rules=manifest.get('rules',[]),display=manifest.get('display'),sort='',descending=False)
    p.provider=manifest['provider'] if manifest['provider'] in services.SERVICES else 'NED'
    p.table_name=manifest['table']; p.schema_key=p.provider+'|'+p.table_name
    preset=services.PRESETS.get(manifest.get('preset'))
    p.preset=manifest['preset'] if preset and (preset['provider'],preset['table'])==(p.provider,p.table_name) else 'CUSTOM'
    set_columns(p,manifest['columns'],retrieve=[c['name'] for c in manifest['columns']],display=settings.get('display'))
    set_mapping(p,settings['mapping'])
    p.rules.clear()
    for rule in settings.get('rules',[]):
        item=p.rules.add()
        for name in RULE_FIELDS:
            if name in rule: setattr(item,name,rule[name])
    p.sort_column=settings.get('sort',''); p.descending=settings.get('descending',False)
    suppression=settings.get('suppression')
    if suppression:
        p.suppress_nearby=suppression.get('enabled',False); p.show_hidden=suppression.get('show_hidden',False)
        p.angular_threshold=suppression.get('angular',5); p.speed_threshold=suppression.get('speed',20)
        p.major_prefixes=suppression.get('prefixes','Messier,M,NGC,IC,UGC,PGC')
    p.page=0; p.detail_index=-1; p.detail_page=0; p.tab='RESULTS'; p.loaded_id=session.result_id
    p.column_page=0; p.status='Cached result selected.'
    p.show_columns=True

def fields(context):
    scene=context.scene; p=scene.frelled_queries
    path=Path(bpy.path.abspath(scene.frelled_analysis.filepath)).resolve()
    if not path.is_file(): raise ValueError('Set an Analysis FITS file first.')
    wcs,_=survey_science.celestial(path); owners=regions.selected(context); context.view_layer.update()
    entries=[]
    if owners:
        advanced=scene.frelled_catalogues
        spectral=navigation.source(scene) if (advanced.map_spectral or (p.redshifts_only and p.in_range)) else None
        for owner in owners:
            bounds=region_axes.bounds(scene,owner)
            field=query_links.footprint(wcs,bounds,p.fov,p.fov_units)
            if spectral is not None:
                middle=[(bounds[0][i]+bounds[1][i])/2-.5 for i in (0,1)]
                values=spectral.evaluate([[*middle,z-.5] for z in (bounds[0][2],bounds[1][2])])[:,2]
                field['redshift_range']=sorted(navigation_coordinates.to_redshift(spectral,v) for v in values)
            field=query_footprint.prepare(wcs,bounds,field,p.fov==0)
            entries.append((owner,bounds,field))
    else:
        field=query_links.cursor_field(wcs,navigation.cursor_pixels(scene),p.fov,p.fov_units)
        entries.append((None,None,query_footprint.prepare(wcs,None,field,False)))
    stat=path.stat()
    return entries,[str(path),stat.st_size,stat.st_mtime_ns]


def ensure_region_filter(context):
    """Offer an editable inclusive spectral preset once per configured mapping."""
    p=context.scene.frelled_catalogues
    if p.expert or not p.map_spectral or not regions.selected(context): return
    col=next((c for c in p.columns if c.name==p.map_spectral),None)
    if col is None or not science.is_numeric(dict(datatype=col.datatype)): return
    key=json.dumps([p.provider,p.table_name,p.map_spectral,p.map_spectral_kind,p.map_spectral_unit])
    item=next((r for r in p.rules if r.region_range),None)
    if item is None and p.region_filter_key==key: return
    if item and item.auto_values!=json.dumps([getattr(item,k) for k in ('column','op','value','upper','unit')]): return
    try:
        entries,_=fields(context)
        mapped=mapping(p)
        mapped['spectral_unit']=mapped['spectral_unit'] or col.unit or 'km/s'
        values=[science.spectral_value(z,mapped) for _,_,field in entries for z in field['redshift_range']]
        if not values: return
    except (ValueError,KeyError,OSError) as exc:
        p.region_filter_note='Could not set the region spectral filter: '+str(exc)
        p.status=p.region_filter_note
        return
    if item is None: item=add_rule(p)
    item.parent=0; item.kind='RULE'; item.column=p.map_spectral; item.op='BETWEEN'
    # Compact display only. resolve_region_rules retains the exact WCS bounds
    # while this automatically generated signature remains unedited.
    item.value=format(min(values),'.2f'); item.upper=format(max(values),'.2f')
    item.unit=mapped['spectral_unit'] if p.map_spectral_kind!='REDSHIFT' and col.unit else ''
    item.region_range=True
    item.auto_values=json.dumps([getattr(item,k) for k in ('column','op','value','upper','unit')])
    if p.region_filter_key!=key: item.stage='POST' if retained_basic_result(p) else 'PRE'
    p.region_filter_key=key
    p.region_filter_note='The spectral preset requires a known value within each selected region. Edit or remove it to change this restriction.'


def catalogue_tab_changed(p,context):
    if not context or not context.scene or _PREVIEW_HOLD: return
    if p.tab=='CONDITIONS': ensure_region_filter(context)
    elif p.tab=='RESULTS': ensure_cached_preview(context)

def specification(context,allow_empty_expert=False):
    p=context.scene.frelled_catalogues
    raw=rules(p); pre=science.rule_tree(raw,'PRE'); post=science.rule_tree(raw,'POST')
    adql=p.query_text.as_string() if p.query_text else ''
    if p.expert and not adql.strip() and not allow_empty_expert: raise ValueError('Use "Edit ADQL" to enter an expert query.')
    basic=context.scene.frelled_queries
    return dict(provider=p.provider,table=p.table_name,preset=p.preset,display=[c.name for c in p.columns if c.display],
        columns=metadata(p),mapping=mapping(p),
        mapping_confirmed=bool(p.map_ra and p.map_dec),retrieve=[c.name for c in p.columns if c.retrieve],
        remote_conditions=pre,local_dependencies=list(science.dependencies(post)),rules=raw,
        expert=p.expert,adql=adql,row_limit=p.row_limit,byte_limit=p.byte_limit_mb*1000000,
        basic_settings=dict(types=[i.key for i in basic.types],redshifts_only=basic.redshifts_only,
            in_range=basic.in_range,exclude_sdss=basic.exclude_sdss,exclude_wise=basic.exclude_wise))

def redraw():
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas: area.tag_redraw()
    # Property dialogues live in temporary regions outside screen.areas.
    for pointer, region in list(_DIALOG_REGIONS.items()):
        try: region.tag_refresh_ui()
        except ReferenceError: _DIALOG_REGIONS.pop(pointer,None)


def expert_mode_changed(p,context):
    redraw()

def launch(context,request,entries=None,apply=False,refresh=False,record=False):
    global active
    if active or query_import.active: raise ValueError('Wait for the current catalogue job or cancel it first.')
    from . import project_assets
    from . import survey_sources
    request=dict(request,catalogue_sources=survey_sources.choices(True),catalogue_retries=survey_sources.wait_retries())
    directory=project_assets.ensure_project(context.scene)/'Assets/Catalogues'/('job-'+uuid4().hex); directory.mkdir(parents=True)
    science.write_json(directory/'request.json',request)
    log=(directory/'worker.log').open('w',encoding='utf-8'); tree=ProcessTree(1)
    try: process=tree.start(runtime_locations.worker_command('catalogue_worker.py', directory),log)
    except Exception: tree.close(); log.close(); raise
    active=dict(scene=context.scene,request=request,directory=directory,tree=tree,process=process,log=log,
        entries=entries or [],apply=apply,refresh=refresh,started=time.monotonic(),last_activity=time.monotonic(),progress_stamp=None)
    context.scene.frelled_catalogues.status=QUERY_PROGRESS
    from . import region_history
    try: region_history.advanced_query(context.scene,request,entries or [],apply,refresh,record)
    except Exception as exc:
        message='Region query history could not be saved: '+str(exc)
        context.scene.frelled_catalogues.status+=' '+message
        print('FRELLED:',message)
    redraw()
    if not bpy.app.background: bpy.app.timers.register(poll,first_interval=.1)

def release(job):
    if job.get('tree'):
        if job['process'].poll() is None: job['tree'].stop()
        job['tree'].close(); job['tree']=None
    if job.get('log'): job['log'].close(); job['log']=None
    path=job['directory']/'tap-job.json'
    if path.is_file():
        log=(job['directory']/'cleanup.log').open('w',encoding='utf-8'); tree=ProcessTree(1)
        try:
            process=tree.start(runtime_locations.worker_command('catalogue_worker.py', '--cleanup', path),log)
            query_import.cleanup_jobs.append(dict(tree=tree,process=process,log=log,started=time.monotonic()))
            if not bpy.app.background and not bpy.app.timers.is_registered(query_import.cleanup_poll):
                bpy.app.timers.register(query_import.cleanup_poll,first_interval=.2)
        except Exception:
            tree.close(); log.close(); raise

def cancel():
    global active
    job=active; active=None
    if job:
        release(job)
        try: job['scene'].frelled_catalogues.status='Catalogue job cancelled. Previous results and markers retained.'
        except ReferenceError: pass
        redraw()
    if bpy.app.timers.is_registered(poll): bpy.app.timers.unregister(poll)

atexit.register(cancel)

def verify_source(scene,source):
    path=Path(source[0]); stat=path.stat()
    if [str(path),stat.st_size,stat.st_mtime_ns]!=source or Path(bpy.path.abspath(scene.frelled_analysis.filepath)).resolve()!=path:
        raise ValueError('Analysis FITS changed. Run a new query before updating markers.')

def add_session(scene,record,owner):
    p=scene.frelled_catalogues; item=p.sessions.add()
    item.result_id=record['id']; item.manifest=record['manifest']; item.owner=owner
    manifest=read_json(record['manifest'])
    item.owner_name=manifest['owner']; item.is_cursor=owner is None
    item.participate=any(c.get('frelled_catalogue_session')==record['id'] for c in query_markers.collections(scene))
    item.name=manifest['owner']+' · '+manifest['provider']+' · '+manifest['table']
    return item

def existing_rows(scene,owner_keys,managed):
    rows=[]
    for coll in query_markers.collections(scene):
        if coll.get('frelled_catalogue_session') in managed: continue
        owner=coll.get('frelled_query_region')
        key=owner.name if owner else '__CURSOR__'
        if key not in owner_keys: continue
        if 'frelled_query_combined_rows' in coll:
            from . import query_combined
            for index, record in enumerate(query_combined.rows(coll)):
                rows.append(dict(record, owner_key=key, row_key='existing:'+coll.name+':'+str(index),
                    brightness=None, brightness_key=''))
            continue
        for ob in coll.objects:
            if not ob.get('frelled_query_marker'): continue
            rows.append(dict(owner_key=key,row_key='existing:'+ob.name,catalogue_id=str(ob.get('frelled_query_catalogue_id',ob.name)),
                name=ob.get('frelled_query_name',ob.name),provider=ob.get('frelled_query_provider',''),
                ra=ob.get('frelled_query_ra'),dec=ob.get('frelled_query_dec'),
                pixels=list(ob.get('frelled_query_pixels',[])),
                redshift=ob.get('frelled_query_redshift') if ob.get('frelled_query_redshift_known') else None,
                brightness=None,brightness_key='',aliases=ob.get('frelled_query_aliases','')))
    return rows

def session_owner_key(session):
    if session.owner: return session.owner.name
    return '__CURSOR__' if session.is_cursor else '__ORPHAN__'+session.result_id


def evaluation_request(context,html=False,preview_only=False):
    scene=context.scene; p=scene.frelled_catalogues; current=selected_session(p)
    if current is None: raise ValueError('Choose a completed result first.')
    if p.loaded_id!=current.result_id: raise ValueError('Select this cached result before changing its settings.')
    owners=[] if preview_only else regions.selected(context)
    key=session_owner_key(current)
    owner_keys={owner.name for owner in owners} if owners else {key}
    sessions=[]; excluded=set()
    for session in p.sessions:
        if session.result_id!=current.result_id and not session.participate:
            excluded.add(session.result_id); continue
        owner_key=session_owner_key(session)
        if owner_key not in owner_keys: continue
        cache=Path(bpy.path.abspath(session.manifest))
        if session.result_id!=current.result_id and (not cache.is_file() or not cache.with_name('table.vot').is_file()):
            continue
        manifest=read_json(cache)
        if session.result_id==current.result_id: settings=session_settings(p,manifest['field'])
        elif session.settings_json: settings=json.loads(session.settings_json)
        else:
            settings=dict(mapping=manifest['mapping'],mapping_confirmed=manifest.get('mapping_confirmed',False),
                post_conditions=science.rule_tree(manifest.get('rules',[]),'POST'),rules=manifest.get('rules',[]),
                display=[c['name'] for c in manifest['columns']][:6],sort='',descending=False,page=0)
        sessions.append(dict(id=session.result_id,manifest=bpy.path.abspath(session.manifest),owner_key=owner_key,settings=settings))
    if not any(s['id']==current.result_id for s in sessions):
        raise ValueError('The chosen result belongs to another region. Select its owner or deselect regions.')
    source=read_json(bpy.path.abspath(current.manifest)).get('source')
    managed={s['id'] for s in sessions}
    return dict(action='EVALUATE',sessions=sessions,active_id=current.result_id,source=source,html=html,
        html_display=dict(sky=scene.frelled_analysis.sky,convention=scene.frelled_analysis.convention,
                          rest_frequency=scene.frelled_analysis.rest_frequency,
                          filepath=bpy.path.abspath(scene.frelled_analysis.filepath)) if html else None,
        existing=existing_rows(scene,owner_keys,managed|excluded),
        suppression=dict(enabled=p.suppress_nearby,angular=p.angular_threshold,speed=p.speed_threshold,
                         prefixes=p.major_prefixes,show_hidden=False,preference='MAJOR_REDSHIFT_RANDOM'))

def cached_downloads(p,spec,entries,source):
    """Reuse only complete caches with the same population and all needed columns."""
    required=set(spec['retrieve']) | set(spec['local_dependencies'])
    required.update(science.dependencies(spec['remote_conditions']))
    required.update(spec['mapping'].get(k) for k in ROLE_FIELDS if spec['mapping'].get(k))
    found=[]
    for owner,bounds,field in entries:
        match=None
        proposed=dict(spec,remote_conditions=science.rule_tree(
            science.resolve_region_rules(spec['rules'],spec['mapping'],field),'PRE'))
        sql=spec['adql'] if spec['expert'] else services.builder(proposed,field)
        population=sql if spec['expert'] else sql.partition(' WHERE ')[2]
        for index in reversed(range(len(p.sessions))):
            session=p.sessions[index]
            if (session.owner!=owner) or (session.is_cursor!=(owner is None)): continue
            path=Path(bpy.path.abspath(session.manifest)); table=path.with_name('table.vot')
            if not path.is_file() or not table.is_file(): continue
            manifest=read_json(path)
            old_sql=manifest.get('adql','')
            old_population=old_sql if spec['expert'] else old_sql.partition(' WHERE ')[2]
            if (manifest.get('complete') and manifest.get('provider')==spec['provider'] and
                manifest.get('table')==spec['table'] and manifest.get('source')==source and
                manifest.get('bounds')==bounds and manifest.get('field')==field and
                bool(manifest.get('expert'))==spec['expert'] and population==old_population and
                required<={c['name'] for c in manifest['columns']} and
                manifest['count']<=spec['row_limit'] and table.stat().st_size<=spec['byte_limit']):
                match=index; break
        if match is None: return []
        found.append(match)
    return found


@suspend_preview
def browse_cached(p,session):
    if p.loaded_id!=session.result_id: raise ValueError('Select this cached result to preview it.')
    path=Path(bpy.path.abspath(session.manifest)).with_name('table.vot')
    view_path=Path(bpy.path.abspath(session.view)) if session.view else None
    if not path.is_file() or view_path is None or not view_path.is_file():
        raise ValueError('Wait for the catalogue preview to finish.')
    key=(str(path),path.stat().st_mtime_ns,str(view_path),view_path.stat().st_mtime_ns)
    cached=_PREVIEW_CACHE.get(session.result_id)
    if cached is None or cached[0]!=key:
        cached=(key,science.load_table(path),read_json(view_path),{})
        # Keep one table in memory while browsing its evaluated row indices.
        _PREVIEW_CACHE.clear(); _PREVIEW_CACHE[session.result_id]=cached
    _,table,view,order=cached
    sort_key=(p.sort_column,p.descending)
    if order.get('key')!=sort_key:
        order.update(key=sort_key,indices=science.sorted_indices(table,view['matched'],*sort_key))
    columns,widths,pages=result_column_layout(p)
    p.result_column_page=min(p.result_column_page,len(pages)-1)
    start,end=pages[p.result_column_page]
    preview=science.preview(table,order['indices'],[c.name for c in columns[start:end]],
                            p.page,detail=p.detail_index if p.show_detail else None)
    preview.update(column_page=p.result_column_page,column_pages=len(pages),
                   column_start=start,column_total=len(columns),widths=widths[start:end])
    hidden=view.get('hidden',{})
    for item in preview['rows']: item['suppression']=hidden.get(str(item['index']))
    if p.show_detail: preview['detail_suppression']=hidden.get(str(p.detail_index))
    session.preview_json=json.dumps(preview,allow_nan=False); p.page=preview['page']
    redraw()


def refresh_preview(p,context,reset_page=False):
    if _PREVIEW_HOLD: return
    session=selected_session(p)
    if session is None or p.loaded_id!=session.result_id or not session.view: return
    if p.schema_key!=p.provider+'|'+p.table_name: return
    try:
        with hold_preview():
            if reset_page: p.page=0
            browse_cached(p,session)
    except (ValueError,OSError,KeyError) as exc:
        p.status='Preview could not be updated. '+str(exc)

def preview_sort_changed(p,context):
    if not _PREVIEW_HOLD:
        with hold_preview(): p.show_detail=False; p.detail_index=-1
    refresh_preview(p,context,True)
def preview_page_changed(p,context):
    if not _PREVIEW_HOLD:
        with hold_preview(): p.show_detail=False; p.detail_index=-1
    refresh_preview(p,context)

def preview_mapping_changed(p,context): refresh_preview(p,context)

def selected_result_changed(p,context):
    if _PREVIEW_HOLD: return
    session=selected_session(p)
    if session is None: return
    try:
        load_session(p,session)
        ensure_cached_preview(context)
    except (ValueError,OSError,KeyError) as exc: p.status=str(exc)

def ensure_cached_preview(context):
    p=context.scene.frelled_catalogues; session=selected_session(p)
    if session is None: return
    if p.loaded_id!=session.result_id:
        selected_result_changed(p,context); return
    if session.view: refresh_preview(p,context)
    elif not active and not query_import.active:
        launch(context,evaluation_request(context,preview_only=True))

def result_pages(p):
    session=selected_session(p)
    return max(1,json.loads(session.preview_json).get('pages',1)) if session else 1

def set_result_page(p,value):
    p.page=max(0,min(value-1,result_pages(p)-1))

def result_column_header(column):
    return column.name+(' ('+column.unit+')' if column.unit else '')


def result_column_layout(p,context=None):
    import blf
    context=context or bpy.context
    scale=context.preferences.system.ui_scale or 1
    blf.size(0,context.preferences.ui_styles[0].widget.points*scale)
    width=DIALOG_WIDTH*scale
    if context.window and context.window.width>40*scale:
        width=min(width,context.window.width-40*scale)
    budget=max(140*scale,width-120*scale)
    available=set(preview_column_names(p))
    columns=[c for c in p.columns if c.display and c.name in available]
    widths=[]
    for column in columns:
        header=result_column_header(column)
        # Background Blender has no loaded UI font. Use a conservative estimate there.
        text_width=blf.dimensions(0,header)[0] or len(header)*context.preferences.ui_styles[0].widget.points*.6*scale
        widths.append(min(budget,max(140*scale,text_width+28*scale)))
    return columns,widths,science.column_pages(widths,budget)


def set_result_column_page(p,value):
    p.result_column_page=max(0,min(value-1,len(result_column_layout(p)[2])-1))


def preview_column_names(p):
    cached=_PREVIEW_CACHE.get(p.loaded_id)
    return tuple(cached[1].colnames) if cached else tuple(c.name for c in p.columns)

def sort_items(p,context):
    key=preview_column_names(p)
    if key not in _SORT_ITEM_CACHE:
        _SORT_ITEM_CACHE[key]=[('__TABLE_ORDER__','Table order','Use the original row order',0)]+[
            (name,name,'Sort the offline preview by '+name,i+1) for i,name in enumerate(key)]
    return _SORT_ITEM_CACHE[key]

def sort_choice_get(p):
    return next((i+1 for i,name in enumerate(preview_column_names(p)) if name==p.sort_column),0)

def sort_choice_set(p,value):
    names=preview_column_names(p)
    p.sort_column=names[value-1] if 1<=value<=len(names) else ''


def staged_apply(scene,request,answer,object_mode=None):
    p=scene.frelled_catalogues
    reports={r['id']:r for r in answer['reports']}
    sessions={s.result_id:s for s in p.sessions}
    if any(sessions[r['id']].is_cursor for r in answer['reports']):
        raise ValueError('Cursor queries cannot create markers. Select a region and download its catalogue first.')
    for report in reports.values():
        if not report['mapping_confirmed']:
            if report['id']==request['active_id']: raise ValueError('Choose the RA / longitude and Dec / latitude columns before marker import.')
            continue
        if len(report['marker_rows'])!=report['visible']: raise ValueError('Not every selected row has a usable marker position.')
    eligible={k:r for k,r in reports.items() if r['mapping_confirmed']}
    prior=[c for c in query_markers.collections(scene) if c.get('frelled_catalogue_session') in eligible]
    totals={}
    for coll in query_markers.collections(scene):
        if coll in prior: continue
        owner=coll.get('frelled_query_region'); key=owner.name if owner else '__CURSOR__'
        totals[key]=totals.get(key,0)+query_markers.object_count(coll)
    affected_owners = set()
    for key,report in eligible.items():
        session=sessions[key]
        if not session.is_cursor and (session.owner is None or session.owner.name not in scene.objects):
            raise ValueError('A result owner was deleted. Its existing markers were retained.')
        owner_key=session_owner_key(session)
        totals[owner_key]=totals.get(owner_key,0)+report['visible']
        affected_owners.add(owner_key)
        manifest=read_json(bpy.path.abspath(session.manifest))
        verify_source(scene,manifest['source'])
        if session.owner and not np.allclose(region_axes.bounds(scene,session.owner),manifest['bounds'],rtol=1e-6,atol=1e-4):
            raise ValueError('A result region changed. Run a new query before updating its markers.')
    from . import safety_limits
    safety_limits.check_objects(scene, 'marker_objects', sum(totals[key] for key in affected_owners), object_mode)
    path=bpy.path.abspath(scene.frelled_analysis.filepath); wcs,_=survey_science.celestial(path)
    basic=scene.frelled_queries
    source=coordinates.Source(path,scene.frelled_analysis.rest_frequency,
        'DEFAULT' if scene.frelled_analysis.convention=='PIXELS' else scene.frelled_analysis.convention,'ICRS')
    if source.spec_wcs is None: raise ValueError('Analysis FITS needs a spectral WCS for catalogue markers.')
    appearance=dict(marker=basic.marker,marker_size=basic.marker_size,text_size=basic.text_size,
                    colour=list(basic.colour),label_position=basic.label_position)
    staged=[]
    try:
        for key,report in eligible.items():
            session=sessions[key]; manifest=read_json(bpy.path.abspath(session.manifest))
            old=next((c for c in prior if c.get('frelled_catalogue_session')==key),None)
            style=dict(appearance)
            if old:
                for field in ('marker_size','text_size','colour','label_position'):
                    style[field]=old.get('frelled_query_'+field,style[field])
                style['marker']=old.get('frelled_query_shape',style['marker'])
            coll=query_markers.build(scene,session.owner,manifest['bounds'],report['marker_rows'],wcs,source,style,object_mode)
            staged.append(coll); coll['frelled_catalogue_session']=key
            if old:
                for flag in ('hidden','labels_hidden'):
                    coll['frelled_query_'+flag]=old.get('frelled_query_'+flag,False)
            query_markers.update(scene,coll)
    except Exception:
        for coll in staged: query_markers.remove(coll)
        raise
    for coll in prior: query_markers.remove(coll)
    # Older, uncached batches participate without changing their data or general visibility.
    hidden=answer.get('existing_hidden',{})
    existing_keys={r['row_key'] for r in request.get('existing',[])}
    for coll in query_markers.collections(scene):
        if coll in staged: continue
        if 'frelled_query_combined_rows' in coll:
            from . import query_combined
            records = query_combined.rows(coll)
            if not any('existing:'+coll.name+':'+str(i) in existing_keys for i in range(len(records))):
                continue
            for index, record in enumerate(records):
                record['suppressed'] = bool(hidden.get('existing:'+coll.name+':'+str(index)))
            coll['frelled_query_combined_rows'] = json.dumps(records, allow_nan=False)
            coll.pop('frelled_query_combined_stamp', None)
            coll['frelled_query_reveal_suppressed'] = False
            query_markers.update(scene, coll)
            continue
        if not any('existing:'+ob.name in existing_keys for ob in coll.objects): continue
        owner=coll.get('frelled_query_region'); owner_key=owner.name if owner else '__CURSOR__'
        if owner_key not in {s['owner_key'] for s in request['sessions']}: continue
        coll['frelled_query_reveal_suppressed']=False
        labels=[ob for ob in coll.objects if ob.get('frelled_query_label')]
        for marker in [ob for ob in coll.objects if ob.get('frelled_query_marker')]:
            decision=hidden.get('existing:'+marker.name)
            marker['frelled_query_suppressed']=bool(decision)
            marker['frelled_query_suppression_reason']=json.dumps(decision or {})
            label=next((ob for ob in labels if ob.data.body==marker.get('frelled_query_name') and
                        np.allclose(ob.get('frelled_query_pixels',[]),marker.get('frelled_query_pixels',[]))),None)
            if label:
                labels.remove(label); label['frelled_query_suppressed']=bool(decision)
        query_markers.update(scene,coll)
    return sum(r['visible'] for r in eligible.values())

def complete(job,answer):
    scene=job['scene']; p=scene.frelled_catalogues; request=job['request']
    action=request['action']
    if action=='DISCOVER':
        if 'tables' in answer:
            p.tables.clear(); p.table_index=-1; p.show_tables=True
            for table in answer['tables']:
                item=p.tables.add(); item.name=table['name']; item.description=table['description']; item.provider=request['provider']
            p.status=str(len(p.tables))+' tables found.'+(' Narrow the search for more matches.' if answer.get('more') else '')
        else:
            preset=services.PRESETS.get(p.preset)
            values=preset['mapping'] if preset and preset['provider']==request['provider'] and preset['table']==request['table'] else mapping(p)
            values=services.validate_mapping(values,answer['columns'])
            chosen=[values.get(role) for role in ROLE_FIELDS if values.get(role)]
            if p.provider!=request['provider'] or p.table_name!=request['table']:
                raise ValueError('Service or table changed while loading metadata. Load columns again.')
            set_columns(p,answer['columns'],chosen,chosen[:6] or None); set_mapping(p,values)
            p.schema_key=request['provider']+'|'+request['table']
            p.show_columns=True; p.show_tables=False
            p.status='Column definitions loaded. Review the mappings and choose filters.'
            ensure_region_filter(bpy.context)
            if p.preset=='RC3': p.status+=' RC3 TAP positions are returned in degrees despite the catalogue description mentioning hours.'
    elif action=='DOWNLOAD':
        verify_source(scene,request['source'])
        for owner,bounds,_ in job['entries']:
            if owner and (owner.name not in scene.objects or not np.allclose(region_axes.bounds(scene,owner),bounds,rtol=1e-6,atol=1e-4)):
                raise ValueError('A query region changed during download. Previous results were retained.')
        for record in answer['datasets']:
            manifest=read_json(record['manifest'])
            if not manifest.get('complete') or manifest.get('version')!=science.VERSION or not Path(record['manifest']).with_name('table.vot').is_file():
                raise ValueError('Downloaded result is incomplete. Previous results were retained.')
        for record in answer['datasets']: add_session(scene,record,job['entries'][record['entry']][0])
        with hold_preview(): p.session_index=len(p.sessions)-1
        load_session(p,p.sessions[p.session_index])
        p.status='Downloaded '+str(len(answer['datasets']))+' completed table(s).'
        if job.get('refresh'): job['refresh_after']=True
    elif action=='EVALUATE':
        count=staged_apply(scene,request,answer,job.get('object_mode')) if job['apply'] else None
        for report in answer['reports']:
            session=next(s for s in p.sessions if s.result_id==report['id'])
            if count is not None and report['mapping_confirmed']: session.participate=True
            session.view=report['view']; session.preview_json=json.dumps(report['preview'],allow_nan=False)
            session.settings_json=json.dumps(report['settings'],allow_nan=False)
            session.count=report['count']; session.matched=report['matched']
            session.visible=report['visible']; session.suppressed=report['suppressed']
            if report.get('html'):
                session.html=report['html']
                if not webbrowser.open(Path(report['html']).as_uri()): p.status='HTML saved: '+report['html']
        current=selected_session(p)
        if current:
            refresh_preview(p,bpy.context)
            p.status=f'{current.count} downloaded, {current.matched} matched, {current.suppressed} markers hidden, {current.visible} marker candidates.'
        if count is not None: p.status+=f' Applied {count} managed marker(s).'
    redraw()

def poll():
    global active
    if active is None: return None
    job=active; p=job['scene'].frelled_catalogues
    try:
        if job['process'].poll() is None:
            path=job['directory']/'progress.json'
            if path.is_file():
                try:
                    stamp=path.stat().st_mtime_ns; message=read_json(path)['status']
                    if stamp!=job['progress_stamp']:
                        job['progress_stamp']=stamp; job['last_activity']=time.monotonic()
                        print('FRELLED catalogue:',message)
                    p.status=QUERY_PROGRESS
                except (OSError,ValueError,KeyError): pass
            if time.monotonic()-job['last_activity']>240: raise ValueError('Catalogue worker stopped reporting progress for four minutes.')
            redraw(); return .15
        release(job)
        sources=job['directory']/'sources.json'
        if sources.is_file():
            from . import survey_sources
            survey_sources.failed(read_json(sources).get('failed_sources',[]),True)
        answer=read_json(job['directory']/'result.json')
        if 'error' in answer: raise ValueError(answer['error'])
        job['answer']=answer
        with bpy.context.temp_override(scene=job['scene']): bpy.ops.frelled.catalogue_commit()
        if job.get('error'): raise ValueError(job['error'])
    except Exception as exc:
        job['error']=str(exc)
        try: release(job)
        except Exception as cleanup_error: print('FRELLED catalogue cleanup:',cleanup_error)
        p.status='Catalogue results and markers not updated. '+str(exc)
        print('FRELLED advanced catalogue:',p.status)
    active=None; redraw()
    if job.get('refresh_after') and not job.get('error'):
        try:
            with bpy.context.temp_override(scene=job['scene']):
                launch(bpy.context,evaluation_request(bpy.context))
            return .15
        except Exception as exc:
            p.status='Catalogue downloaded, but its preview could not be updated. '+str(exc)
            redraw()
    return None

def basic_cache(job,rows_by_field):
    """Cache newly queried basic rows without widening the accepted basic query."""
    records=[]
    for number,((owner,bounds,field),rows) in enumerate(zip(job['entries'],rows_by_field)):
        folder=job['directory']/('catalogue-'+str(number)); folder.mkdir(exist_ok=True)
        result_id=uuid4().hex
        table=Table()
        for name,dtype in (('name','U256'),('ra','f8'),('dec','f8'),('object_type','U128')):
            table[name]=np.array([r[name] for r in rows],dtype='U' if dtype.startswith('U') else dtype)
        table['redshift']=MaskedColumn([r['redshift'] or 0. for r in rows],mask=[r['redshift'] is None for r in rows],dtype='f8')
        table['catalogue_id']=np.array([str(r.get('catalogue_id',i)) for i,r in enumerate(rows)],dtype='U64')
        table['provider']=np.array([r['provider'] for r in rows],dtype='U16')
        table['ra'].unit='deg'; table['dec'].unit='deg'
        science.save_table(table,folder/'table.vot')
        values=dict(ra='ra',dec='dec',name='name',id='catalogue_id',type='object_type',spectral='redshift',spectral_kind='REDSHIFT')
        service_status = job['field_status'][number] if job.get('field_status') else None
        providers = service_status['succeeded'] if service_status else job['request']['providers']
        manifest=dict(version=science.VERSION,id=result_id,provider='/'.join(providers),
            table='Basic query retained objects',complete=True,count=len(table),columns=science.columns(table),mapping=values,
            mapping_confirmed=True,source=job['request']['source'],field=field,bounds=bounds,
            owner=owner.name if owner else '3D cursor',rules=[],remote_conditions=job['request']['settings'],
            adql='Basic paged query. See the saved request.json and provider settings.',links=[])
        if service_status:
            manifest.update(providers_requested=job['request']['providers'], providers_succeeded=providers,
                            provider_failures=service_status['failures'])
        roots={r['simbad_root'] for r in rows if r.get('simbad_root')}
        if len(roots)==1: manifest['simbad_root']=next(iter(roots))
        science.write_json(folder/'manifest.json',manifest)
        for i,row in enumerate(rows):
            row['row_key']=result_id+':'+str(i); row['result_id']=result_id
        records.append(dict(id=result_id,manifest=str(folder/'manifest.json'),entry=number))
    return records



def column_retrieve_changed(column,context):
    if not column.retrieve and column.display: column.display=False


def column_display_changed(column,context):
    if column.display and not column.retrieve: column.retrieve=True
    if context and context.scene: refresh_preview(context.scene.frelled_catalogues,context)


def all_columns_get(field):
    return lambda p: bool(p.columns) and all(getattr(c,field) for c in p.columns)


def all_columns_set(field):
    def set(p,value):
        with hold_preview():
            for column in p.columns: setattr(column,field,value)
        refresh_preview(p,bpy.context)
    return set


class FRELLED_CatalogueColumn(bpy.types.PropertyGroup):
    name:StringProperty()
    datatype:StringProperty()
    unit:StringProperty()
    description:StringProperty()
    ucd:StringProperty()
    array:BoolProperty()
    retrieve:BoolProperty(name='Retrieve',description='Include this column in the next download. Turning this off also turns off its display',update=column_retrieve_changed)
    display:BoolProperty(name='Display',description='Show this column in the result preview and HTML snapshot. Turning this on also enables retrieval',update=column_display_changed)

class FRELLED_CatalogueTable(bpy.types.PropertyGroup):
    name:StringProperty()
    description:StringProperty()
    provider:StringProperty()

class FRELLED_CatalogueRule(bpy.types.PropertyGroup):
    id:IntProperty()
    parent:IntProperty(name='Parent group',min=0,description='Group containing this filter or group. 0 is the outer group')
    stage:EnumProperty(name='Apply',items=[('PRE','Before download','Apply the filter during the download, so that results restricted by the filter are not retrieved.'),('POST','After download','Retain the full results in the downloaded table but restrict the displayed results according to the filter.')],default='POST',update=rule_stage_changed)
    kind:EnumProperty(items=[('RULE','Filter','Compare one column'),('GROUP','Group','Combine nested filters')],default='RULE')
    logic:EnumProperty(name='Combine',items=[('ALL','All','Require every filter or subgroup in this group'),('ANY','Any','Require at least one filter or subgroup in this group'),('NONE','None','Require that no filter or subgroup in this group matches')])
    column:StringProperty(name='Column')
    op:EnumProperty(name='Comparison',items=[
        ('EQ','Equals (=)','Match an exact number or the full text value',0),
        ('NE','Not equal (≠)','Exclude an exact number or the full text value',1),
        ('LT','Less than (<)','Keep numerical values strictly below the limit',2),
        ('LE','At most (≤)','Keep numerical values below or equal to the limit',3),
        ('GT','Greater than (>)','Keep numerical values strictly above the limit',4),
        ('GE','At least (≥)','Keep numerical values above or equal to the limit',5),
        ('BETWEEN','Between (inclusive)','Keep values between the limits, including values equal to either limit',6),
        ('BETWEEN_EX','Between (exclusive)','Keep values strictly between the limits, excluding values equal to either limit',12),
        ('IN','In list','Match any value in a comma-separated list or JSON array',7),
        ('CONTAINS','Contains text','Match text containing this string',8),
        ('STARTS','Starts with','Match text beginning with this string',9),
        ('KNOWN','Known','Keep rows with a present, non-null value in this column',10),
        ('UNKNOWN','Unknown','Keep rows with a missing or null value in this column',11)])
    value:StringProperty(name='Value',description='One value, or a comma-separated/JSON list for "In list"')
    upper:StringProperty(name='Upper limit')
    region_range:BoolProperty()
    auto_values:StringProperty()
    unit:StringProperty(name='Input unit',description='Optional physical unit. Values are converted to the catalogue column unit before comparison')
    custom_unit:BoolProperty()
    unit_choice:EnumProperty(name='Unit type',description='Choose the unit used for values in this filter',items=rule_unit_items,get=rule_unit_get,set=rule_unit_set)

class FRELLED_CatalogueSession(bpy.types.PropertyGroup):
    name:StringProperty()
    result_id:StringProperty()
    manifest:StringProperty(subtype='FILE_PATH', options={'PATH_SUPPORTS_BLEND_RELATIVE'})
    view:StringProperty(subtype='FILE_PATH')
    html:StringProperty(subtype='FILE_PATH')
    owner:PointerProperty(type=bpy.types.Object)
    owner_name:StringProperty()
    is_cursor:BoolProperty()
    preview_json:StringProperty(default='{}')
    settings_json:StringProperty()
    count:IntProperty()
    matched:IntProperty()
    visible:IntProperty()
    suppressed:IntProperty()
    participate:BoolProperty(name='Include result',default=False,description='Include this cached result alongside the selected result when applying markers and hiding nearby objects')

def mapping_panel_changed(p,context):
    if p.show_mapping: p.show_result_columns=False


def display_panel_changed(p,context):
    if p.show_result_columns: p.show_mapping=False


def matching_columns(p):
    term=p.column_search.lower()
    return [c for c in p.columns if term in (c.name+' '+c.description+' '+c.ucd).lower()]


def clamp_column_page(p,context):
    last=max(0,(len(matching_columns(p))-1)//8)
    if p.column_page>last: p.column_page=last


def set_column_page_display(p,value):
    last=max(0,(len(matching_columns(p))-1)//8)
    p.column_page=max(0,min(value-1,last))


class FRELLED_CatalogueSettings(bpy.types.PropertyGroup):
    tab:EnumProperty(items=[('CATALOGUE','Catalogue','Choose a service, table and columns for the query'),('CONDITIONS','Conditions','Set filters and download the catalogue'),('RESULTS','Results','Preview results and create markers or HTML pages')],update=catalogue_tab_changed)
    provider:EnumProperty(name='Service',description='Choose which database provider to use for the query',items=ENUM_SERVICES,default='VIZIER')
    preset:EnumProperty(name='Preset',description='Choose a preset catalogue or select "Custom database" to choose a service and table yourself',items=ENUM_PRESETS,default='RC3')
    table_name:StringProperty(name='Table',description='Specify the exact table to use here, if known. Alternatively, search for tables online using "Find tables"',default='VII/155/rc3')
    table_search:StringProperty(name='Find tables',description='Search catalogue names and descriptions at the selected service')
    schema_key:StringProperty()
    tables:CollectionProperty(type=FRELLED_CatalogueTable)
    table_index:IntProperty(default=-1)
    columns:CollectionProperty(type=FRELLED_CatalogueColumn)
    column_search:StringProperty(name='Find columns',update=clamp_column_page)
    column_page:IntProperty(name='Column page',min=0,update=clamp_column_page)
    column_page_display:IntProperty(name='Page',description='Column display is limited to a selection. Click to scroll through the different pages to show all the table columns.',min=1,get=lambda p:p.column_page+1,set=set_column_page_display)
    retrieve_all:BoolProperty(name='Retrieve all',description='Set retrieval checkboxes for all columns, including other pages and columns hidden by the search. Columns needed for mappings and filters are also retrieved automatically',get=all_columns_get('retrieve'),set=all_columns_set('retrieve'))
    display_all:BoolProperty(name='Display all',description='Enable or disable display for all columns, including other pages and columns hidden by the search. Enabling display also enables retrieval',get=all_columns_get('display'),set=all_columns_set('display'))
    rules:CollectionProperty(type=FRELLED_CatalogueRule)
    region_filter_key:StringProperty()
    region_filter_note:StringProperty()
    rule_stage:EnumProperty(name='New filters',items=[('PRE','Before download','Run remotely'),('POST','After download','Run on cached rows')],default='POST')
    rule_page:IntProperty(name='Condition page',min=0)
    friendly_value:StringProperty(name='Limit',default='15')
    friendly_type:StringProperty(name='Morphology / type value')
    map_ra:StringProperty(search=mapping_column_search,search_options=set(),name='RA / longitude',update=preview_mapping_changed)
    map_dec:StringProperty(search=mapping_column_search,search_options=set(),name='Dec / latitude',update=preview_mapping_changed)
    map_name:StringProperty(search=mapping_column_search,search_options=set(),name='Object name',description='Optional common name. Used as the marker label when present',update=preview_mapping_changed)
    map_id:StringProperty(search=mapping_column_search,search_options=set(),name='Identifier',description='Optional object ID from the table. If the column provides only a number, use the "Prefix" option on the right to provide the rest of the name',update=preview_mapping_changed)
    map_prefix:StringProperty(search=mapping_column_search,search_options=set(),name='Prefix',description='Optional column containing a prefix to combine with "Object ID" for marker labels',update=preview_mapping_changed)
    map_type:StringProperty(search=mapping_column_search,search_options=set(),name='Morphology / type',update=preview_mapping_changed)
    map_spectral:StringProperty(search=mapping_column_search,search_options=set(),name='Spectral measurement',update=preview_mapping_changed)
    map_brightness:StringProperty(search=mapping_column_search,search_options=set(),name='Brightness',update=preview_mapping_changed)
    map_aliases:StringProperty(search=mapping_column_search,search_options=set(),name='Aliases',description='Additional names used when choosing a representative among nearby objects',update=preview_mapping_changed)
    map_sky_frame:EnumProperty(name='Sky frame',items=[('icrs','ICRS','Equatorial ICRS coordinates'),('fk5','FK5 J2000','Equatorial J2000 coordinates'),('galactic','Galactic','Galactic longitude and latitude')],update=preview_mapping_changed)
    map_ra_unit:StringProperty(name='Longitude unit',description='Leave blank to use the column unit (degrees if absent)',update=preview_mapping_changed)
    map_dec_unit:StringProperty(name='Latitude unit',description='Leave blank to use the column unit (degrees if absent)',update=preview_mapping_changed)
    map_spectral_kind:EnumProperty(name='Spectral convention',items=[('REDSHIFT','Redshift','Dimensionless redshift'),('OPTICAL','Optical velocity','Use z = v/c'),('RADIO','Radio velocity','Use z = v/(c-v)'),('RELATIVISTIC','Relativistic velocity','Convert relativistic Doppler velocity')],update=preview_mapping_changed)
    map_spectral_unit:StringProperty(name='Velocity unit',description='Leave blank to use the column unit. Otherwise specify e.g. km/s',update=preview_mapping_changed)
    map_spectral_frame:StringProperty(name='Spectral reference frame',description='Catalogue reference frame. No automatic observer-frame correction is applied',update=preview_mapping_changed)
    ra_unit_choice:EnumProperty(name='RA / Long. unit',items=CHOICE_ITEMS['ra_unit'],get=choice_get('ra_unit'),set=choice_set('ra_unit'))
    dec_unit_choice:EnumProperty(name='Dec / Lat. unit',items=CHOICE_ITEMS['dec_unit'],get=choice_get('dec_unit'),set=choice_set('dec_unit'))
    spectral_unit_choice:EnumProperty(name='Velocity unit',items=CHOICE_ITEMS['spectral_unit'],get=choice_get('spectral_unit'),set=choice_set('spectral_unit'))
    spectral_frame_choice:EnumProperty(name='Spectral reference frame',description='Record the catalogue reference frame. No automatic observer-frame correction is applied',items=CHOICE_ITEMS['spectral_frame'],get=choice_get('spectral_frame'),set=choice_set('spectral_frame'))
    map_brightness_kind:EnumProperty(name='Brightness quantity',items=[('MAGNITUDE','Magnitude','Smaller values are brighter'),('FLUX','Flux','Larger values are brighter')])
    map_brightness_key:StringProperty(name='Brightness definition',description='Identify the band, measurement and calibration. Only identical definitions compete in proximity ranking')
    show_mapping:BoolProperty(name='Column mappings',default=False,update=mapping_panel_changed)
    show_result_columns:BoolProperty(name='Choose display columns',default=False,update=display_panel_changed)
    show_tables:BoolProperty(name='Browse tables',default=False)
    show_columns:BoolProperty(name='Column configuration',default=False)
    show_detail:BoolProperty(default=False)
    row_limit:IntProperty(name='Maximum number of rows',description='Reject a catalogue result that exceeds this number of rows. Narrow the query or raise the limit to try again',default=100000,min=1)
    byte_limit_mb:IntProperty(name='Maximum file size (MB)',description='Stop a catalogue download if its response exceeds this size in megabytes',default=128,min=1)
    expert:BoolProperty(name='Expert ADQL',description='Send the edited ADQL unchanged. Builder controls do not alter this text',update=expert_mode_changed)
    query_text:PointerProperty(type=bpy.types.Text)
    sessions:CollectionProperty(type=FRELLED_CatalogueSession)
    session_index:IntProperty(update=selected_result_changed)
    loaded_id:StringProperty()
    page:IntProperty(name='Result page',min=0,update=preview_page_changed)
    result_page_display:IntProperty(name='Page (rows)',description='Browse consecutive rows in the filtered and sorted preview',min=1,get=lambda p:p.page+1,set=set_result_page)
    result_column_page:IntProperty(name='Result column page',min=0,update=preview_page_changed)
    result_column_page_display:IntProperty(name='Page (columns)',description='Browse consecutive columns selected for display in the "Catalogue" tab',min=1,get=lambda p:p.result_column_page+1,set=set_result_column_page)
    detail_index:IntProperty(default=-1)
    detail_page:IntProperty(name='Detail page',min=0)
    sort_column:StringProperty(name='Sort column',update=preview_sort_changed)
    sort_choice:EnumProperty(name='Sort column',items=sort_items,get=sort_choice_get,set=sort_choice_set)
    descending:BoolProperty(name='Descending',update=preview_sort_changed)
    sort_direction:EnumProperty(name='Order',items=[('ASC','Ascending','Sort the preview in ascending order',0),('DESC','Descending','Sort the preview in descending order',1)],get=lambda p:int(p.descending),set=lambda p,value:setattr(p,'descending',bool(value)))
    suppress_nearby:BoolProperty(name='Hide nearby objects',default=False,
        description='If enabled, hide nearby object markers. Prefer names specified in "Major identifiers", then objects with a redshift measurement')
    angular_threshold:FloatProperty(name='Angular distance (arcsec)',default=5,min=.000001,
        description='Maximum angular separation within which minor objects have their markers hidden')
    speed_threshold:FloatProperty(name='Velocity difference (km/s)',default=20,min=0,
        description='Maximum velocity separation within which minor objects have their markers hidden')
    major_prefixes:StringProperty(name='Major identifiers',default='Messier,M,NGC,IC,UGC,PGC',
        description='Specify major catalogue prefixes. Prefer objects with these prefixes when choosing which nearby marker to retain')
    show_hidden:BoolProperty(name='Show hidden objects',description='Reveal proximity-suppressed rows. Other filters and marker visibility controls still apply')
    status:StringProperty()

class FRELLED_UL_catalogue_tables(bpy.types.UIList):
    def draw_item(self,context,layout,data,item,icon,active_data,active_propname,index):
        row=layout.row(align=True)
        chosen=(data.table_name==item.name and data.provider==item.provider)
        button(row,'','CHOOSE',index,icon='RADIOBUT_ON' if chosen else 'RADIOBUT_OFF')
        split=row.split(factor=.27,align=True)
        text_label(split,text=item.name)
        text_label(split,text=item.description or 'No catalogue description supplied')

class FRELLED_UL_catalogue_sessions(bpy.types.UIList):
    def draw_item(self,context,layout,data,item,icon,active_data,active_propname,index):
        row=layout.row(align=True)
        if index==getattr(active_data,active_propname): text_label(row,text='',icon='CHECKBOX_HLT')
        else: row.prop(item,'participate',text='')
        text_label(row,text=item.name,icon='OUTLINER_OB_GROUP_INSTANCE')

def add_rule(p,kind='RULE',column='',op='EQ',value='',parent=0):
    if parent:
        ancestor=parent; depth=0
        while ancestor:
            container=next((r for r in p.rules if r.id==ancestor and r.kind=='GROUP'),None)
            if container is None: raise ValueError('The selected group no longer exists.')
            ancestor=container.parent; depth+=1
            if depth>16 or (kind=='GROUP' and depth==16):
                raise ValueError('Filter groups are nested too deeply.')
    item=p.rules.add(); item.id=max((r.id for r in p.rules),default=0)+1
    container=next((r for r in p.rules if r.id==parent and r.kind=='GROUP'),None)
    item.parent=parent; item.stage=container.stage if container else 'POST'
    item.kind=kind; item.column=column; item.op=op; item.value=value
    p.rule_page=max(0,(len(p.rules)-1)//5)
    return item

class FRELLED_OT_catalogue_action(bpy.types.Operator):
    bl_idname='frelled.catalogue_action'
    bl_label='Catalogue action'
    bl_options={'REGISTER','UNDO'}
    action:StringProperty()
    index:IntProperty(default=-1)

    @classmethod
    def description(cls,context,properties):
        if properties.action=='RULE' and properties.index==0: return 'Add a global filter'
        return {'UPDATE':'Update the table used for markers and the HTML files, downloading the information if necessary, otherwise updating the offline files.',
            'DOWNLOAD':'Download the table, filtered according to the above "Before download" filters. See the "Results" tab for a preview of the table and to generate the full output',
            'PREVIEW':'Update the table according to the "After download" filters. See the "Results" tab for the modified preview and to update the full output',
            'RULE':'Add a filter to this group',
            'GROUP':'Add a group to (optionally) combine multiple filters in different ways.',
            'REMOVE_RULE':'Remove this filter',
            'REMOVE_GROUP':'Remove this group and every filter or group inside it',
            'APPLY':'Create marker objects for the filtered catalogue, using the same settings as found in the main panel in the "FITS Analysis" tab.',
            'HTML':'Show the full, filtered table in a nicely-formatted HTML file.',
            'LOAD':'Load the selected cached result and its filters',
            'TABLES':'Search the selected service for table names and descriptions',
            'PRESET':'Apply the selected catalogue and load its columns. Existing filters are cleared',
            'CHOOSE':'Select this table. Use "Load columns" to configure the query',
            'COLUMNS':'Load columns of the selected table for configuring the query, removing any columns already loaded. The catalogue itself is not yet downloaded',
            'EDIT':'Open the query in a native Blender Text Editor window',
            'BUILDER':'Restore builder mode. Retain edited ADQL for later use',
            'DOCS':'Open the selected catalogue documentation',
            'HELP':'Open the native help window for the current tab',
            'HELP_GLOBAL':'Open an overview of advanced queries and worked examples',
            'CANCEL':'Cancel the current job and retain previous results and markers'}.get(properties.action,'Configure the catalogue query')

    @project_folder.output_operation(when=lambda self, context: self.action in {
        'TABLES', 'COLUMNS', 'DOWNLOAD', 'UPDATE', 'APPLY', 'PREVIEW', 'HTML'} or
        (self.action == 'PRESET' and context.scene.frelled_catalogues.preset != 'CUSTOM'))
    def execute(self,context):
        try: self.run(context)
        except Exception as exc:
            context.scene.frelled_catalogues.status=str(exc); self.report({'ERROR'},str(exc))
            return {'CANCELLED'}
        return {'FINISHED'}

    def run(self,context):
        p=context.scene.frelled_catalogues; action=self.action
        if action=='CANCEL': cancel(); return
        if action=='DOCS': webbrowser.open(services.catalogue_url(p.provider,p.table_name)); return
        if action in ('HELP','HELP_GLOBAL'):
            from . import catalogue_help
            catalogue_help.open_help(context,'GLOBAL' if action=='HELP_GLOBAL' else p.tab); return
        if action in ('PRESET','TABLES','CHOOSE','COLUMNS') and (active or query_import.active):
            raise ValueError('Wait for the current catalogue job or cancel it first.')
        if action=='PRESET':
            if p.preset=='CUSTOM': return
            preset=services.PRESETS[p.preset]
            p.provider=preset['provider']; p.table_name=preset['table']
            p.rules.clear(); p.region_filter_key=''; p.region_filter_note=''; p.columns.clear(); p.schema_key=''; p.show_tables=False; set_mapping(p,preset['mapping'])
            launch(context,dict(action='DISCOVER',provider=p.provider,table=p.table_name)); return
        if action=='TABLES':
            launch(context,dict(action='DISCOVER',provider=p.provider,search=p.table_search)); return
        if action=='CHOOSE':
            index=p.table_index if self.index<0 else self.index
            if not 0<=index<len(p.tables): raise ValueError('Choose a table from the list first.')
            item=p.tables[index]; p.table_index=index
            changed=(p.provider,p.table_name)!=(item.provider,item.name)
            p.provider=item.provider; p.table_name=item.name; p.preset='CUSTOM'
            if changed: p.schema_key=''
            p.status='Selected '+p.table_name+'. Use "Load columns" to configure this table.'
            return
        if action=='COLUMNS':
            preset=services.PRESETS.get(p.preset)
            if preset and (p.provider!=preset['provider'] or p.table_name!=preset['table']): p.preset='CUSTOM'
            if p.preset=='CUSTOM' and p.schema_key!=p.provider+'|'+p.table_name: set_mapping(p,{})
            launch(context,dict(action='DISCOVER',provider=p.provider,table=p.table_name)); return
        if action in ('RULE','GROUP'):
            parent=max(0,self.index)
            if parent and not any(r.id==parent and r.kind=='GROUP' for r in p.rules):
                raise ValueError('The selected group no longer exists.')
            item=add_rule(p,action,parent=parent)
            if p.expert and not parent: item.stage='POST'
            return
        if action=='REMOVE_RULE':
            if not 0<=self.index<len(p.rules) or p.rules[self.index].kind!='RULE':
                raise ValueError('The selected filter no longer exists.')
            if p.rules[self.index].region_range: p.region_filter_note=''
            p.rules.remove(self.index); return
        if action=='REMOVE_GROUP':
            if not 0<=self.index<len(p.rules) or p.rules[self.index].kind!='GROUP':
                raise ValueError('The selected group no longer exists.')
            descendants={p.rules[self.index].id}
            while True:
                added={r.id for r in p.rules if r.parent in descendants}
                if added<=descendants: break
                descendants.update(added)
            for i in reversed(range(len(p.rules))):
                if p.rules[i].id in descendants: p.rules.remove(i)
            return
        if action in ('BRIGHTER','FAINTER'):
            if p.expert: p.rule_stage='POST'
            if not p.map_brightness: raise ValueError('Choose a brightness column first.')
            if not p.map_brightness_key: raise ValueError('Enter a brightness definition including its band.')
            less=action=='BRIGHTER' if p.map_brightness_kind=='MAGNITUDE' else action=='FAINTER'
            add_rule(p,column=p.map_brightness,op='LE' if less else 'GE',value=p.friendly_value); return
        if action=='TYPE':
            if p.expert: p.rule_stage='POST'
            if not p.map_type: raise ValueError('Choose a morphology/type column first.')
            add_rule(p,column=p.map_type,op='EQ',value=p.friendly_type); return
        if action=='ROWS': p.show_detail=False; return
        if action=='LOAD':
            session=selected_session(p)
            if session is None: raise ValueError('Choose a completed result.')
            load_session(p,session); return
        if action=='BUILDER': p.expert=False; p.status='Builder mode restored. Edited ADQL is retained.'; return
        if action=='EDIT':
            if not p.expert or p.query_text is None:
                entries,_=fields(context)
                try: sql=services.builder(specification(context,allow_empty_expert=True),entries[0][2])
                except ValueError:
                    sql='SELECT *\nFROM '+science.table_identifier(p.table_name)
                if p.query_text is None: p.query_text=bpy.data.texts.new('FRELLED catalogue ADQL')
                p.query_text.clear(); p.query_text.write(sql)
            p.expert=True
            if not bpy.app.background:
                bpy.ops.wm.window_new()
                window=context.window_manager.windows[-1]
                area=max(window.screen.areas,key=lambda a:a.width*a.height); area.type='TEXT_EDITOR'
                area.spaces.active.text=p.query_text
            return
        if action in ('DOWNLOAD','UPDATE'):
            ensure_region_filter(context)
            if retained_basic_result(p):
                if action=='DOWNLOAD' or science.rule_tree(rules(p),'PRE')['children']:
                    raise ValueError('This table was retained from a basic query. Use "After download" filters here, or run the basic query again to change its downloaded rows.')
                p.page=0; p.detail_index=-1; p.show_detail=False
                launch(context,evaluation_request(context),record=True); return
            if not p.expert and p.schema_key!=p.provider+'|'+p.table_name:
                raise ValueError('Use "Load columns" for the chosen service and table before download.')
            entries,source=fields(context); spec=specification(context)
            if not p.expert:
                for _,_,field in entries: services.builder(spec,field)
            if action=='UPDATE':
                matches=cached_downloads(p,spec,entries,source)
                if matches:
                    with hold_preview(): p.session_index=p.session_index if p.session_index in matches else matches[-1]
                    p.loaded_id=p.sessions[p.session_index].result_id
                    p.page=0; p.detail_index=-1; p.show_detail=False
                    launch(context,evaluation_request(context),record=True); return
            launch(context,dict(action='DOWNLOAD',spec=spec,source=source,
                entries=[dict(name=o.name if o else '3D cursor',bounds=b,field=f) for o,b,f in entries]),entries,refresh=action=='UPDATE')
            return
        if action in ('NEXT','PREVIOUS','DETAIL'):
            if action=='NEXT': p.page+=1
            if action=='PREVIOUS': p.page=max(0,p.page-1)
            if action=='DETAIL': p.detail_index=self.index; p.show_detail=True
            session=selected_session(p)
            if session is None: raise ValueError('Choose a completed result first.')
            browse_cached(p,session); return
        if action in ('PREVIEW','APPLY','HTML'):
            request=evaluation_request(context,html=action=='HTML')
            if action=='APPLY' and any(s.is_cursor for s in p.sessions if s.result_id in {r['id'] for r in request['sessions']}):
                raise ValueError('Cursor queries cannot create markers. Select a region and download its catalogue first.')
            launch(context,request,apply=action=='APPLY',record=True); return
        raise ValueError('Unknown catalogue action.')

class FRELLED_OT_catalogue_commit(bpy.types.Operator):
    bl_idname='frelled.catalogue_commit'
    bl_label='Update catalogue results'
    bl_options={'UNDO','INTERNAL'}
    def execute(self,context):
        if active is None or 'answer' not in active: return {'CANCELLED'}
        try: complete(active,active['answer'])
        except Exception as exc:
            from . import safety_limits
            if isinstance(exc, safety_limits.ObjectLimit):
                job = active
                def retry(mode):
                    job['object_mode'] = mode
                    complete(job, job['answer'])
                if safety_limits.choose(job['scene'], str(exc), retry, objects=True,
                        cancel=lambda: setattr(job['scene'].frelled_catalogues, 'status', 'Marker import cancelled. Previous objects retained.')):
                    return {'FINISHED'}
            active['error']=str(exc); return {'CANCELLED'}
        return {'FINISHED'}

def button(layout,text,action,index=-1,icon='NONE'):
    op=layout.operator('frelled.catalogue_action',text=text,icon=icon)
    op.action=action; op.index=index
    return op

def two_columns(layout):
    split=layout.split(factor=.5,align=False)
    return split.column(align=True),split.column(align=True)


def text_label(layout,**kwargs):
    # Unembossed labels use the editor's normal text colour, avoiding the
    # popup's dim menu-label colour. Disabled layouts still dim automatically.
    emboss=layout.emboss
    layout.emboss='NONE'
    try: layout.label(**kwargs)
    finally: layout.emboss=emboss


def text_checkbox(layout,data,name):
    # An explicit checkbox icon keeps the normal text colour in popup windows.
    row=layout.row(align=True); row.alignment='LEFT'
    row.prop(data,name,icon='CHECKBOX_HLT' if getattr(data,name) else 'CHECKBOX_DEHLT',emboss=False)


def dialog_label(layout,context,text,margin=32):
    # Popup labels do not wrap automatically. The invoking editor's region can
    # be much narrower than the dialog, so measure against the popup width.
    import blf
    scale=context.preferences.system.ui_scale
    blf.size(0,context.preferences.ui_styles[0].widget.points*scale)
    width=min(DIALOG_WIDTH*scale,context.window.width-40*scale)-margin*scale
    column=layout.column(align=True)
    for paragraph in text.splitlines():
        line=''
        for word in paragraph.split():
            candidate=f'{line} {word}' if line else word
            if line and blf.dimensions(0,candidate)[0]>width:
                text_label(column,text=line); line=word
            else: line=candidate
        if line: text_label(column,text=line)


def labelled_field(layout,data,property_name,label,factor=.34,alignment='RIGHT',icon='NONE'):
    split=layout.split(factor=factor,align=True)
    heading=split.row(align=True); heading.alignment=alignment; text_label(heading,text=label)
    value=split.row(align=True)
    value.prop(data,property_name,text='',icon=icon)


def draw_unit_choice(layout,p,field,label):
    labelled_field(layout,p,field+'_choice',label)
    if getattr(p,field+'_choice')=='CUSTOM':
        labelled_field(layout,p,'map_'+field,'Custom:')


def draw_catalogue_lookup(layout,p):
    left,right=two_columns(layout)
    left.enabled=not p.expert
    for property_name,label,action,caption in (('preset','Preset :','PRESET','Use preset'),
                                              ('table_search','Find tables :','TABLES','Find tables')):
        split=left.split(factor=.18,align=True)
        text_label(split,text=label)
        controls=split.split(factor=.70,align=True)
        field=controls.row(align=True)
        field.enabled=property_name=='preset' or p.preset=='CUSTOM'
        field.prop(p,property_name,text='',icon='VIEWZOOM' if property_name=='table_search' else 'NONE')
        action_layout=controls.row(align=True)
        action_layout.enabled=p.preset!='CUSTOM' if action=='PRESET' else p.preset=='CUSTOM'
        button(action_layout,caption,action)
    service,table=two_columns(right)
    provider=service.column(align=True); provider.enabled=p.expert or p.preset=='CUSTOM'
    labelled_field(provider,p,'provider','Service :',factor=.20,alignment='LEFT')
    button(service,'Catalogue documentation','DOCS',icon='HELP')
    table.enabled=not p.expert
    labelled_field(table,p,'table_name','Table :',factor=.16,alignment='LEFT')
    button(table,'Load columns','COLUMNS')


def draw_columns(layout,p,compact=False):
    if compact:
        left,right=two_columns(layout)
        labelled_field(left,p,'column_search','Find columns :',factor=.18,alignment='LEFT',icon='VIEWZOOM')
    else: layout.prop(p,'column_search',icon='VIEWZOOM')
    found=matching_columns(p)
    pages=max(1,(len(found)+7)//8); page=min(p.column_page,pages-1)
    grid=layout.column(align=True) if compact else layout
    if compact:
        split=right.split(factor=.45,align=True)
        labelled_field(split,p,'column_page_display','Page :',factor=.30)
        text_label(split,text=f'of {pages} · {len(found)} columns')
        if page==0:
            row=grid.row(align=True)
            retrieve=row.row(align=True); retrieve.enabled=not p.expert
            retrieve.prop(p,'retrieve_all',text=''); row.prop(p,'display_all',text='')
            text_label(row,text='All columns')
    else:
        row=layout.row(); text_label(row,text=f'{len(found)} columns · page {page+1}/{pages}'); row.prop(p,'column_page',text='Page (from 0)')
    for col in found[page*8:(page+1)*8]:
        row=grid.row(align=True)
        retrieve=row.row(align=True); retrieve.enabled=not p.expert
        retrieve.prop(col,'retrieve',text=''); row.prop(col,'display',text='')
        text_label(row,text=col.name+' ('+col.unit+')' if col.unit else col.name)
        text_label(row,text=science.column_description(col.description)[0][:88] or col.datatype)
        row.operator_context='INVOKE_DEFAULT'
        op=row.operator('frelled.catalogue_column_info',text='',icon='INFO'); op.column_name=col.name
    text_label(layout,text='Left checkbox: retrieve. Right checkbox: display. Search includes descriptions and UCDs.')

def draw_catalogue_mapping(layout,p):
    header,body=layout.panel_prop(p,'show_mapping')
    text_label(header,text='Column mappings')
    if body is None: return
    text_label(body,text='Specify which columns correspond to important parameters')
    text_label(body,text='Select those as given in the source table, not the conventions used in FRELLED – they will be converted automatically.')
    left,right=two_columns(body)
    for column,roles in ((left,(('ra','RA / longitude:'),('id','Object ID:'),('name','Common name:'))),
                         (right,(('dec','Dec / latitude:'),('prefix','Prefix:'),('spectral','Spectral measurement:')))):
        for role,label in roles: labelled_field(column,p,'map_'+role,label)
    labelled_field(left,p,'map_sky_frame','Sky frame:')
    labelled_field(right,p,'map_spectral_kind','Spectral convention:')
    draw_unit_choice(left,p,'ra_unit','RA / Long. unit:')
    draw_unit_choice(right,p,'dec_unit','Dec / Lat. unit:')
    draw_unit_choice(left,p,'spectral_unit','Velocity unit:')
    draw_unit_choice(right,p,'spectral_frame','Spectral reference frame:')
    text_label(body,text='The mappings describe the source table. No observer-frame correction.')

def draw_other_controls(layout,p,basic):
    text_label(layout,text='Other controls')
    left,right=two_columns(layout)
    for half,fields in ((left,((p,'row_limit','Maximum number of rows'),(p,'byte_limit_mb','Maximum file size (MB)'))),
                        (right,((basic,'fov','Query FOV'),(basic,'fov_units','FOV units')))):
        first,second=two_columns(half)
        for column,(data,property_name,label) in zip((first,second),fields):
            labelled_field(column,data,property_name,label+' :',factor=.65 if half==left else .40)

def draw_mapping(layout,p):
    layout.prop(p,'show_mapping',icon='TRIA_DOWN' if p.show_mapping else 'TRIA_RIGHT')
    if not p.show_mapping: return
    box=layout.box()
    text_label(box,text='Select those as given in the source table, not the conventions used in FRELLED – they will be converted automatically.')
    split=box.split(factor=.5)
    left=split.column(); right=split.column()
    for role in ('ra','dec','name','id'): left.prop(p,'map_'+role,text=p.bl_rna.properties['map_'+role].name)
    for role in ('type','spectral','brightness','aliases'): right.prop(p,'map_'+role,text=p.bl_rna.properties['map_'+role].name)
    row=box.row(); row.prop(p,'map_sky_frame'); row.prop(p,'map_ra_unit'); row.prop(p,'map_dec_unit')
    row=box.row(); row.prop(p,'map_spectral_kind'); row.prop(p,'map_spectral_unit'); row.prop(p,'map_spectral_frame')
    row=box.row(); row.prop(p,'map_brightness_kind'); row.prop(p,'map_brightness_key')
    text_label(box,text='The mappings describe the source table. No observer-frame correction.')


def filter_value_label(op):
    return {'EQ':'Exact value','NE':'Excluded value','LT':'Upper limit','LE':'Upper limit',
            'GT':'Lower limit','GE':'Lower limit','BETWEEN':'Lower limit','BETWEEN_EX':'Lower limit',
            'IN':'Values','CONTAINS':'String','STARTS':'String'}.get(op,'Value')


def group_container(layout):
    box=layout.box(); box.separator(factor=.35)
    gutter=box.split(factor=.015)
    gutter.column().label(text='')
    inner=gutter.split(factor=.985)
    body=inner.column(); inner.column().label(text='')
    return box,body


def filter_cells(layout,weights,leading=0):
    """Use a shared twelve-part grid, including each field's label."""
    remaining=sum(weights)+leading
    split=layout.row(align=True)
    if leading:
        split=split.split(factor=leading/remaining,align=True)
        split.column().label(text='')
        remaining-=leading
    cells=[]
    for weight in weights[:-1]:
        split=split.split(factor=weight/remaining,align=True)
        cells.append(split.row(align=True)); remaining-=weight
    cells.append(split.row(align=True))
    return cells


def draw_filters(layout,p,parent=0,depth=0):
    if depth>16: return
    if parent==0:
        text_label(layout,text='Filter groups',icon='FILTER')
        root_outer,box=group_container(layout)
        title,add_filter,add_group=filter_cells(box,[8,2,2])
        text_label(title,text='Group 0 : Global filters',icon='OUTLINER_COLLECTION')
        button(add_filter,'Add filter','RULE',0,icon='ADD')
        button(add_group,'Add group','GROUP',0,icon='ADD')
        dialog_label(box,bpy.context,'Group 0 filters apply to all subgroups. Adjacent groups are combined with AND. '
                     'Nested sub-groups can be combined with AND or OR.',margin=100)
        box.separator(factor=.4)
    else:
        box=layout
    children=[(i,r) for i,r in enumerate(p.rules) if r.parent==parent]
    if not children:
        text_label(box,text='No filters added yet.' if parent==0 else 'Add a filter to use this group.')
    for i,rule in children:
        if rule.kind=='GROUP':
            box.separator(factor=.35)
            outer,child=group_container(box)
            outer.enabled=not p.expert or rule.stage=='POST'
            title,stage,logic,remove=[cell.column(align=True) for cell in filter_cells(child,[6,2,2,2])]
            text_label(title,text='Group '+str(rule.id),icon='OUTLINER_COLLECTION')
            if parent==0:
                stage.enabled=not p.expert
                stage.prop(rule,'stage',text='')
            else: text_label(stage,text='Before download' if rule.stage=='PRE' else 'After download')
            logic.row(align=True).prop(rule,'logic',expand=True)
            button(logic,'Add filter','RULE',rule.id,icon='ADD')
            controls=remove.row(align=True); controls.separator(factor=.35)
            controls=controls.column(align=True)
            button(controls,'Remove group','REMOVE_GROUP',i,icon='REMOVE')
            button(controls,'Add group','GROUP',rule.id,icon='ADD')
            draw_filters(child,p,rule.id,depth+1)
            outer.separator(factor=.35)
            continue
        child=box.column(align=True)
        child.enabled=not p.expert or rule.stage=='POST'
        no_value=rule.op in ('KNOWN','UNKNOWN')
        title,stage,remove=filter_cells(child,[8,2,2])
        if no_value: title,stage,remove=[cell.column(align=True) for cell in (title,stage,remove)]
        text_label(title,text='Filter '+str(rule.id))
        if parent==0:
            stage.enabled=not p.expert
            stage.prop(rule,'stage',text='')
        else: text_label(stage,text='Before download' if rule.stage=='PRE' else 'After download')
        button(remove,'Remove filter','REMOVE_RULE',i,icon='REMOVE')
        if no_value:
            label=title.row(align=True); label.alignment='RIGHT'; text_label(label,text='Column:')
            stage.prop_search(rule,'column',p,'columns',text='')
            remove.prop(rule,'op',text='')
            box.separator(factor=.55)
            continue
        between=rule.op in ('BETWEEN','BETWEEN_EX')
        weights=[3,2,2,2,1] if between else [3,2,3,1]
        cells=filter_cells(child,weights,leading=12-sum(weights))
        column=cells[0].split(factor=.30,align=True)
        label=column.row(align=True); label.alignment='RIGHT'; text_label(label,text='Column:')
        column.row(align=True).prop_search(rule,'column',p,'columns',text='')
        cells[1].prop(rule,'op',text='')
        labelled_field(cells[2],rule,'value',filter_value_label(rule.op)+':',factor=.45 if between else 1/3,alignment='LEFT')
        if between: labelled_field(cells[3],rule,'upper','Upper limit:',factor=.45,alignment='LEFT')
        cells[-1].prop(rule,'unit_choice',text='')
        if rule_unit_get(rule)==len(RULE_UNITS):
            filter_cells(child,[2],leading=10)[0].prop(rule,'unit',text='Custom unit')
        box.separator(factor=.55)
    if parent==0: root_outer.separator(factor=.35)

class FRELLED_OT_catalogue_column_info(bpy.types.Operator):
    bl_idname='frelled.catalogue_column_info'
    bl_label='Catalogue column definition'
    column_name:StringProperty(options={'HIDDEN'})
    @classmethod
    def description(cls,context,properties):
        col=next((c for c in context.scene.frelled_catalogues.columns if c.name==properties.column_name),None)
        return (col.name+' ('+col.unit+') '+science.column_description(col.description)[0]) if col else 'Show the full column definition'
    def invoke(self,context,event):
        return context.window_manager.invoke_props_dialog(self,width=850,confirm_text='Close')
    def execute(self,context): return {'FINISHED'}
    def draw(self,context):
        import textwrap
        col=next((c for c in context.scene.frelled_catalogues.columns if c.name==self.column_name),None)
        if col:
            text_label(self.layout,text=col.name+' · '+col.datatype+' · '+(col.unit or 'No unit specified'))
            text_label(self.layout,text='UCD: '+(col.ucd or 'Not supplied'))
            description,missing,note=science.column_description(col.description)
            for line in textwrap.wrap(description or 'No description supplied.',width=95): text_label(self.layout,text=line)
            if missing: text_label(self.layout,text='Some rows may have no value in this column.')
            if note: text_label(self.layout,text='A catalogue note is available through "Catalogue documentation".')


class FRELLED_OT_catalogue_close(bpy.types.Operator):
    bl_idname='frelled.catalogue_close'
    bl_label='Close'
    bl_description='Closes the window without altering any settings'
    def execute(self,context): return {'FINISHED'}


class FRELLED_OT_catalogue_dialog(bpy.types.Operator):
    bl_idname='frelled.catalogue_dialog'
    bl_label='Advanced external query'
    bl_description='Open a new dialogue window for running more complex queries using additional databases (e.g. VizieR)'
    positioned:BoolProperty(options={'HIDDEN','SKIP_SAVE'})
    @classmethod
    def poll(cls,context): return bool(context.scene and context.scene.get('frelled_viewer'))
    def invoke(self,context,event):
        ensure_region_filter(context)
        if context.scene.frelled_catalogues.tab=='RESULTS': ensure_cached_preview(context)
        if not self.positioned and not bpy.app.background:
            # Blender anchors property dialogs to the mouse and exposes no centre
            # argument. Position its anchor after the warp event has been handled.
            window=context.window; area=context.area; region=context.region
            p=context.scene.frelled_catalogues; scale=context.preferences.system.ui_scale
            if p.tab=='CONDITIONS':
                rows=20+sum(2 if r.kind=='RULE' else 3 for r in p.rules)
                if p.provider in ('NED','SIMBAD') and not p.expert: rows+=1
            elif p.tab=='CATALOGUE': rows=19+(11 if p.show_columns else 0)+(11 if p.show_mapping else 0)+(5 if p.show_tables else 0)
            else:
                session=selected_session(p)
                preview=json.loads(session.preview_json) if session else {}
                if session is None: rows=14
                elif p.show_detail and preview.get('detail'): rows=22+min(8,len(preview['detail']))
                else: rows=20+1.25*len(preview.get('rows',[]))
            rows+=max(0,len(p.status.splitlines())-1)+(1 if active else 0)
            height=min(window.height-40,rows*20*scale)
            width=min(DIALOG_WIDTH*scale,window.width-40)
            window.cursor_warp(int(window.width/2-width*.1),int((window.height+height)/2-40*scale))
            def open_centred():
                try:
                    with bpy.context.temp_override(window=window,area=area,region=region):
                        bpy.ops.frelled.catalogue_dialog('INVOKE_DEFAULT',positioned=True)
                except ReferenceError: pass
                return None
            bpy.app.timers.register(open_centred,first_interval=.05)
            return {'FINISHED'}
        # The native title is not extensible. Draw its label and help action together.
        return context.window_manager.invoke_props_dialog(self,width=DIALOG_WIDTH,title='',confirm_text='Close')
    def execute(self,context):
        _DIALOG_REGIONS.pop(getattr(self,'_popup_pointer',None),None)
        return {'FINISHED'}
    def cancel(self,context):
        _DIALOG_REGIONS.pop(getattr(self,'_popup_pointer',None),None)
    def draw(self,context):
        p=context.scene.frelled_catalogues; root=self.layout
        if context.region_popup:
            self._popup_pointer=context.region_popup.as_pointer()
            _DIALOG_REGIONS[self._popup_pointer]=context.region_popup
        layout=root.column()
        layout.enabled=not active
        title=layout.split(factor=.95,align=True)
        text_label(title,text='Advanced external query')
        button(title,'','HELP_GLOBAL',icon='QUESTION')
        layout.separator(type='LINE')
        dialog_label(layout,context,'Workflow : set up the catalogue to use and configure its essential columns in the "Catalogue" tab. '
                     'Then set filters in the "Conditions" tab. '
                     'Finally, generate the output in the "Results" tab.')
        tabs=layout.split(factor=.95,align=True)
        row=tabs.row(align=True)
        for tab in ('CATALOGUE','CONDITIONS','RESULTS'): row.prop_enum(p,'tab',tab)
        button(tabs,'','HELP',icon='QUESTION')
        if p.tab=='CATALOGUE':
            text_label(layout,text='Find catalogues from online databases')
            draw_catalogue_lookup(layout,p)
            browse=layout.column(); browse.enabled=not p.expert
            header,body=browse.panel_prop(p,'show_tables')
            text_label(header,text='Browse tables')
            if body:
                if p.tables:
                    body.template_list('FRELLED_UL_catalogue_tables','',p,'tables',p,'table_index',rows=4)
                    if 0<=p.table_index<len(p.tables):
                        dialog_label(body,context,p.tables[p.table_index].description or 'No catalogue description supplied.',margin=80)
                else: text_label(body,text='Use "Find tables" to search the selected service.')
            header,body=layout.panel_prop(p,'show_columns')
            text_label(header,text='Column configuration')
            if body:
                text_label(body,text='Choose additional columns to retrieve and columns to show in the results')
                draw_columns(body,p,compact=True)
            draw_catalogue_mapping(layout,p)
            basic=context.scene.frelled_queries
            draw_other_controls(layout,p,basic)
            text_label(layout,text='Uses selected regions or the 3D cursor. 0 FOV uses the existing region/cursor rules.')
        elif p.tab=='CONDITIONS':
            row=layout.split(factor=.95*2/3,align=True)
            row.column().label(text='')
            expert,edit=filter_cells(row,[6,6])
            text_checkbox(expert,p,'expert')
            edit.enabled=p.expert
            button(edit,'Edit ADQL','EDIT')
            if p.expert:
                row=layout.row(); text_label(row,text='After-download filters')
                text_label(layout,text='Edited ADQL is sent unchanged to each selected region. Choose output mappings after download.')
                if p.query_text: text_label(layout,text='Query text: '+p.query_text.name)
            draw_filters(layout,p)
            if p.provider in ('NED','SIMBAD') and not p.expert:
                text_label(layout,text='The basic panel’s object type, redshift, range and survey-name exclusions also apply to downloads.')
            toggle,angular,velocity,prefixes=filter_cells(layout,[2,3,3,4])
            text_checkbox(toggle,p,'suppress_nearby')
            for cell,name in ((angular,'angular_threshold'),(velocity,'speed_threshold'),(prefixes,'major_prefixes')):
                cell.enabled=p.suppress_nearby
                if name=='major_prefixes': labelled_field(cell,p,name,'Major identifiers:',factor=.25,alignment='LEFT')
                else: labelled_field(cell,p,name,'Angular distance (arcsec):' if name=='angular_threshold' else 'Velocity difference (km/s):',factor=2/3,alignment='LEFT')
            dialog_label(layout,context,'Marker objects in close proximity to each other can be optionally hidden, preferring the object with a major catalogue name. '
                         'If none are major objects, the one with a redshift measurement is retained, otherwise one object is chosen at random.')
            button(layout,'Update catalogue','UPDATE')
        else:
            layout.template_list('FRELLED_UL_catalogue_sessions','',p,'sessions',p,'session_index',rows=3)
            text_label(layout,text='The selected result and checked results participate in marker updates and nearby-object filtering.')
            session=selected_session(p)
            if session:
                text_label(layout,text=f'{session.count} downloaded · {session.matched} matched · {session.suppressed} markers hidden · {session.visible} marker candidates')
                if not Path(bpy.path.abspath(session.manifest)).with_name('table.vot').is_file():
                    text_label(layout,text='Cached table is missing. Existing markers remain available.',icon='ERROR')
                elif p.loaded_id!=session.result_id:
                    text_label(layout,text='Select a cached result to preview it.',icon='INFO')
                else:
                    sort,direction,column_page,row_page=filter_cells(layout,[4,3,3,3])
                    labelled_field(sort,p,'sort_choice','Sort column:',factor=.24,alignment='LEFT')
                    direction.prop(p,'sort_direction',expand=True)
                    paging=column_page.split(factor=.75,align=True)
                    paging.prop(p,'result_column_page_display'); text_label(paging,text='of '+str(len(result_column_layout(p,context)[2])))
                    paging=row_page.split(factor=.75,align=True)
                    paging.prop(p,'result_page_display'); text_label(paging,text='of '+str(result_pages(p)))
                    preview=json.loads(session.preview_json)
                    if p.show_detail and preview.get('detail'):
                        details=layout.box(); text_label(details,text=f'Selected row details (catalogue row {p.detail_index+1})')
                        decision=preview.get('detail_suppression')
                        if decision: text_label(details,text=decision['reason']+'. Representative: '+decision['name'])
                        items=list(preview['detail'].items())
                        details.prop(p,'detail_page',text='Detail page (from 0)')
                        for name,value in items[p.detail_page*8:(p.detail_page+1)*8]:
                            text_label(details,text=name+': '+str(value)[:160])
                        button(layout,'Back to result rows','ROWS')
                    elif preview.get('columns'):
                        shown=preview['columns']
                        widths=preview.get('widths',[140]*len(shown))
                        weights=[64*context.preferences.system.ui_scale,*widths]
                        header=filter_cells(layout,weights)
                        text_label(header[0],text='Row')
                        for cell,name in zip(header[1:],shown):
                            col=next((c for c in p.columns if c.name==name),None)
                            text_label(cell,text=result_column_header(col) if col else name)
                        for offset,item in enumerate(preview['rows']):
                            cells=filter_cells(layout,weights)
                            number=item.get('number',preview.get('page',0)*8+offset+1)
                            button(cells[0],str(number)+(' *' if item.get('suppression') else ''),'DETAIL',item['index'])
                            for cell,value in zip(cells[1:],item['values']):
                                text_label(cell,text=str(value if value is not None else '—'))
                    row=layout.row(); markers=row.row(); markers.enabled=not session.is_cursor
                    button(markers,'Apply to markers','APPLY'); button(row,'Open HTML results','HTML')
                    if session.is_cursor: text_label(layout,text='Select a region and download its catalogue to create markers.')
            text_label(layout,text='Marker object limits are set in "FITS Management" → "Safety limits".')
        if active: button(root,'Cancel catalogue job','CANCEL')
        if p.status:
            dialog_label(root,context,p.status)
        root.separator(factor=.5)
        left,right=two_columns(root)
        left.label(text='')
        first,last=two_columns(right)
        first.label(text='')
        footer=last.split(factor=.40,align=True)
        footer.label(text='')
        footer.template_popup_confirm('frelled.catalogue_close',text='Close',cancel_text='')

CLASSES=(FRELLED_CatalogueColumn,FRELLED_CatalogueTable,FRELLED_CatalogueRule,FRELLED_CatalogueSession,
         FRELLED_CatalogueSettings,FRELLED_UL_catalogue_tables,FRELLED_UL_catalogue_sessions,
         FRELLED_OT_catalogue_action,FRELLED_OT_catalogue_commit,FRELLED_OT_catalogue_column_info,FRELLED_OT_catalogue_close,FRELLED_OT_catalogue_dialog)

