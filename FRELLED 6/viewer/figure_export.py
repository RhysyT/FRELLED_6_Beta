"""Region cameras and images captured through Blender's viewport renderer."""
import math
from pathlib import Path
import tempfile
from contextlib import contextmanager, nullcontext

from . import component_visibility
import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty, IntProperty, StringProperty
from bpy_extras.io_utils import ExportHelper
from mathutils import Euler, Vector

from . import regions
from . import figure_blackground

FORMATS = [('PNG', 'PNG', 'Lossless image'), ('JPEG', 'JPEG', 'Compressed image'),
           ('EPS', 'EPS / PostScript', 'PostScript containing a raster image')]
EXTENSIONS = {'PNG': '.png', 'JPEG': '.jpg', 'EPS': '.eps'}
_camera_colour = None
_extras = {}


def cameras(scene):
    return [ob for ob in scene.objects if ob.type == 'CAMERA' and ob.get('frelled_figure_camera')]


def owner(context):
    selected = regions.selected(context)
    if not selected:
        cam = selected_camera(context)
        if cam:
            return cam.get('frelled_camera_region')
    if len(selected) != 1:
        raise ValueError('Select one region first.')
    return selected[0]


def camera_for(scene, target):
    return next((ob for ob in cameras(scene) if ob.get('frelled_camera_region') == target), None)


def selected_camera(context):
    selected = regions.selected(context)
    if len(selected) == 1:
        return camera_for(context.scene, selected[0])
    if selected:
        return None
    selected = [ob for ob in context.selected_objects if ob.get('frelled_figure_camera') and
                ob.get('frelled_camera_region') is not None]
    return selected[0] if len(selected) == 1 else None


def corners(ob):
    return [ob.matrix_world @ Vector(v) for v in ob.bound_box]


def frame_size(cam, scale=None):
    p = cam.data.frelled_image
    aspect = p.width / p.height
    scale = cam.data.ortho_scale if scale is None else scale
    # Blender's AUTO sensor fit assigns ortho_scale to the longer image side.
    return (scale, scale/aspect) if aspect >= 1 else (scale*aspect, scale)


def fit(cam, points, recenter=False):
    inverse = cam.matrix_world.normalized().inverted()
    local = [inverse @ v for v in points]
    low = Vector(tuple(min(v[i] for v in local) for i in range(3)))
    high = Vector(tuple(max(v[i] for v in local) for i in range(3)))
    width, height = frame_size(cam, 1.)
    if recenter:
        shift = Vector(((low.x+high.x)/2, (low.y+high.y)/2, 0))
        cam.location += cam.matrix_world.to_quaternion() @ shift
        x, y = high.x-low.x, high.y-low.y
    else:
        x, y = 2*max(abs(low.x), abs(high.x)), 2*max(abs(low.y), abs(high.y))
    return max(x/width, y/height, .001)


def clipping(cam):
    target = cam.get('frelled_camera_region')
    if target is None:
        return
    scene = next(iter(cam.users_scene), None)
    points = corners(target)
    if scene:
        if not cam.data.frelled_image.clip_fits:
            from . import modes, volumes
            manifests = [item['manifest'] for item in volumes.entries(scene)]
            if not manifests and scene.get('frelled_manifest'):
                manifests = [modes.manifest(scene)]
            for manifest in manifests:
                nz, ny, nx = manifest['shape']
                points.extend(Vector((x, y, z)) for x in (0, nx)
                              for y in (0, nz*scene.frelled.spectral_stretch) for z in (0, ny))
            # Include transformed stacks if an expert has moved/scaled them.
            points.extend(v for ob in scene.objects if ob.type == 'MESH' and
                          ob.get('frelled_owner') == scene.get('frelled_dataset') and
                          ob.get('frelled_mode') == '3D' for v in corners(ob))
        from . import axes, region_figures
        main_axes = axes.collection(scene)
        if main_axes:
            points.extend(v for ob in main_axes.all_objects if ob.visible_get() for v in corners(ob))
        points.extend(v for ob in scene.objects if region_figures.component_owner(ob) == target
                      and ob.visible_get() for v in corners(ob))
    local = [cam.matrix_world.normalized().inverted() @ v for v in points]
    depths = [-v.z for v in local]
    size = max(max(v[i] for v in points)-min(v[i] for v in points) for i in range(3))
    distance = (cam.matrix_world.translation-sum(corners(target), Vector())/8).length
    margin = max(size, distance*.1, 1.)
    # Keep depth precision useful, including while the camera is inside a cube.
    # Blender clamps zero to 1e-6. An unbounded far plane wastes depth precision.
    near = max(.0001, min(.01, (min(depths)-margin)*.1))
    far = max(max(depths)+4*margin, distance+4*margin, near*100)
    if not math.isclose(cam.data.clip_start, near, rel_tol=1e-6):
        cam.data.clip_start = near
    if not math.isclose(cam.data.clip_end, far, rel_tol=1e-6):
        cam.data.clip_end = far


def update_camera(self, context):
    if not isinstance(self.id_data, bpy.types.Camera):
        return
    cam = next((ob for ob in context.scene.objects if ob.data == self.id_data), None)
    if cam is None:
        return
    target = cam.get('frelled_camera_region')
    if target is not None:
        context.view_layer.update()
        if cam.data.type == 'PERSP':
            cam.data.angle = math.radians(self.perspective_fov)
        else:
            cam.data.ortho_scale = self.fov if self.fov > 0 else fit(cam, corners(target))
        clipping(cam)
    if context.scene.camera == cam:
        dimensions(context.scene, cam)


def dimensions(scene, cam):
    p, render = cam.data.frelled_image, scene.render
    render.resolution_x, render.resolution_y = p.width, p.height
    render.resolution_percentage = 100
    render.pixel_aspect_x = render.pixel_aspect_y = 1


def frame_preview(context, cam):
    """Fit the camera border in the visible space beside the FRELLED sidebar."""
    region = next(r for r in context.area.regions if r.type == 'WINDOW')
    left, right = 0, region.width
    for panel in context.area.regions:
        if panel.type not in {'UI', 'TOOLS'} or panel.width <= 1:
            continue
        if ((panel.type == 'UI' and not context.space_data.show_region_ui) or
                (panel.type == 'TOOLS' and not context.space_data.show_region_toolbar)):
            continue
        if panel.alignment == 'LEFT':
            left = max(left, panel.x+panel.width-region.x)
        elif panel.alignment == 'RIGHT':
            right = min(right, panel.x-region.x)
    width, height = frame_size(cam, 1.)
    factor = max(.01, .92*min(max(right-left, 1)/width, region.height/height)/max(region.width,region.height))
    view = context.space_data.region_3d
    # Blender's camera-view zoom factor is (sqrt(2) + zoom/50)^2 / 4.
    view.view_camera_zoom = 50*(math.sqrt(4*factor)-math.sqrt(2))
    view.view_camera_offset = (-((left+right-region.width)/2)/(region.width*factor*2), 0)


def update_dimensions(self, context):
    update_camera(self, context)
    if (context.area and context.area.type == 'VIEW_3D' and context.scene.camera and
            context.scene.camera.data == self.id_data and
            context.space_data.region_3d.view_perspective == 'CAMERA'):
        frame_preview(context, context.scene.camera)


def update_axes(self, context):
    from . import region_axes, legend_typography
    region_axes.update(context.scene)
    legend_typography.update(context.scene)


class FRELLED_ImageSettings(bpy.types.PropertyGroup):
    enable_blackground: BoolProperty(name='Enable blackground', default=True,
        update=figure_blackground.changed,
        description='Place a black background behind the region in camera view and saved Print images')
    fov: FloatProperty(name='FOV', default=0, min=0, soft_max=1000, precision=3,
        update=update_camera, description='Field of view along the longer image side, in Blender units. Zero fits the region. Use "Auto" to include visible region axes and colour bars')
    perspective_fov: FloatProperty(name='FOV (degrees)', default=50, min=1, max=175, precision=2,
        update=update_camera, description='Angular field of view along the longer image side, in degrees. Use "Auto" to include visible region axes and colour bars')
    width: IntProperty(name='X/px', default=1000, min=4, max=32768, update=update_dimensions,
        description='Width of the saved image in pixels')
    height: IntProperty(name='Y/px', default=1000, min=4, max=32768, update=update_dimensions,
        description='Height of the saved image in pixels')
    format: EnumProperty(name='Format', items=FORMATS, default='PNG',
        description='Choose the image file format. "EPS / PostScript" stores a raster image')
    title_size: FloatProperty(name='Axes label size', default=1, min=.01, soft_max=5,
        update=update_axes, description='Size of region axes and colour-bar titles, relative to their default size')
    title_gap: FloatProperty(name='Axes label gap', default=1, min=0, soft_max=10,
        update=update_axes, description='Gap between titles and numerical tick labels on region axes and colour bars, relative to the default gap')
    bottom_left: BoolProperty(name='Numbers at bottom and left only', default=False,
        update=update_axes, description='Show numerical region axes labels only at the bottom and left. Tick marks remain on all sides')
    clip_fits: BoolProperty(name='Clip FITS', default=True,
        description='In camera view and saved images, show the displayed FITS data only within the region’s full 3D bounding box')
    hide_others: BoolProperty(name='Hide others', default=True,
        description='When saving an image, hide other regions and their components. Restore their previous visibility afterwards')


def create(context, target):
    scene = context.scene
    cam = camera_for(scene, target)
    if cam is not None:
        return cam
    context.view_layer.update()
    points = corners(target)
    centre = sum(points, Vector())/len(points)
    longest = max(max(target.dimensions), 1.)
    data = bpy.data.cameras.new(target.name+' Figure camera')
    cam = bpy.data.objects.new(data.name, data)
    scene.collection.objects.link(cam)
    cam['frelled_figure_camera'] = True
    cam['frelled_camera_region'] = target
    cam['frelled_camera_visible'] = False
    cam.location = centre + Vector((0, -longest, 0))
    cam.rotation_euler = Euler((math.pi/2, 0, 0))
    cam.color = (1, 1, 0, 1)
    data.type = 'ORTHO'
    data.sensor_fit = 'AUTO'
    data.display_size = longest*.15
    data.passepartout_alpha = 1
    context.view_layer.update()
    source, dest = scene.frelled_image, data.frelled_image
    for key in ('width', 'height', 'format', 'fov', 'clip_fits', 'hide_others', 'enable_blackground'):
        setattr(dest, key, getattr(source, key))
    update_camera(dest, context)
    from . import camera_animation
    camera_animation.adopt(cam)
    sync(scene)
    return cam


def view(context, cam):
    if context.area is None or context.area.type != 'VIEW_3D':
        raise ValueError('Use "Image edit" from the 3D view.')
    space = context.space_data
    entering = context.scene.camera != cam or space.region_3d.view_perspective != 'CAMERA'
    context.scene.camera = cam
    context.scene['frelled_last_figure_camera'] = cam
    dimensions(context.scene, cam)
    space.camera = cam
    space.region_3d.view_perspective = 'CAMERA'
    if entering:
        frame_preview(context, cam)
    context.area.tag_redraw()


def auto(context, cam):
    from . import camera_animation
    if cam.data.frelled_animation.turn_frames:
        raise ValueError('Set "Frames per turn" to zero before repositioning the camera.')
    context.view_layer.update()
    target = cam.get('frelled_camera_region')
    points = corners(target)
    # Restrict the footprint to axes and all three colour-bar families. Ignore
    # annotations, maps, unrelated regions and suppressed legend labels.
    from . import axes, region_axes, map_legend, renzogram_legend, isosurface_legend
    main_axes = axes.collection(context.scene) if target.get('frelled_region') == 'WHOLE_CUBE' else None
    for coll in (*([main_axes] if main_axes else []), *region_axes.collections(context.scene), *map_legend.collections(context.scene),
                 *renzogram_legend.collections(context.scene), *isosurface_legend.collections(context.scene)):
        if coll != main_axes and coll.get('frelled_mapping_region') != target:
            continue
        for ob in coll.all_objects:
            if ob.visible_get(view_layer=context.view_layer):
                points.extend(corners(ob))
    context.view_layer.update()
    scale = fit(cam, points, recenter=True)*1.04
    context.view_layer.update()
    if cam.data.type == 'PERSP':
        local = [cam.matrix_world.normalized().inverted() @ v for v in points]
        # Auto can recover a camera inside/behind its subject by backing away.
        retreat = max(0., max(v.z for v in local)+max(scale*.05, .01))
        cam.location += cam.matrix_world.to_quaternion() @ Vector((0, 0, retreat))
        width, height = frame_size(cam, 1.)
        tangent = max(max(abs(v.x)/width, abs(v.y)/height)*1.04 /
                      max(-v.z+retreat, .0001) for v in local)
        scale = min(175., max(1., math.degrees(2*math.atan(tangent))))
        cam.data.frelled_image.perspective_fov = scale
    else:
        cam.data.frelled_image.fov = scale
    context.view_layer.update()
    camera_animation.adopt(cam)
    clipping(cam)
    return scale


def sync(scene):
    global _camera_colour
    from . import camera_animation
    camera_animation.sync(scene)
    for cam in cameras(scene):
        target = cam.get('frelled_camera_region')
        missing = target is None or target.name not in scene.objects
        hidden = missing or component_visibility.local_hidden(cam, not cam.get('frelled_camera_visible', False))
        if not hidden:
            # Camera wires use a theme colour in modern Blender, rather than
            # Object.color. Keep the change session-only and restore on unload.
            theme = bpy.context.preferences.themes[0].view_3d
            if _camera_colour is None:
                _camera_colour = tuple(theme.camera)
            if tuple(theme.camera) != (1, 1, 0):
                theme.camera = (1, 1, 0)
        for layer in scene.view_layers:
            if cam.name in layer.objects and cam.hide_get(view_layer=layer) != hidden:
                cam.hide_set(hidden, view_layer=layer)
        if not missing:
            clipping(cam)
    visible = any(not cam.hide_get() for cam in cameras(scene))
    for window in bpy.context.window_manager.windows:
        if window.scene != scene:
            continue
        for area in window.screen.areas:
            if area.type != 'VIEW_3D':
                continue
            overlay = area.spaces.active.overlay
            key = area.spaces.active.as_pointer()
            if visible:
                _extras.setdefault(key, overlay.show_extras)
                if not overlay.show_extras:
                    overlay.show_extras = True
            elif key in _extras:
                overlay.show_extras = _extras.pop(key)
    figure_blackground.sync(scene)


def clear():
    global _camera_colour
    if _camera_colour is not None:
        bpy.context.preferences.themes[0].view_3d.camera = _camera_colour
        _camera_colour = None
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            if area.type == 'VIEW_3D' and area.spaces.active.as_pointer() in _extras:
                area.spaces.active.overlay.show_extras = _extras[area.spaces.active.as_pointer()]
    _extras.clear()


def remove_owner(target):
    for cam in [ob for ob in bpy.data.objects if ob.get('frelled_figure_camera')]:
        if cam.get('frelled_figure_camera') and cam.get('frelled_camera_region') == target:
            for ob in list(bpy.data.objects):
                if ob.get(figure_blackground.TAG) and ob.get('frelled_blackground_camera') == cam:
                    figure_blackground.remove(ob)
            data = cam.data
            bpy.data.objects.remove(cam, do_unlink=True)
            if data.users == 0:
                bpy.data.cameras.remove(data)


def capture(context, cam, filepath, image_format):
    from . import figure_preview
    with figure_preview.suspended(context.scene):
        return _capture(context, cam, filepath, image_format)


@contextmanager
def capture_state(context, cam, animation=False, *, live_preview=False):
    from . import direct_gpu
    pause = nullcontext() if live_preview else direct_gpu.suspended(context.scene)
    with pause, _native_capture_state(context,cam,animation):
        yield


@contextmanager
def _native_capture_state(context, cam, animation=False):
    """Share clean viewport state between still images and native animations."""
    if bpy.app.background or context.area is None or context.area.type != 'VIEW_3D':
        raise ValueError('Saving a viewport image requires an open 3D view.')
    from . import axes, view_clipping, figure_capture
    scene, space = context.scene, context.space_data
    p, render = cam.data.frelled_image, context.scene.render
    render_keys = ('resolution_x', 'resolution_y', 'resolution_percentage', 'pixel_aspect_x',
                   'pixel_aspect_y', 'use_border', 'use_crop_to_border', 'film_transparent', 'filepath')
    saved = {key: getattr(render, key) for key in render_keys}
    image_saved = {key: getattr(render.image_settings, key) for key in ('media_type', 'file_format', 'color_mode', 'color_depth')}
    old_camera, local_camera = scene.camera, space.camera
    old_view = space.region_3d.view_perspective
    old_overlay, old_gizmos = space.overlay.show_overlays, space.show_gizmo
    old_shading = space.shading.type
    old_samples = scene.eevee.taa_samples, scene.eevee.taa_render_samples
    old_projection = scene.get('frelled_projection')
    old_negative = scene.get('frelled_negative', False)
    try:
        scene.camera = space.camera = cam
        space.region_3d.view_perspective = 'CAMERA'
        # Material Preview uses the same Eevee viewport path as the viewer.
        space.shading.type = 'MATERIAL'
        space.overlay.show_overlays = False
        space.show_gizmo = False
        render.resolution_x, render.resolution_y = p.width, p.height
        render.resolution_percentage = 100
        render.pixel_aspect_x = render.pixel_aspect_y = 1
        render.use_border = render.use_crop_to_border = False
        render.film_transparent = False
        render.image_settings.media_type = 'IMAGE'
        # Use finite viewport sampling for movies (0 means unlimited interactively).
        # Still figures retain their stronger antialiasing.
        scene.eevee.taa_samples = (old_samples[0] or 16) if animation else max(64, old_samples[0])
        scene.eevee.taa_render_samples = scene.eevee.taa_samples if animation else max(64, old_samples[1])
        clipping(cam)
        context.view_layer.update()
        from . import camera_animation
        camera_animation.prepare_view(scene, cam)
        view_clipping.sync(scene, space, force=True)
        with axes.capture_visibility(scene), figure_capture.effects(context, cam, all_projections=animation), figure_blackground.capture(scene, cam):
            yield
    finally:
        for key, value in saved.items():
            setattr(render, key, value)
        for key, value in image_saved.items():
            setattr(render.image_settings, key, value)
        scene.camera, space.camera = old_camera, local_camera
        space.region_3d.view_perspective = old_view
        space.overlay.show_overlays, space.show_gizmo = old_overlay, old_gizmos
        space.shading.type = old_shading
        scene.eevee.taa_samples, scene.eevee.taa_render_samples = old_samples
        if old_projection:
            from . import geometry
            geometry.apply_projection(scene, old_projection, old_negative)
        figure_blackground.sync(scene)
        axes.capture_view(scene)
        context.area.tag_redraw()


def _capture(context, cam, filepath, image_format):
    path = Path(bpy.path.abspath(filepath)).with_suffix(EXTENSIONS[image_format])
    with capture_state(context, cam):
        from . import particle_animation
        region = next(r for r in context.area.regions if r.type == 'WINDOW')
        with context.temp_override(region=region):
            image = particle_animation.capture(context, cam)
            owned_image = image is not None
            if image is None:
                result = bpy.ops.render.opengl(write_still=False, view_context=True)
                if result != {'FINISHED'}:
                    raise RuntimeError('Blender could not capture the viewport image.')
                image = bpy.data.images.get('Render Result')
                if image is None:
                    raise RuntimeError('Blender did not return a viewport image.')
        scene = context.scene
        scene.render.image_settings.file_format = 'PNG' if image_format == 'EPS' else image_format
        scene.render.image_settings.color_mode = 'RGB'
        scene.render.image_settings.color_depth = '8'
        try:
            if image_format == 'EPS':
                from PIL import Image
                with tempfile.TemporaryDirectory(prefix='frelled-figure-') as folder:
                    raster = str(Path(folder)/'figure.png')
                    image.save_render(raster, scene=scene)
                    with Image.open(raster) as source:
                        source.convert('RGB').save(str(path), format='EPS')
            else:
                image.save_render(str(path), scene=scene)
        finally:
            if owned_image:
                bpy.data.images.remove(image)
    return path


class FRELLED_OT_figure_camera(regions.RegionOperator, bpy.types.Operator):
    bl_idname = 'frelled.figure_camera'
    bl_label = 'Figure camera'
    bl_options = {'REGISTER', 'UNDO'}
    action: EnumProperty(items=[(v, v, '') for v in ('EDIT', 'CLEAR', 'AUTO', 'VISIBILITY')])

    @classmethod
    def description(cls, context, properties):
        return {'EDIT': 'Create an orthographic camera for the selected region and show its view, or use the view from an existing camera if it exists.',
                'CLEAR': 'Delete the camera associated with the selected region',
                'AUTO': 'Fit the region, its visible axes and colour bars inside the image. Annotations are ignored',
                'VISIBILITY': 'Hide or reveal the selected region\'s camera object for manual editing'}[properties.action]

    def execute(self, context):
        try:
            target = owner(context)
            cam = camera_for(context.scene, target)
            if self.action == 'EDIT':
                view(context, create(context, target))
            elif self.action == 'CLEAR':
                remove_owner(target)
            elif cam is None:
                raise ValueError('Use "Image edit" to create a camera first.')
            elif self.action == 'AUTO':
                auto(context, cam)
            else:
                cam['frelled_camera_visible'] = not cam.get('frelled_camera_visible', False)
                sync(context.scene)
        except (ValueError, RuntimeError) as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        return {'FINISHED'}


def format_changed(self, context):
    if self.filepath:
        self.filepath = str(Path(self.filepath).with_suffix(EXTENSIONS[self.image_format]))


class FRELLED_OT_figure_image(regions.RegionOperator, bpy.types.Operator, ExportHelper):
    bl_idname = 'frelled.figure_image'
    bl_label = 'Save image'
    bl_description = 'Save the camera view at the specified pixel dimensions. Choose PNG, JPEG or rasterised EPS / PostScript in the file browser'
    filename_ext = '.png'
    check_extension = False
    filter_glob: StringProperty(default='*.png;*.jpg;*.jpeg;*.eps;*.ps', options={'HIDDEN'})
    image_format: EnumProperty(name='Format', items=FORMATS, update=format_changed)
    camera_name: StringProperty(options={'HIDDEN', 'SKIP_SAVE'})

    def invoke(self, context, event):
        cam = selected_camera(context)
        if cam is None:
            self.report({'ERROR'}, 'Select one region and use "Image edit" first.')
            return {'CANCELLED'}
        self.camera_name = cam.name
        self.image_format = cam.data.frelled_image.format
        from . import project_folder
        try:
            folder = project_folder.directory(context.scene)/'Figures'
            folder.mkdir(parents=True, exist_ok=True)
        except ValueError:
            folder = Path(bpy.data.filepath).parent if bpy.data.filepath else Path.home()
        # The native browser lets the user choose/create the destination folder.
        self.filepath = str(folder/(bpy.path.clean_name(cam.get('frelled_camera_region').name)+EXTENSIONS[self.image_format]))
        return ExportHelper.invoke(self, context, event)

    def draw(self, context):
        self.layout.prop(self, 'image_format')

    def check(self, context):
        previous = self.filepath
        format_changed(self, context)
        return previous != self.filepath

    def execute(self, context):
        try:
            cam = bpy.data.objects.get(self.camera_name) if self.camera_name else selected_camera(context)
            if cam is None or cam.name not in context.scene.objects:
                raise ValueError('Select one region and use "Image edit" first.')
            path = capture(context, cam, self.filepath, self.image_format)
            cam.data.frelled_image.format = self.image_format
        except (OSError, ValueError, RuntimeError, ImportError) as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        self.report({'INFO'}, 'Image saved: '+str(path))
        return {'FINISHED'}


class FRELLED_PT_figure_image(bpy.types.Panel):
    bl_label = 'Figure setup'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'FITS Figures'
    bl_order = 3

    @classmethod
    def poll(cls, context):
        return bool(context.scene and context.scene.get('frelled_viewer'))

    def draw(self, context):
        from . import panel_help
        from .mapping import fixed_cells
        layout = self.layout
        from . import camera_animation
        layout.enabled = camera_animation._recording is None
        panel_help.heading(layout, 'Set up and save a figure', 'figures_image')
        cam = selected_camera(context)
        p = cam.data.frelled_image if cam else context.scene.frelled_image
        left, right = fixed_cells(layout, 2)
        edit, clear = fixed_cells(left, 2)
        framing = right.split(factor=.65, align=True)
        field, button = framing.column(align=True), framing.column(align=True)
        edit.operator('frelled.figure_camera', text='Image edit').action = 'EDIT'
        clear.operator('frelled.figure_camera', text='Clear camera').action = 'CLEAR'
        perspective = cam and cam.data.type == 'PERSP'
        field.prop(p, 'perspective_fov' if perspective else 'fov', text='FOV (°)' if perspective else 'FOV')
        button.enabled = cam is not None and not cam.data.frelled_animation.turn_frames
        button.operator('frelled.figure_camera', text='Auto').action = 'AUTO'
        dimensions = layout.split(factor=.6, align=True)
        pixels, format_field = dimensions.column(align=True), dimensions.column(align=True)
        x, y = fixed_cells(pixels, 2)
        x.prop(p, 'width')
        y.prop(p, 'height')
        row = format_field.row(align=True)
        row.label(text='Format:')
        row.prop(p, 'format', text='')
        camera, sides, size, gap = fixed_cells(layout, 4)
        camera.enabled = cam is not None
        camera.operator('frelled.figure_camera', text='Hide camera' if cam and cam.get('frelled_camera_visible') else 'Show camera').action = 'VISIBILITY'
        appearance = context.scene.frelled_image
        sides.prop(appearance, 'bottom_left', text='Side labels')
        size.label(text='Label size')
        size.prop(appearance, 'title_size', text='')
        gap.label(text='Label gap')
        gap.prop(appearance, 'title_gap', text='')
        if context.scene.frelled_figures.preset == 'PRINT':
            layout.prop(p, 'enable_blackground')
        options, save = fixed_cells(layout, 2)
        clip, hide = fixed_cells(options, 2)
        clip.prop(p, 'clip_fits')
        hide.prop(p, 'hide_others')
        save.enabled = cam is not None
        save.operator('frelled.figure_image', text='Save image')


CLASSES = (FRELLED_ImageSettings, FRELLED_OT_figure_camera, FRELLED_OT_figure_image, FRELLED_PT_figure_image)
