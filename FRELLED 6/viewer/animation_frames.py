"""Frame-local scientific preparation and viewport capture for the isolated worker."""
from copy import deepcopy
import json
import math
import os
from pathlib import Path
import shutil
import time
import uuid

import bpy
from mathutils import Matrix, Euler, Vector
from .animation_modules import recipe
from . import animation_setup, cache, geometry, jobs, modes, sampling, spectral, volumes
from . import figure_export, camera_animation, figures, figure_preview, regions, region_axes


def assign(group, values):
    """Batch RNA values without executing partially applied update callbacks."""
    for key, value in values.items():
        prop = group.bl_rna.properties.get(key)
        if prop and prop.type == 'ENUM': value = prop.enum_items[value].value
        group[key] = value


class Frames:
    def __init__(self, context, record, directory, report, *, output=None, interval=None, overwrite=False):
        self.context, self.scene, self.record = context, context.scene, record
        self.window = context.window or context.window_manager.windows[0]
        self.area = context.area if context.area and context.area.type=='VIEW_3D' else next(a for a in self.window.screen.areas if a.type=='VIEW_3D')
        self.region = next(r for r in self.area.regions if r.type=='WINDOW')
        self.directory, self.report = Path(directory), report
        self.output, self.format = recipe.output_path(record,output)
        self.paths = recipe.frame_paths(record,output,interval)
        self.first,self.last = interval or (record['start']['frame'],record['end']['frame'])
        self.overwrite = overwrite
        self.stats = dict(frames=0, exports=0, regenerations=0, rebuilds=0, last_frame=None, timings=[])
        self.signature = self.map_signature = None
        self.map_placements = []
        self.transient_tokens = set()
        self.frame_directory = None
        end = record['end']
        self.owner = next((ob for ob in self.scene.objects if ob.get('frelled_animation_id')==end['region']),None)
        if self.owner is None: raise ValueError('The prepared scene is missing its animation region.')
        self.cam = figure_export.camera_for(self.scene,self.owner)
        if self.cam is None: raise ValueError('The prepared camera is missing.')
        self.original_tokens = {v['source_token'] for v in volumes.entries(self.scene)}
        self.product = end.get('product')
        self.select_owner()
        fixed = end['fixed']
        if 'renderer' in fixed:
            assign(self.scene.frelled_encoding, {'renderer': fixed['renderer']})
        assign(self.scene.frelled_figures,fixed['figures'])
        assign(self.scene.frelled_analysis,fixed['analysis'])
        assign(self.cam.data.frelled_image,fixed['image'])
        assign(self.scene.frelled,fixed['height'])
        self.scene.frelled['show_fits'] = fixed['show_fits']
        self.scene.frelled['region_clip'] = fixed['region_clip']
        self.scene['frelled_components'] = fixed.get('components',False)
        self.scene['frelled_header_overrides'] = json.dumps(fixed.get('headers',{}))
        # Stage 16 owns time. Native handlers must not apply a second turntable or Timeline limit.
        for cam in figure_export.cameras(self.scene): cam.data.frelled_animation['turn_frames'] = 0
        camera_animation._recording = self.cam
        self.scene['frelled_mode'] = end['mode']
        self.scene['frelled_projection'] = end['projection']
        self.scene['frelled_negative'] = end['negative']
        self.scene.frelled_mapping['product'] = self.scene.frelled_mapping.bl_rna.properties['product'].enum_items[self.product or 'AXES'].value
        self.output.parent.mkdir(parents=True,exist_ok=True)

    def select_owner(self):
        for ob in self.context.selected_objects: ob.select_set(False)
        self.owner.hide_set(False)
        self.owner.select_set(True)
        self.context.view_layer.objects.active = self.owner

    def discard_geometry(self):
        token = self.scene.get('frelled_dataset')
        geometry.dispose_dataset(token)
        for token in self.transient_tokens | self.original_tokens: geometry.dispose_dataset(token)
        self.transient_tokens.clear()
        self.original_tokens.clear()
        self.signature = None

    def manifest(self, vid, item, state):
        original = self.record['start']['volumes'][vid]
        indices = sampling.indices(original['manifest']['shape'],item['sparse_factor'],item['projections'])
        ident = cache.identity(item['source'])
        if ident != self.record['source_records'][str(Path(item['source']).resolve())]:
            raise ValueError('FITS source changed during animation: '+item['source'])
        if recipe.can_reuse(self.record,vid,state,source_identity=ident,indices=indices):
            manifest = sampling.subset(original['manifest'],item['projections'])
            return manifest, 'animation-original-'+vid, False
        self.report(f'Exporting FITS for frame {state["frame"]}',self.stats)
        request = dict(version=2,operation='export',source=str(Path(item['source']).resolve()),
            source_identity=ident,exporter=cache.exporter_id(),
            storage=item.get('storage', 'PNG16'),
            settings=dict(item['export'],log=item.get('export_log', original['manifest']['settings']['log'])),
            sparse_factor=item['sparse_factor'],workers=min(4,os.cpu_count() or 1))
        job = jobs.export_transient(self.scene,request,item['projections'],self.frame_directory)
        try:
            while True:
                result = jobs.transient_result(job)
                if result is not None: break
                time.sleep(.02)
        finally:
            jobs.release_worker(job,stop=True)
        self.stats['exports'] += 1
        token = 'animation-transient-'+uuid.uuid4().hex
        self.transient_tokens.add(token)
        return result,token,True

    def build(self, state):
        if not state['volumes']:
            return False
        entries, transient = [],False
        for vid,item in state['volumes'].items():
            manifest,source_token,temporary = self.manifest(vid,item,state)
            transient |= temporary
            entries.append(dict(id=vid,source_token=source_token,source_identity=cache.identity(item['source']),
                name=item['name'],manifest=manifest,banks={m:deepcopy(item['display']) for m in ('3D','2D')},visible=item['visible']))
        common = entries[0]['manifest']
        if any(e['manifest']['indices'] != common['indices'] for e in entries):
            raise ValueError('All animated volumes must use identical projection sampling.')
        signature = json.dumps([(e['id'],e['manifest']['projections'],e['manifest']['settings']) for e in entries],sort_keys=True)
        if signature != self.signature:
            old = self.scene.get('frelled_dataset')
            old_sources = {v['source_token'] for v in volumes.entries(self.scene)}
            token = 'animation-'+uuid.uuid4().hex
            for _ in volumes.build(self.scene,entries,token,state['mode']): pass
            self.scene['frelled_dataset'] = token
            self.scene['frelled_manifest'] = json.dumps(common)
            volumes.write(self.scene,entries)
            self.scene['frelled_active_volume'] = state['active_volume']
            geometry.dispose_dataset(old)
            current = {e['source_token'] for e in entries}
            for source in old_sources-current: geometry.dispose_dataset(source)
            self.signature = signature
            self.stats['rebuilds'] += 1
        else:
            # Keep the source tokens of the already constructed material graph.
            current = volumes.entries(self.scene)
            for existing in current:
                item = state['volumes'][existing['id']]
                existing['banks'][state['mode']] = deepcopy(item['display'])
                existing['visible'] = item['visible']
            volumes.write(self.scene,current)
        active = state['volumes'][state['active_volume']]
        modes.restore(self.scene,active['display'])
        volumes.update_all(self.scene)
        self.scene.frelled['data_min'],self.scene.frelled['data_max'] = active['export']['low'],active['export']['high']
        return transient

    def display(self,state):
        scene = self.scene
        assign(scene.frelled,{key:state['global'][key] for key in ('spectral_stretch','height_scale')})
        scene.frelled_figures['background'] = state['global']['background']
        figures.apply(scene)
        spectral.apply(scene)
        regions.apply_stretch(scene)
        from . import map_layers, renzograms, isosurfaces, flux_contours, maps, region_annotations
        map_layers.apply_stretch(scene)
        for module in (renzograms,isosurfaces,flux_contours,maps): module.update(scene)
        region_annotations.sync_orphans(scene)
        self.context.view_layer.update()

    def map(self,state):
        if self.product and self.scene.frelled.spectral_stretch == 0:
            # Science uses the fixed region in voxel coordinates even when the display is flattened.
            from . import map_layers
            self.scene.frelled['spectral_stretch'] = 1.
            regions.apply_stretch(self.scene)
            map_layers.apply_stretch(self.scene)
            self.context.view_layer.update()
            try: self._map(state)
            finally:
                self.scene.frelled['spectral_stretch'] = 0.
                regions.apply_stretch(self.scene)
                map_layers.apply_stretch(self.scene)
                from . import renzograms,isosurfaces
                renzograms.update(self.scene); isosurfaces.update(self.scene)
            return
        self._map(state)

    def _map(self,state):
        key = self.product
        if not key: return
        self.select_owner()
        from . import maps,flux_contours,renzograms,isosurfaces,fits_headers
        module = maps if key in maps.KEYS else flux_contours if key in flux_contours.KEYS else renzograms if key=='RENZOGRAM' else isosurfaces
        props = getattr(self.scene.frelled_mapping,key.lower())
        assign(props,state['map'])
        source = self.record['end']['fixed']['analysis']['filepath']
        followed = next((vid for vid in self.record.get('sequences',{}) if
            Path(self.record['end']['volumes'][vid]['source']).resolve()==Path(source).resolve()),None)
        actual = state['volumes'][followed]['source'] if followed else source
        self.scene.frelled_analysis['filepath'] = actual
        # Adapt header byte offsets to the current sequence member while preserving the accepted overlay.
        overlay = deepcopy(self.record['end']['fixed'].get('headers',{}).get(str(Path(source).resolve())))
        if overlay and Path(actual).resolve()!=Path(source).resolve():
            adapted = fits_headers.original(actual)
            adapted['header'] = overlay['header']
            overlay = adapted
        bounds = region_axes.bounds(self.scene,self.owner)
        signature = json.dumps(dict(source=cache.identity(actual),bounds=[[round(v,5) for v in row] for row in bounds],
            overlay=overlay,parameters={k:state['map'][k] for k in recipe.SCIENCE_FIELDS[key]}),sort_keys=True)
        objects = [ob for ob in module.objects(self.scene) if ob.get('frelled_mapping_region')==self.owner
                   and ob.get('frelled_mapping_product')==key]
        placements = [dict(matrix=ob.matrix_world.copy(),stretch=ob.get('frelled_map_stretch'),
            depth=ob.get('frelled_map_unstretched_y'),hidden=bool(ob.get('frelled_mapping_hidden',False)))
            for ob in objects if ob.get('frelled_map_plane')]
        if placements:
            self.map_placements = placements
        else:
            placements = deepcopy(self.map_placements)
            stretch = self.scene.frelled.spectral_stretch
            for position in placements:
                old = position['stretch']
                if old is not None and old != stretch:
                    matrix = position['matrix']
                    matrix.translation.y = matrix.translation.y*stretch/old if old else (position['depth'] or 0.)*stretch
                    position['stretch'] = stretch
        with fits_headers.using(overlay):
            if signature != self.map_signature:
                self.report(f'Generating {key.lower()} for frame {state["frame"]}',self.stats)
                # Animation products are transient. Do not append per-frame histories to the user's project.
                generate = getattr(module.generate,'__wrapped__',module.generate)
                try:
                    if key in maps.KEYS or key in flux_contours.KEYS: generate(self.context,key)
                    else: generate(self.context)
                except ValueError as exc:
                    empty = str(exc) in {
                        'No contours cross the selected levels within the region. Previous maps retained.',
                        'No contours cross this level within the region. Previous maps retained.',
                        'No surfaces cross the selected levels within the region. Previous maps retained.',
                        'The map has constant flux, with no contour crossings.',
                        'The region contains constant data, with no contour crossings.',
                        'The region contains constant data, with no surface crossings.',
                    }
                    if not empty: raise
                    # An empty animated level is a valid frame, rather than a reason to retain an earlier level.
                    for ob in list(module.objects(self.scene)):
                        if ob.get('frelled_mapping_region')==self.owner and ob.get('frelled_mapping_product')==key:
                            module.remove(ob)
                    if key in ('RENZOGRAM','ISOSURFACES'):
                        from . import renzogram_legend,isosurface_legend
                        (renzogram_legend if key=='RENZOGRAM' else isosurface_legend).remove_owner(self.owner)
                self.stats['regenerations'] += 1
                self.map_signature = signature
                replacement = [ob for ob in module.objects(self.scene) if ob.get('frelled_mapping_region')==self.owner
                               and ob.get('frelled_mapping_product')==key and ob.get('frelled_map_plane')]
                for ob,position in zip(replacement,placements):
                    ob.matrix_world = position['matrix']
                    ob['frelled_mapping_hidden'] = position['hidden']
                    if position['stretch'] is not None: ob['frelled_map_stretch'] = position['stretch']
                    if position['depth'] is not None: ob['frelled_map_unstretched_y'] = position['depth']
            module.appearance(props,self.context)
            module.update(self.scene)
        from . import renzogram_legend,isosurface_legend,map_legend
        for module in (renzogram_legend,isosurface_legend): module.update(self.scene)
        region_axes.update(self.scene)

    def camera(self,state):
        p = state['camera']
        cam = self.cam
        if not self.record.get('animate_camera',True):
            cam.matrix_world = Matrix(p['matrix'])
        else:
            azimuth = p['base_azimuth']+(state['frame']-1)*360/p['turn_frames'] if p.get('turn_frames') else p['azimuth']
            a,z = math.radians(p['altitude']),math.radians(azimuth)
            target = Vector(tuple(p['target_'+axis] for axis in 'xyz'))
            location = target+Vector((math.cos(a)*math.sin(z),-math.cos(a)*math.cos(z),math.sin(a)))*p['distance']
            cam.matrix_world = Matrix.LocRotScale(location,Euler((math.pi/2-a,0,z)),Vector((1,1,1)))
        cam.data.type = p['projection']
        assign(cam.data.frelled_image,{key:p[key] for key in ('fov','perspective_fov')})
        figure_export.update_camera(cam.data.frelled_image,self.context)
        self.context.view_layer.update()
        if state['mode']=='2D':
            self.scene['frelled_projection'] = state['projection']
            n = len(modes.manifest(self.scene)['projections'][state['projection']])
            self.scene.frame_set(min(state['slice'],n))
            modes.sync_slice(self.scene)
            if self.scene.get('frelled_slice_error'): raise RuntimeError('The requested 2D slice could not be prepared.')
        camera_animation.prepare_view(self.scene,cam)
        # Keep the native sync handler from interpreting this frame as a manual camera edit.
        cam.data.frelled_animation['last_matrix'] = [v for row in cam.matrix_world for v in row]
        figure_export.clipping(cam)

    def frame(self, number):
        with bpy.context.temp_override(window=self.window,area=self.area,region=self.region):
            self.context = bpy.context
            return self._frame(number)

    def _frame(self, number):
        started = time.perf_counter()
        state = recipe.evaluate(self.record,number)
        recipe.validate_frame(state)
        self.frame_directory = self.directory/f'frame-{number}'
        self.frame_directory.mkdir()
        self.report(f'Preparing frame {number}',self.stats)
        transient = self.build(state)
        self.display(state)
        from . import particle_animation
        particle_animation.apply(self.scene, state)
        self.map(state)
        self.camera(state)
        prepared = time.perf_counter()
        path = self.paths[number-self.first]
        if path.exists() and not self.overwrite: raise FileExistsError('Output appeared during animation: '+str(path))
        temporary = self.frame_directory/('render'+path.suffix)
        self.report(f'Rendering frame {number}',self.stats)
        # Re-enter capture state for every frame so rebuilt materials receive clipping and visibility effects.
        with figure_preview.suspended(self.scene), figure_export.capture_state(self.context,self.cam,animation=True):
            settings = self.scene.render.image_settings
            settings.media_type = 'IMAGE'; settings.file_format = self.format
            settings.color_mode,settings.color_depth = 'RGB','8'
            image = particle_animation.capture(self.context, self.cam)
            if image is None:
                result = bpy.ops.render.opengl(write_still=False,view_context=True)
                if result != {'FINISHED'}: raise RuntimeError('Viewport capture failed.')
                image = bpy.data.images.get('Render Result')
                if image is None: raise RuntimeError('No rendered frame was returned.')
                image.save_render(str(temporary),scene=self.scene)
            else:
                try: image.save_render(str(temporary),scene=self.scene)
                finally: bpy.data.images.remove(image)
        # Cross-volume destinations cannot use os.replace from the job folder.
        publish = path.with_name('.frelled-'+self.directory.parent.name+'-'+uuid.uuid4().hex[:12]+path.suffix)
        recipe.write_json(self.directory.parent/'publication.json',dict(path=str(publish),destination=str(path)))
        try:
            with temporary.open('rb') as src, publish.open('xb') as dst:
                shutil.copyfileobj(src,dst); dst.flush(); os.fsync(dst.fileno())
            if self.overwrite: os.replace(publish,path)
            else: os.rename(publish,path)  # Windows refuses an existing destination atomically.
        finally:
            publish.unlink(missing_ok=True)
            (self.directory.parent/'publication.json').unlink(missing_ok=True)
        self.stats['frames'] += 1
        self.stats['last_frame'] = number
        if transient:
            self.discard_geometry()
        # No PNGs from this frame remain live when its directory is deleted.
        shutil.rmtree(self.frame_directory)
        finished = time.perf_counter()
        timing = dict(frame=number, path=str(path), prepare=prepared-started, total=finished-started)
        timing['message'] = f'{path}: {timing["total"]:.3f} s'
        self.stats['timings'].append(timing)
        print('FRELLED: '+timing['message'],flush=True)
        self.report(f'Rendered frame {number} ({self.stats["frames"]}/{len(self.paths)})',self.stats)

    def close(self):
        camera_animation._recording = None
