"""Saved encoding preferences and scene-local FITS scalar texture precision."""
from pathlib import Path
import uuid
import bpy
from bpy.props import BoolProperty, EnumProperty, PointerProperty, StringProperty
from . import panel_help


def configure_image(scene, image):
    half = scene.frelled_encoding.half
    # Packed data may be shared by independently configured scenes.
    if image.use_half_precision != half:
        from . import shared_images
        key = str(Path(bpy.path.abspath(image.filepath)).resolve())
        others = [s for s in bpy.data.scenes if s != scene and hasattr(s, 'frelled_encoding')
                  and s.frelled_encoding.half != half]
        if any(any(key == str(Path(bpy.path.abspath(p)).resolve())
                   for m in shared_images.manifests(s) for paths in m['projections'].values() for p in paths)
               for s in others):
            matching = next((im for im in bpy.data.images if im.filepath
                             and im.use_half_precision == half
                             and str(Path(bpy.path.abspath(im.filepath)).resolve()) == key
                             and bool(im.packed_file) == bool(image.packed_file)), None)
            image = matching if matching is not None else image.copy()
        image.use_half_precision = half
    return image


def half_changed(props, context):
    scene = props.id_data
    from . import shared_images, geometry
    paths = {str(Path(bpy.path.abspath(p)).resolve()) for m in shared_images.manifests(scene)
             for files in m['projections'].values() for p in files}
    replacements = {}
    for image in list(bpy.data.images):
        if image.filepath and str(Path(bpy.path.abspath(image.filepath)).resolve()) in paths:
            replacements[image.as_pointer()] = configure_image(scene, image)
    # Isolate generated collection/object/mesh/material bindings when a copied
    # scene still shares them. Only FITS scalar materials are affected.
    other_objects = {o.as_pointer() for s in bpy.data.scenes if s != scene for o in s.objects}
    other_materials = {mat.as_pointer() for s in bpy.data.scenes if s != scene for ob in s.objects
                       if hasattr(ob.data, 'materials') for mat in ob.data.materials if mat}
    material_copies = {}
    def material(old):
        if not old or not old.node_tree:
            return old
        nodes = [n for n in old.node_tree.nodes if getattr(n, 'image', None)
                 and n.image.as_pointer() in replacements]
        if not nodes:
            return old
        if old.as_pointer() not in material_copies:
            new = old.copy() if old.as_pointer() in other_materials else old
            for node in new.node_tree.nodes:
                im = getattr(node, 'image', None)
                if im and im.as_pointer() in replacements:
                    node.image = replacements[im.as_pointer()]
            material_copies[old.as_pointer()] = new
        return material_copies[old.as_pointer()]
    token = scene.get('frelled_dataset')
    duplicated_token = token and any(s != scene and s.get('frelled_dataset') == token for s in bpy.data.scenes)
    shared_geometry = token and any(
        coll.get('frelled_owner') == token and any(o.as_pointer() in other_objects for o in coll.objects)
        for coll in scene.collection.children)
    local_token = uuid.uuid4().hex if duplicated_token or shared_geometry else token
    groups = {}
    def local_group(group):
        if not group or group.get('frelled_owner') != token or local_token == token:
            return group
        if group.as_pointer() not in groups:
            new = group.copy()
            new['frelled_owner'] = local_token
            groups[group.as_pointer()] = new
            for node in new.nodes:
                if node.type == 'GROUP':
                    node.node_tree = local_group(node.node_tree)
                im = getattr(node, 'image', None)
                if im and im.get('frelled_owner') == token:
                    node.image = im.copy()
                    node.image['frelled_owner'] = local_token
        return groups[group.as_pointer()]
    for coll in list(scene.collection.children):
        if coll.get('frelled_owner') != token or not token:
            continue
        shared = any(o.as_pointer() in other_objects for o in coll.objects)
        if shared:
            local = coll.copy()
            scene.collection.children.unlink(coll)
            scene.collection.children.link(local)
            for old in list(local.objects):
                new = old.copy()
                local.objects.unlink(old)
                local.objects.link(new)
                if old.data:
                    new.data = old.data.copy()
        else:
            local = coll
        for ob in local.objects:
            if local_token != token:
                for block in (local, ob, ob.data):
                    if block and block.get('frelled_owner') == token:
                        block['frelled_owner'] = local_token
            if hasattr(ob.data, 'materials'):
                if ob.data.users > 1:
                    ob.data = ob.data.copy()
                for index, old in enumerate(ob.data.materials):
                    new = material(old)
                    ob.data.materials[index] = new
                    if new and local_token != token:
                        new['frelled_owner'] = local_token
                        for node in new.node_tree.nodes:
                            if node.type == 'GROUP':
                                node.node_tree = local_group(node.node_tree)
    if local_token != token:
        scene['frelled_dataset'] = local_token
    geometry.clear_image_lookup()
    shared_images.invalidate()
    for screen in bpy.data.screens:
        for area in screen.areas:
            area.tag_redraw()


class FRELLED_EncodingSettings(bpy.types.PropertyGroup):
    storage: EnumProperty(name='Image format', default='PNG16', items=[
        ('PNG8', '8-bit PNG', 'Export scalar images with 256 levels'),
        ('PNG16', '16-bit PNG', 'Export scalar images with 65,536 levels'),
        ('TIFF32', '32-bit float TIFF', 'Export floating-point scalar TIFF images'),
        ('EXR32', '32-bit float EXR', 'Export floating-point scalar EXR images')],
        description='Format and precision used by the next load or export')
    half: BoolProperty(name='Half precision textures', default=False, update=half_changed,
        description='Use half precision for this scene’s FITS textures, including images loaded later')
    separate: BoolProperty(name='Separate 2D/3D images', default=False,
        description='When data is exported, make a different image set for 2D and 3D modes, allowing for different export ranges.')
    encoding: EnumProperty(name='Encoding', default='LOG', items=[
        ('LINEAR', 'Linear', 'Encode the next manual export linearly'),
        ('LOG', 'Logarithmic', 'Encode the next manual export logarithmically')])


class FRELLED_OT_precision_warning(bpy.types.Operator):
    bl_idname = 'frelled.precision_warning'
    bl_label = 'Image precision warning'
    token: StringProperty()

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self, width=520, confirm_text='Proceed')

    def draw(self, context):
        from . import jobs
        from .project_management import browser_lines
        browser_lines(self.layout, context, 'The proposed image encoding loses distinct values in these ranges:')
        if jobs.active and jobs.active['token'] == self.token:
            for message in jobs.active.get('precision_warnings', []):
                browser_lines(self.layout, context, message)
        browser_lines(self.layout, context, 'Proceed with these settings, or cancel to adjust the export range or precision.')

    def execute(self, context):
        from . import jobs
        try:
            jobs.confirm_precision(self.token)
        except Exception as exc:
            jobs.cancel_job()
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        return {'FINISHED'}

    def cancel(self, context):
        from . import jobs
        if jobs.active and jobs.active['token'] == self.token:
            jobs.cancel_job()


class FRELLED_PT_encoding(bpy.types.Panel):
    bl_label = 'Encoding controls'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'FITS Management'
    bl_order = 2

    @classmethod
    def poll(cls, context):
        return bool(context.scene and context.scene.get('frelled_viewer'))

    def draw_header_preset(self, context):
        panel_help.button(self.layout, 'encoding')

    def draw(self, context):
        from .catalogue_help import wrapped_label
        p = context.scene.frelled_encoding
        wrapped_label(self.layout, context, 'Set the encoding type and precision of the exported FITS image files.')
        narrow = context.region.width / max(context.preferences.system.ui_scale, .1) < 340
        if narrow:
            self.layout.label(text='Image format')
            self.layout.prop(p, 'storage', text='')
        else:
            self.layout.prop(p, 'storage')
        row = self.layout.row()
        if narrow:
            half = row.column(align=True)
            half.prop(p, 'half', text='Half')
            half.label(text='precision')
            half.label(text='textures')
            separate = row.column(align=True)
            separate.prop(p, 'separate', text='Separate')
            separate.label(text='2D/3D')
            separate.label(text='images')
        else:
            row.prop(p, 'half')
            row.prop(p, 'separate')
        self.layout.prop(p, 'encoding', expand=True)


CLASSES = (FRELLED_EncodingSettings, FRELLED_OT_precision_warning, FRELLED_PT_encoding)


def register():
    bpy.types.Scene.frelled_encoding = PointerProperty(type=FRELLED_EncodingSettings)


def unregister():
    del bpy.types.Scene.frelled_encoding
