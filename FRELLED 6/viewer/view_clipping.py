"""Native Alt+B planes applied to FRELLED's Eevee materials, for viewport use."""
from array import array
import uuid
import bpy

NODE = 'FRELLED view clipping'
_signatures = {}
_attached = {}
_keymaps = []


def resources(scene):
    token = scene.get('frelled_view_clip')
    group = next((g for g in bpy.data.node_groups if token and g.get('frelled_view_clip') == token), None)
    if group: return group, bpy.data.images[group['frelled_clip_image']]
    token = uuid.uuid4().hex; scene['frelled_view_clip'] = token
    image = bpy.data.images.new('FRELLED clipping planes', width=7, height=1, alpha=True, float_buffer=True)
    image['frelled_view_clip'] = token; image.colorspace_settings.name = 'Non-Color'
    image.alpha_mode = 'CHANNEL_PACKED'; image.use_half_precision = False
    image.file_format = 'OPEN_EXR'
    image.pixels.foreach_set(array('f', [0.]*28)); image.update()
    group = bpy.data.node_groups.new('FRELLED viewport clipping', 'ShaderNodeTree')
    group['frelled_view_clip'] = token; group['frelled_clip_image'] = image.name
    group.interface.new_socket(name='Surface', in_out='INPUT', socket_type='NodeSocketShader')
    group.interface.new_socket(name='Surface', in_out='OUTPUT', socket_type='NodeSocketShader')
    nodes, links = group.nodes, group.links
    incoming = nodes.new('NodeGroupInput'); outgoing = nodes.new('NodeGroupOutput')
    position = nodes.new('ShaderNodeNewGeometry').outputs['Position']
    textures = []
    for i in range(7):
        tex = nodes.new('ShaderNodeTexImage'); tex.image = image
        tex.interpolation = 'Closest'; tex.extension = 'EXTEND'
        uv = nodes.new('ShaderNodeCombineXYZ')
        uv.inputs['X'].default_value = (i+.5)/7; uv.inputs['Y'].default_value = .5
        links.new(uv.outputs[0], tex.inputs['Vector'])
        textures.append(tex)
    enabled = nodes.new('ShaderNodeSeparateXYZ')
    links.new(textures[0].outputs['Color'], enabled.inputs[0])
    outside = None
    for tex in textures[1:]:
        dot = nodes.new('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'
        links.new(position, dot.inputs[0]); links.new(tex.outputs['Color'], dot.inputs[1])
        signed = nodes.new('ShaderNodeMath'); signed.operation = 'ADD'
        links.new(dot.outputs['Value'], signed.inputs[0]); links.new(tex.outputs['Alpha'], signed.inputs[1])
        test = nodes.new('ShaderNodeMath'); test.operation = 'LESS_THAN'; test.inputs[1].default_value = -1e-5
        links.new(signed.outputs[0], test.inputs[0])
        if outside is None: outside = test.outputs[0]
        else:
            union = nodes.new('ShaderNodeMath'); union.operation = 'MAXIMUM'
            links.new(outside, union.inputs[0]); links.new(test.outputs[0], union.inputs[1])
            outside = union.outputs[0]
    active = nodes.new('ShaderNodeMath'); active.operation = 'MULTIPLY'
    links.new(outside, active.inputs[0]); links.new(enabled.outputs['X'], active.inputs[1])
    transparent = nodes.new('ShaderNodeBsdfTransparent')
    mix = nodes.new('ShaderNodeMixShader')
    links.new(active.outputs[0], mix.inputs[0]); links.new(incoming.outputs['Surface'], mix.inputs[1])
    links.new(transparent.outputs[0], mix.inputs[2]); links.new(mix.outputs[0], outgoing.inputs['Surface'])
    return group, image


def materials(scene):
    return {mat for ob in scene.objects if hasattr(ob.data, 'materials') for mat in ob.data.materials
            if mat and mat.use_nodes and any(str(k).startswith('frelled_') for k in mat.keys())}


def attach(mat, group):
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    for output in [n for n in nodes if n.type == 'OUTPUT_MATERIAL']:
        socket = output.inputs['Surface']
        if not socket.is_linked: continue
        previous = socket.links[0].from_socket
        if previous.node.name.startswith(NODE):
            previous.node.node_tree = group
            continue
        clip = nodes.new('ShaderNodeGroup'); clip.name = NODE; clip.node_tree = group
        links.new(previous, clip.inputs['Surface']); links.new(clip.outputs['Surface'], socket)


def sync(scene, space, force=False):
    view = space.region_3d
    enabled = bool(view.use_clip_planes and space.shading.type in {'MATERIAL','RENDERED'})
    planes = tuple(float(v) for plane in view.clip_planes for v in plane) if enabled else (0.,)*24
    signature = (enabled, planes)
    token = scene.get('frelled_view_clip')
    if not enabled and not token: return
    group, image = resources(scene)
    if enabled:
        known = _attached.setdefault(scene.as_pointer(), set())
        current = materials(scene)
        known.intersection_update(mat.as_pointer() for mat in current)
        for mat in current:
            if mat.as_pointer() not in known or mat.node_tree.nodes.get(NODE) is None:
                attach(mat, group); known.add(mat.as_pointer())
    if force or _signatures.get(scene.as_pointer()) != signature:
        image.pixels.foreach_set(array('f', [float(enabled),0.,0.,1.,*planes])); image.update()
        _signatures[scene.as_pointer()] = signature
        from . import progress
        progress.redraw(scene)


def suspend(scene):
    token = scene.get('frelled_view_clip')
    for image in bpy.data.images:
        if token and image.get('frelled_view_clip') == token:
            image.pixels[0] = 0.; image.update()
    _signatures.pop(scene.as_pointer(), None)


def resume(scene):
    for window in bpy.context.window_manager.windows:
        if window.scene == scene:
            areas = [a for a in window.screen.areas if a.type == 'VIEW_3D']
            if areas: sync(scene, max(areas,key=lambda a:a.width*a.height).spaces.active, force=True)


class FRELLED_OT_clip_border(bpy.types.Operator):
    bl_idname = 'frelled.clip_border'
    bl_label = 'Clipping region'
    bl_description = 'Draw a region to limit the visible cube. Use "Alt+B" again to restore the full view'
    xmin: bpy.props.IntProperty(options={'HIDDEN'})
    xmax: bpy.props.IntProperty(options={'HIDDEN'})
    ymin: bpy.props.IntProperty(options={'HIDDEN'})
    ymax: bpy.props.IntProperty(options={'HIDDEN'})

    @classmethod
    def poll(cls, context):
        return bool(context.scene and context.scene.get('frelled_viewer') and context.space_data
                    and context.space_data.type == 'VIEW_3D' and context.region and context.region.type == 'WINDOW')

    def run(self, context, mode):
        space = context.space_data; shading = space.shading.type
        try:
            space.shading.type = 'SOLID'  # Native poll restriction. Restore before its modal drawing.
            # Native Invoke clears an existing clip. Execute always makes a new
            # clip volume, even when it is already enabled.
            if space.region_3d.use_clip_planes:
                result = bpy.ops.view3d.clip_border('INVOKE_DEFAULT')
            else:
                result = bpy.ops.view3d.clip_border(mode, xmin=self.xmin,xmax=self.xmax,ymin=self.ymin,ymax=self.ymax)
        finally:
            space.shading.type = shading
        sync(context.scene, space, force=True)
        return {'FINISHED'} if result == {'RUNNING_MODAL'} else result

    def invoke(self, context, event): return self.run(context, 'INVOKE_DEFAULT')
    def execute(self, context): return self.run(context, 'EXEC_DEFAULT')


def register():
    bpy.utils.register_class(FRELLED_OT_clip_border)
    config = bpy.context.window_manager.keyconfigs.addon
    if config:
        km = config.keymaps.new(name='3D View',space_type='VIEW_3D')
        item = km.keymap_items.new('frelled.clip_border','B','PRESS',alt=True,head=True)
        _keymaps.append((km,item))


def clear():
    # Restore original surface links before removing private shader resources.
    for mat in bpy.data.materials:
        if not mat.use_nodes: continue
        for node in list(mat.node_tree.nodes):
            if node.type != 'GROUP' or not node.node_tree or not node.node_tree.get('frelled_view_clip'): continue
            incoming = list(node.inputs['Surface'].links); outgoing = list(node.outputs['Surface'].links)
            if incoming:
                for link in outgoing: mat.node_tree.links.new(incoming[0].from_socket,link.to_socket)
            mat.node_tree.nodes.remove(node)
    for group in list(bpy.data.node_groups):
        if group.get('frelled_view_clip') and not group.users: bpy.data.node_groups.remove(group)
    for image in list(bpy.data.images):
        if image.get('frelled_view_clip') and not image.users: bpy.data.images.remove(image)
    for scene in bpy.data.scenes:
        if 'frelled_view_clip' in scene: del scene['frelled_view_clip']
    _signatures.clear()
    _attached.clear()


def unregister():
    clear()
    for km,item in _keymaps: km.keymap_items.remove(item)
    _keymaps.clear()
    bpy.utils.unregister_class(FRELLED_OT_clip_border)
