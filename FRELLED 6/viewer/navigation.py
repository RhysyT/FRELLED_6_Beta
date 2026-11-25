"""Cursor navigation with optional automatic coordinate synchronisation."""
from . import runtime_locations
from pathlib import Path
import atexit
import json
import math
import subprocess
import time
from types import SimpleNamespace

import bpy
import numpy as np
from bpy.props import StringProperty, EnumProperty, FloatProperty, IntProperty, BoolProperty, FloatVectorProperty
from astropy import units as u
from astropy.coordinates import SkyCoord
from mathutils import Vector
from . import coordinates, navigation_coordinates as science, modes, geometry, operations

_updating = False
_sources = {}
_cursor_states = {}
_lookup = None
PLACEHOLDER = 'Source name e.g. M74'


def source(scene):
    a = scene.frelled_analysis
    if not a.filepath.strip(): raise ValueError('Select an Analysis FITS file first.')
    path = Path(bpy.path.abspath(a.filepath)).resolve(); stat = path.stat()
    convention = 'DEFAULT' if a.convention == 'PIXELS' else a.convention
    from . import fits_headers
    key = (str(path), stat.st_size, stat.st_mtime_ns, a.rest_frequency, convention, scene.frelled_navigation.sky, fits_headers.token(path))
    cached = _sources.get(scene.as_pointer())
    if cached is None or cached[0] != key:
        result = coordinates.Source(str(path), a.rest_frequency, convention, scene.frelled_navigation.sky)
        _sources[scene.as_pointer()] = (key, result)
    return _sources[scene.as_pointer()][1]


def projection(scene):
    return scene.get('frelled_projection', 'XY')


def display_source(scene):
    if not scene.frelled.filepath.strip(): raise ValueError('Select a Display FITS file first.')
    path = bpy.path.abspath(scene.frelled.filepath)
    _, meta, identity = coordinates.read_header(path, use_edits=False)
    return SimpleNamespace(meta=meta, identity=identity, extent=np.asarray(meta['shape'][::-1]))


def lock_cursor_to_slice(scene):
    if not slice_cursor_locked(scene):
        return
    p = projection(scene); manifest = modes.manifest(scene)
    indices = manifest['indices'][p]
    index = indices[max(0, min(len(indices)-1, scene.frame_current-1))]
    from . import spectral
    value = spectral.position(p, index, manifest['shape'], scene.frelled.spectral_stretch)
    axis = geometry.AXES[p]
    if scene.cursor.location[axis] != value:
        scene.cursor.location[axis] = value
        show_cursor(scene)


def slice_cursor_locked(scene):
    return (modes.current(scene) == '2D' and scene.frelled.show_fits and
            bool(scene.get('frelled_dataset')) and not scene.get('frelled_slice_error'))


def region_frame(context, p):
    """Nearest available original slice to a single selected region's centre."""
    from . import regions
    scene = context.scene
    if modes.current(scene) != '2D' or not modes.ready(scene, '2D'): return None
    selected = regions.selected(context)
    if len(selected) != 1: return None
    context.view_layer.update()
    ob = selected[0].evaluated_get(context.evaluated_depsgraph_get())
    axis = geometry.AXES[p]
    values = [(ob.matrix_world @ Vector(v))[axis] for v in ob.bound_box]
    centre = (min(values)+max(values))/2
    stretch = scene.frelled.spectral_stretch
    if p == 'XY':
        if stretch:
            centre /= stretch
        else:
            original = selected[0]
            if 'frelled_zero_vertices' not in original: return modes.frame_for(scene, p)
            points = np.asarray(original['frelled_zero_vertices']).reshape(-1,3)
            matrix = np.asarray(original['frelled_zero_matrix']).reshape(4,4)
            depths = (points @ matrix[:3,:3].T + matrix[:3,3])[:,1]
            centre = (depths.min()+depths.max())/2/original['frelled_zero_stretch']
    indices = np.asarray(modes.manifest(scene)['indices'][p])
    return int(np.argmin(np.abs(indices-centre)))+1


def to_world(scene, pixels):
    q = np.asarray(pixels, dtype=float)+coordinates.OFFSETS[projection(scene)]
    return (float(q[0]), float(q[2]*scene.frelled.spectral_stretch), float(q[1]))


def cursor_pixels(scene):
    stretch = scene.frelled.spectral_stretch
    if stretch <= 0: raise ValueError('Set spectral stretch above zero to locate the cursor in the cube.')
    x, z, y = scene.cursor.location
    return np.array((x,y,z/stretch))-coordinates.OFFSETS[projection(scene)]


def show_cursor(scene):
    for window in bpy.context.window_manager.windows:
        if window.scene == scene:
            for area in window.screen.areas:
                if area.type == 'VIEW_3D':
                    area.spaces.active.overlay.show_cursor = True
                    area.tag_redraw()


def clicked_location(context, coord):
    """Unproject at cursor depth without float32 near-plane cancellation."""
    scene = context.scene
    view = context.region_data
    region = context.region
    matrix = np.asarray(view.perspective_matrix, dtype=np.float64)
    view_matrix = np.asarray(view.view_matrix, dtype=np.float64)
    depth = np.array((*scene.cursor.location, 1.), dtype=np.float64)
    ndc = (2*coord[0]/region.width-1, 2*coord[1]/region.height-1)
    rows = [matrix[i]-ndc[i]*matrix[3] for i in range(2)]
    if slice_cursor_locked(scene):
        # Stay on the displayed slice, including an oblique perspective view.
        lock_cursor_to_slice(scene)
        axis = geometry.AXES[projection(scene)]
        plane = np.eye(3)[axis]
        plane_value = scene.cursor.location[axis]
    else:
        z = float((view_matrix @ depth)[2])
        if view.is_perspective and z >= 0:
            depth[:3] = view.view_location
            z = float((view_matrix @ depth)[2])
        plane = view_matrix[2, :3]
        plane_value = z-view_matrix[2, 3]
    coefficients = np.array([rows[0][:3], rows[1][:3], plane])
    try:
        result = np.linalg.solve(coefficients, (-rows[0][3], -rows[1][3], plane_value))
    except np.linalg.LinAlgError as exc:
        raise ValueError('The cursor cannot be placed in this view.') from exc
    if not np.isfinite(result).all():
        raise ValueError('The cursor cannot be placed in this view.')
    return Vector(result)


def place(scene, pixels, follow_slice=True):
    q = np.asarray(pixels, dtype=float)
    if not np.isfinite(q).all(): raise ValueError('Enter finite pixel coordinates.')
    scene.cursor.location = to_world(scene, q)
    show_cursor(scene)
    if follow_slice and modes.current(scene) == '2D' and scene.get('frelled_dataset'):
        p = projection(scene)
        indices = np.array(modes.manifest(scene)['indices'][p])
        axis = {'XY':2,'XZ':1,'ZY':0}[p]
        frame = int(np.argmin(np.abs(indices-q[axis])))+1
        scene.frame_set(frame)
    lock_cursor_to_slice(scene)
    sync_cursor(scene)


def sync_cursor(scene, force=False):
    """Read cursor changes through the existing viewport timer, without RNA loops."""
    if _updating or not scene.frelled_navigation.auto: return
    p = scene.frelled_navigation
    signature = (tuple(scene.cursor.location), projection(scene), scene.frelled.spectral_stretch,
                 spectral_context(scene), p.sky)
    key = scene.as_pointer()
    if not force and _cursor_states.get(key) == signature: return
    _cursor_states[key] = signature
    try: where(scene)
    except Exception as exc: p.status = 'Cursor coordinate update unavailable: '+str(exc)
    for window in bpy.context.window_manager.windows:
        if window.scene == scene:
            for area in window.screen.areas:
                if area.type == 'VIEW_3D': area.tag_redraw()


def auto_changed(p, context):
    if p.auto: sync_cursor(p.id_data, force=True)
    else: _cursor_states.pop(p.id_data.as_pointer(), None)


def coordinate_changed(p, context):
    if _updating or not p.auto: return
    try: take(p.id_data)
    except Exception as exc: p.status = 'Cursor not positioned: '+str(exc)


def set_pixels(scene, pixels):
    global _updating
    previous = _updating; _updating = True
    try: scene.frelled_navigation.pixels = pixels
    finally: _updating = previous


def sexagesimal(p):
    """Populate numeric triplets, with an explicit sign for -00 degree latitudes."""
    scale = 15 if p.sky == 'ICRS' else 1
    total = round((p.longitude%360)/scale*3600, 6)
    major, tail = divmod(total, 3600); minute, second = divmod(tail,60)
    p.lon_major, p.lon_minute, p.lon_second = int(major) % (24 if scale==15 else 360), int(minute), second
    total = round(abs(p.latitude)*3600,6)
    major, tail = divmod(total,3600); minute, second = divmod(tail,60)
    p.lat_negative = math.copysign(1,p.latitude) < 0
    p.lat_major, p.lat_minute, p.lat_second = int(major), int(minute), second


def set_sky(p, longitude, latitude):
    global _updating
    previous = _updating; _updating = True
    try:
        p.longitude, p.latitude = longitude%360, latitude
        sexagesimal(p)
    finally: _updating = previous


def decimal_changed(p, context):
    if _updating: return
    set_sky(p, p.longitude, p.latitude)
    coordinate_changed(p, context)


def sex_changed(p, context):
    if _updating: return
    lon = (p.lon_major+p.lon_minute/60+p.lon_second/3600)*(15 if p.sky=='ICRS' else 1)
    lat = (p.lat_major+p.lat_minute/60+p.lat_second/3600)*(-1 if p.lat_negative else 1)
    set_sky(p, lon, max(-90,min(90,lat)))
    coordinate_changed(p, context)


def sky_changed(p, context):
    if _updating: return
    old = p.get('previous_sky','ICRS')
    sky = SkyCoord(p.longitude*u.deg, p.latitude*u.deg, frame='icrs' if old=='ICRS' else 'galactic')
    target = sky.transform_to('icrs' if p.sky=='ICRS' else 'galactic')
    set_sky(p, target.spherical.lon.deg, target.spherical.lat.deg)
    p['previous_sky'] = p.sky
    if p.auto: sync_cursor(p.id_data, force=True)


def pixels_changed(p, context):
    if _updating: return
    try:
        place(p.id_data, p.pixels)
        p.status = 'Cursor positioned from pixel coordinates.'
    except Exception as exc: p.status = str(exc)


def refresh_spectral(scene):
    """Analysis scheme edits refresh the quantity at the entered pixel position."""
    if not hasattr(scene, 'frelled_navigation'): return
    p = scene.frelled_navigation
    if p.source_name == 'Enter the name of a source here e.g. M74': p.source_name = PLACEHOLDER
    context = spectral_context(scene)
    if p.get('spectral_context') == context: return
    if p.auto:
        sync_cursor(scene, force=True)
        return
    try:
        src = source(scene)
        value = src.evaluate([p.pixels])[0,2]
        if np.isfinite(value): p.spectral = value
        p.spectral_title = src.spec_title
        p['spectral_context'] = context
    except Exception:
        p.spectral_title = 'Spectral coordinate'


def spectral_context(scene):
    a = scene.frelled_analysis
    return json.dumps([a.filepath, a.rest_frequency, a.convention])


def read_pixels(scene, pixels):
    global _updating
    previous = _updating; _updating = True
    try: _read_pixels(scene, pixels)
    finally: _updating = previous


def _read_pixels(scene, pixels):
    p = scene.frelled_navigation
    set_pixels(scene, pixels)
    src = source(scene)
    world = src.evaluate([pixels])[0]
    if src.celestial is not None and np.isfinite(world[:2]).all():
        set_sky(p, *world[:2])
        message = 'Cursor coordinates updated.'
    else: message = 'Pixel coordinates updated; sky WCS unavailable here.'
    if np.isfinite(world[2]): p.spectral = world[2]
    p.spectral_title = src.spec_title
    p['spectral_context'] = spectral_context(scene)
    p.status = message


def where(scene):
    read_pixels(scene, cursor_pixels(scene))


def take(scene):
    p = scene.frelled_navigation; src = source(scene)
    pixels = science.inverse(src, [p.longitude,p.latitude,p.spectral], cursor_pixels(scene))
    place(scene, pixels)
    if p.auto: where(scene)
    else: set_pixels(scene, pixels)
    p.status = 'Cursor positioned at the specified coordinates.'


def centre(scene):
    src = source(scene)
    pixels = src.extent/2-coordinates.OFFSETS[projection(scene)]
    place(scene, pixels)
    scene.frelled_navigation.status = 'Cursor centred on the Analysis cube.'


def centre_loaded(scene, shape):
    """Successful loads centre the cursor without depending on Analysis WCS."""
    pixels = np.asarray(shape[::-1], dtype=float)/2-coordinates.OFFSETS[projection(scene)]
    place(scene, pixels, follow_slice=False)
    set_pixels(scene, pixels)
    try:
        read_pixels(scene, pixels)
        scene.frelled_navigation.status = ''
    except Exception as exc:
        scene.frelled_navigation.status = 'Cursor centred; coordinate readout unavailable: '+str(exc)


def view_area(context):
    if context.area and context.area.type == 'VIEW_3D': return context.area
    areas = [a for a in context.screen.areas if a.type == 'VIEW_3D'] if context.screen else []
    if not areas: raise ValueError('A 3D viewport is required.')
    return max(areas, key=lambda a:a.width*a.height)


@operations.blocking('Finding the peak…')
def peak(scene, context):
    area = view_area(context)
    direction = area.spaces.active.region_3d.view_rotation @ Vector((0,0,1))
    nearest = geometry.choose_projection(direction)
    pixels = science.peak(display_source(scene), cursor_pixels(scene), nearest)
    place(scene, pixels)
    scene.frelled_navigation.status = 'Cursor at peak along the '+nearest+' viewing axis.'


def lookup_signature(scene):
    a, p = scene.frelled_analysis, scene.frelled_navigation
    return (p.source_name, a.filepath, a.rest_frequency, a.convention, p.sky, p.longitude, p.latitude, p.spectral)


def apply_lookup(scene, result):
    global _updating
    previous = _updating; _updating = True
    try: _apply_lookup(scene, result)
    finally: _updating = previous
    if not result.get('error'): coordinate_changed(scene.frelled_navigation, bpy.context)


def _apply_lookup(scene, result):
    p = scene.frelled_navigation
    if result.get('error'):
        p.status = result['error']+' Existing coordinates retained.'
        return
    target = SkyCoord(result['ra']*u.deg, result['dec']*u.deg, frame='icrs').transform_to(
        'icrs' if p.sky=='ICRS' else 'galactic')
    set_sky(p, target.spherical.lon.deg, target.spherical.lat.deg)
    status = 'Sky coordinates found ('+result['provider']+'). '
    if result.get('redshift') is None:
        status += ('Catalogue redshift unavailable. ' if not result.get('note') else '')
        status += 'Existing spectral coordinate retained.'
    else:
        try:
            src = source(scene)
            p.spectral = science.from_redshift(src, result['redshift'])
            p.spectral_title = src.spec_title
            p['spectral_context'] = spectral_context(scene)
            status += 'Spectral coordinate found (catalogue redshift).'
        except Exception:
            status += 'Catalogue redshift found, but conversion unavailable; existing value retained.'
    if result.get('note'): status += ' '+result['note']
    p.status = status


def poll_lookup():
    global _lookup
    if _lookup is None: return None
    scene, process, signature, started = _lookup
    if process.poll() is None and time.monotonic()-started < 45: return .1
    _lookup = None
    try:
        if process.poll() is None:
            process.kill(); process.communicate(timeout=2)
            raise ValueError('Name lookup timed out; coordinates retained.')
        output, error = process.communicate()
        if lookup_signature(scene) != signature:
            scene.frelled_navigation.status = 'Lookup discarded because the coordinate inputs changed.'
        elif process.returncode:
            raise ValueError('Name lookup failed; coordinates retained.')
        else: apply_lookup(scene, json.loads(output))
    except Exception as exc:
        if scene.name in bpy.data.scenes: scene.frelled_navigation.status = str(exc)
    return None


def lookup(scene):
    global _lookup
    p = scene.frelled_navigation
    if _lookup is not None: raise ValueError('A source lookup is already running.')
    if p.source_name == PLACEHOLDER or not p.source_name.strip(): raise ValueError('Enter a source name first.')
    process = subprocess.Popen(runtime_locations.worker_command('resolve_source.py', p.source_name),
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    _lookup = (scene, process, lookup_signature(scene), time.monotonic())
    p.status = 'Looking up sky and spectral coordinates…'
    if not bpy.app.timers.is_registered(poll_lookup): bpy.app.timers.register(poll_lookup, first_interval=.1)


def clear():
    global _lookup
    if _lookup:
        process = _lookup[1]
        if process.poll() is None: process.kill()
        process.communicate(timeout=2)
        _lookup = None
    if bpy.app.timers.is_registered(poll_lookup): bpy.app.timers.unregister(poll_lookup)
    _sources.clear()
    _cursor_states.clear()


atexit.register(clear)


class FRELLED_NavigationSettings(bpy.types.PropertyGroup):
    auto: BoolProperty(name='Auto', default=False, update=auto_changed,
        description='Automatically update all coordinates when the 3D cursor moves, and move the cursor when coordinates are edited')
    source_name: StringProperty(name='', default=PLACEHOLDER, description='Name to look up in online astronomical catalogues')
    sky: EnumProperty(name='', default='ICRS', update=sky_changed,
        description='Navigation coordinate system to use', items=[
        ('ICRS','Equatorial','Equatorial ICRS coordinates, labelled J2000'),
        ('GALACTIC','Galactic','Galactic longitude and latitude')])
    longitude: FloatProperty(name='', precision=6, update=decimal_changed, description='Longitude in decimal degrees. Moves the cursor when "Auto" is enabled')
    latitude: FloatProperty(name='', min=-90, max=90, precision=6, update=decimal_changed, description='Latitude in decimal degrees. Moves the cursor when "Auto" is enabled')
    lon_major: IntProperty(name='', min=0, max=359, update=sex_changed, description='HH (Equatorial) / DD (Galactic)')
    lon_minute: IntProperty(name='', min=0, max=59, update=sex_changed, description='MM')
    lon_second: FloatProperty(name='', min=0, max=59.999999, precision=2, update=sex_changed, description='SS')
    lat_negative: BoolProperty(name='', update=sex_changed, description='Specify positive or negative declination')
    lat_major: IntProperty(name='', min=0, max=90, update=sex_changed, description='DD')
    lat_minute: IntProperty(name='', min=0, max=59, update=sex_changed, description='MM')
    lat_second: FloatProperty(name='', min=0, max=59.999999, precision=2, update=sex_changed, description='SS')
    spectral: FloatProperty(name='', precision=6, update=coordinate_changed,
        description='Spectral value in the Analysis coordinate scheme. Moves the cursor when "Auto" is enabled')
    spectral_title: StringProperty(default='Spectral coordinate')
    pixels: FloatVectorProperty(name='', size=3, precision=3, step=100, update=pixels_changed,
        description='FITS pixel X, Y, Z; edits move the cursor immediately')
    status: StringProperty(default='')


def frame_slice_timeline(scene):
    """Fit each visible Timeline to the active 2D slice playback range."""
    if bpy.app.background or modes.current(scene) != '2D' or not modes.ready(scene, '2D'):
        return
    from . import camera_animation
    count = (camera_animation.timeline_end(scene) or
             len(modes.manifest(scene)['projections'][projection(scene)]))
    frame_timeline(scene, count)


def frame_timeline(scene, count, start=1):
    """Show the available frame interval with ten percent padding at either end."""
    if bpy.app.background:
        return
    for window in bpy.context.window_manager.windows:
        if window.scene != scene:
            continue
        for area in window.screen.areas:
            if area.type != 'DOPESHEET_EDITOR' or area.ui_type != 'TIMELINE':
                continue
            region = next((r for r in area.regions if r.type == 'WINDOW'), None)
            if region:
                # Native scene-range framing adds only about 3% per side.
                # Border zoom accepts region pixels, including points outside
                # the current view, so request the padded slice interval itself.
                padding = max(1, count-start)*.1
                left = region.view2d.view_to_region(start-padding, 0, clip=False)[0]
                right = region.view2d.view_to_region(count+padding, 0, clip=False)[0]
                with bpy.context.temp_override(window=window, area=area, region=region):
                    bpy.ops.view2d.zoom_border(xmin=left, xmax=max(left+1, right),
                        ymin=0, ymax=region.height, wait_for_input=False)


class FRELLED_OT_navigate(bpy.types.Operator):
    bl_idname = 'frelled.navigate'
    bl_label = 'Navigate'
    action: EnumProperty(items=[(a,a,'') for a in ('WHERE','TAKE','CENTRE','PEAK','LOOKUP','ORTHO','XY','XZ','ZY')])

    @classmethod
    def description(cls, context, props):
        return {'WHERE':'Read the 3D cursor position into all coordinate fields',
            'TAKE':'Position the cursor at the entered sky and spectral coordinates',
            'CENTRE':'Position the cursor at the centre of the Analysis cube. Press ALT+Home to centre the 3D view on the cursor.',
            'PEAK':'Find the maximum finite value in the FITS file selected in "FITS Display" along the nearest major viewing axis',
            'LOOKUP':'Find the spatial/spectral coordinates of a named source, if available',
            'ORTHO':'Toggle orthographic and perspective viewing',
            'XY':'View the sky XY plane. In "2D" with one region selected, show the available slice nearest its centre',
            'XZ':'View the XZ plane. In "2D" with one region selected, show the available slice nearest its centre',
            'ZY':'View the ZY plane. In "2D" with one region selected, show the available slice nearest its centre'}[props.action]

    @classmethod
    def poll(cls, context):
        from . import jobs
        return bool(context.scene and context.scene.get('frelled_viewer') and not jobs.active
                    and not modes.active_build and not bpy.app.is_job_running('RENDER'))

    def execute(self, context):
        scene = context.scene
        try:
            if self.action in ('XY','XZ','ZY','ORTHO'):
                area = view_area(context)
                region = next(r for r in area.regions if r.type=='WINDOW')
                with bpy.context.temp_override(area=area, region=region):
                    if self.action == 'ORTHO': bpy.ops.view3d.view_persportho()
                    else: bpy.ops.view3d.view_axis(type={'XY':'FRONT','XZ':'TOP','ZY':'RIGHT'}[self.action])
                if self.action != 'ORTHO':
                    target_frame = region_frame(context, self.action)
                    if target_frame is not None: modes.remember(scene, self.action, target_frame)
                    direction = area.spaces.active.region_3d.view_rotation @ Vector((0,0,1))
                    modes.project(scene, self.action, direction[geometry.AXES[self.action]] < 0)
                    if target_frame is not None and projection(scene) == self.action:
                        scene.frame_set(target_frame)
                    frame_slice_timeline(scene)
            elif self.action == 'PEAK': peak(scene, context)
            else: {'WHERE':where,'TAKE':take,'CENTRE':centre,'LOOKUP':lookup}[self.action](scene)
        except Exception as exc:
            scene.frelled_navigation.status = str(exc)
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        return {'FINISHED'}


class FRELLED_PT_navigation(bpy.types.Panel):
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'TOOLS'
    bl_category = ''
    bl_label = 'Navigation'
    bl_order = 2

    @classmethod
    def poll(cls, context): return bool(context.scene and context.scene.get('frelled_viewer'))

    def draw(self, context):
        from .ui import wrapped_label
        p = context.scene.frelled_navigation; layout = self.layout
        from . import panel_help
        controls = layout.split(factor=.72, align=True)
        controls.label(text='Set and display cursor coordinates')
        row = controls.row(align=True)
        row.prop(p, 'auto')
        panel_help.button(row, 'navigation')
        row = layout.split(factor=.4,align=True); row.enabled = _lookup is None
        row.operator('frelled.navigate', text='Resolve source').action='LOOKUP'
        row.prop(p,'source_name',text='')
        row = layout.row(align=True)
        row.prop_enum(p,'sky','ICRS',text='Equatorial')
        row.prop_enum(p,'sky','GALACTIC',text='Galactic')
        lon, lat = ('RA', 'Dec') if p.sky=='ICRS' else ('Longitude', 'Latitude')
        def fields(label, fraction=.28):
            row = layout.split(factor=fraction); row.label(text=label)
            return row.row(align=True)
        row = fields(lon)
        for field in ('lon_major','lon_minute','lon_second'): row.prop(p,field,text='')
        row = fields(lat)
        sign=row.row(align=True);sign.scale_x=.4
        sign.prop(p,'lat_negative',text='−' if p.lat_negative else '+',toggle=True)
        for field in ('lat_major','lat_minute','lat_second'): row.prop(p,field,text='')
        row = fields(lon+' [deg]',.5); row.prop(p,'longitude',text='')
        row = fields(lat+' [deg]',.5); row.prop(p,'latitude',text='')
        row = fields(p.spectral_title,.5); row.prop(p,'spectral',text='')
        row = fields('Pixels',.22)
        for i in range(3): row.prop(p,'pixels',index=i,text='')
        for pair in ((('WHERE','Where Am I ?'),('TAKE','Take me there !')), (('CENTRE','Centre cursor'),('PEAK','Peak cursor'))):
            row=layout.row(align=True)
            for action, label in pair: row.operator('frelled.navigate',text=label).action=action
        row=layout.row(align=True); row.label(text='Views:')
        for action in ('ORTHO','XY','XZ','ZY'): row.operator('frelled.navigate',text='Ortho' if action=='ORTHO' else action).action=action
        if p.status and p.status not in {'Set and display cursor coordinates.', 'Cursor centred on the loaded cube.'}:
            wrapped_label(layout, context, p.status, margin=95)


CLASSES = (FRELLED_NavigationSettings, FRELLED_OT_navigate, FRELLED_PT_navigation)
