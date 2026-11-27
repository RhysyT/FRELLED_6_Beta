"""Bounded occlusion feasibility experiment. Does not register the viewer.

Reuse the constant-layer fixture and isolated controller from 39A. Production
slice drawing is exercised unchanged, with an experimental opaque depth pass.
Readbacks below are diagnostic only, never a proposed interactive mechanism.
"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import probe_stage39a_composition as fixture
import bpy
import gpu
import numpy as np
from mathutils import Vector
from gpu_extras.batch import batch_for_shader
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'FRELLED 6'))
from viewer.slice_gpu import Renderer
import os
integrated = os.environ.get('FRELLED_STAGE39_OPAQUE') == '1'
if integrated:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'FRELLED 6'))
    from viewer import opaque_gpu, maps

fixture.Renderer = Renderer
original_steps = fixture.steps
target = None
depth_shader = None
batches = []
markers = []
positions = [(-.65, -.2), (0., .07), (.65, .3)]
request = False
sample = None
mode = 'eevee'
combined = None


def draw():
    global target, request, sample
    if bpy.context.area != fixture.area or not bpy.context.region_data:
        return
    try:
        width, height = bpy.context.region.width, bpy.context.region.height
        matrix = bpy.context.region_data.perspective_matrix
        active = gpu.state.active_framebuffer_get()
        native_depth = []
        if request:
            for x, y in positions:
                p = matrix @ Vector((x, y, 0, 1))
                px, py = int((p.x/p.w*.5+.5)*width), int((p.y/p.w*.5+.5)*height)
                native_depth.append(float(np.asarray(active.read_depth(px, py, 1, 1)).ravel()[0]))
        if mode != 'eevee':
            if target is None or target[0].width != width or target[0].height != height:
                colour = gpu.types.GPUTexture((width, height), format='RGBA16F')
                depth = gpu.types.GPUTexture((width, height), format='DEPTH_COMPONENT32F')
                target = colour, depth, gpu.types.GPUFrameBuffer(color_slots=(colour,), depth_slot=depth)
            viewport, scissor = gpu.state.viewport_get(), gpu.state.scissor_get()
            state = gpu.state.depth_test_get(), gpu.state.depth_mask_get(), gpu.state.blend_get()
            try:
                with target[2].bind():
                    gpu.state.viewport_set(0, 0, width, height)
                    gpu.state.scissor_set(0, 0, width, height)
                    gpu.state.depth_mask_set(True)
                    target[2].clear(color=(0, 0, 0, 0), depth=1)
                    if mode == 'depth':
                        if integrated:
                            callback = opaque_gpu.prepare(bpy.context)
                            if callback: callback()
                        else:
                            gpu.state.depth_test_set('LESS_EQUAL')
                            gpu.state.blend_set('NONE')
                            depth_shader.bind()
                            depth_shader.uniform_float('matrix', matrix)
                            for batch in batches:
                                batch.draw(depth_shader)
                    (combined if mode == 'ordered' else fixture.renderer).draw(matrix, depth='LESS_EQUAL')
                    accumulated = []
                    if request:
                        for x, y in positions:
                            p = matrix @ Vector((x, y, 0, 1))
                            px, py = int((p.x/p.w*.5+.5)*width), int((p.y/p.w*.5+.5)*height)
                            accumulated.append(np.asarray(target[2].read_color(px, py, 1, 1, 4, 0, 'FLOAT')).ravel().tolist())
            finally:
                gpu.state.viewport_set(*viewport)
                gpu.state.scissor_set(*scissor)
                gpu.state.depth_test_set(state[0])
                gpu.state.depth_mask_set(state[1])
                gpu.state.blend_set(state[2])
            fixture.mode = 'float-ui'
            fixture.composite(target[0])
        else:
            accumulated = None
        if request:
            sample = dict(native_depth=native_depth, accumulated=accumulated)
            request = False
    except BaseException:
        fixture.error = fixture.traceback.format_exc()


def steps():
    global depth_shader, mode, request, combined
    setup = original_steps()
    yield next(setup)
    for handle in fixture.handles:
        bpy.types.SpaceView3D.draw_handler_remove(handle, 'WINDOW')
    fixture.handles.clear()
    fixture.handles.append(bpy.types.SpaceView3D.draw_handler_add(draw, (), 'WINDOW', 'POST_VIEW'))
    scene = bpy.context.scene
    cube = scene.objects.get('Constant layers')
    info = gpu.types.GPUShaderCreateInfo()
    info.vertex_in(0, 'VEC3', 'position')
    info.push_constant('MAT4', 'matrix')
    info.fragment_out(0, 'VEC4', 'fragColor')
    info.vertex_source('void main(){gl_Position=matrix*vec4(position,1);}')
    info.fragment_source('void main(){fragColor=vec4(0);}')
    depth_shader = gpu.shader.create_from_info(info)
    for i, (x, y) in enumerate(positions):
        verts = [(x-.23, y, -.45), (x+.23, y, -.45), (x+.23, y, .45), (x-.23, y, .45)]
        mesh = bpy.data.meshes.new('Marker')
        mesh.from_pydata(verts, [], [(0, 1, 2, 3)])
        ob = bpy.data.objects.new(('Front', 'Inside', 'Behind')[i], mesh)
        scene.collection.objects.link(ob)
        mat = bpy.data.materials.new(ob.name)
        mat.use_nodes = True
        nodes = mat.node_tree.nodes
        nodes.clear()
        emission = nodes.new('ShaderNodeEmission')
        emission.inputs[0].default_value = (.5, .01, .01, 1)
        output = nodes.new('ShaderNodeOutputMaterial')
        mat.node_tree.links.new(emission.outputs[0], output.inputs[0])
        mesh.materials.append(mat)
        markers.append(ob)
        batches.append(batch_for_shader(depth_shader, 'TRIS', {'position': verts}, indices=((0, 1, 2), (0, 2, 3))))
    for perspective in ('ORTHO', 'PERSP'):
        fixture.area.spaces.active.region_3d.view_perspective = perspective
        for mode in ('eevee', 'baseline', 'depth'):
            cube.display_type = 'TEXTURED' if mode == 'eevee' else 'BOUNDS'
            bpy.context.view_layer.update()
            yield .5
            request = True
            fixture.area.tag_redraw()
            yield .5
            if fixture.error:
                raise RuntimeError(fixture.error)
            assert not request, 'No draw callback'
            label = perspective + '-' + mode
            path = fixture.OUT / (label+'.png')
            bpy.ops.screen.screenshot(filepath=str(path))
            region = next(r for r in fixture.area.regions if r.type == 'WINDOW')
            matrix = fixture.area.spaces.active.region_3d.perspective_matrix
            displayed = []
            with Image.open(path) as im:
                pixels = np.asarray(im, dtype=np.float32)/255
                for x, y in positions:
                    p = matrix @ Vector((x, y, 0, 1))
                    px = region.x + int((p.x/p.w*.5+.5)*region.width)
                    py = im.height-region.y-int((p.y/p.w*.5+.5)*region.height)
                    displayed.append(pixels[py-2:py+3, px-2:px+3, :3].mean(axis=(0, 1)).tolist())
            fixture.records.append(dict(label=label, display=displayed, **sample))
            if mode == 'depth':
                expected_alpha = [1-(1-fixture.ALPHA)**n for n in (0, 4, 8)]
                actual = np.array(sample['accumulated'])
                assert np.max(np.abs(actual[:, 3]-expected_alpha)) < .002, (actual, expected_alpha)
                fixture.checks.append(perspective+': opaque depth retains exactly 0/4/8 contributing layers')
                expected_rgb = np.asarray(expected_alpha)[:, None]*fixture.COLOUR
                assert np.max(np.abs(actual[:, :3]-expected_rgb)) < .002
                fixture.checks.append(perspective+': floating-point accumulated colour matches analytic result')
                reference = next(r for r in fixture.records if r['label'] == perspective+'-eevee')
                # This gate establishes unobscured foreground recovery, not mixed-colour parity.
                assert np.max(np.abs(np.array(displayed[0])-reference['display'][0])) < .01
                fixture.checks.append(perspective+': foreground marker matches Eevee within .01 displayed RGB')
    fixture.records.append(dict(framebuffer_api=[x for x in dir(gpu.types.GPUFrameBuffer) if not x.startswith('_')],
        backend=gpu.platform.backend_type_get(), device=gpu.platform.renderer_get()))
    if integrated:
        state = opaque_gpu.context(bpy.context.window.as_pointer())
        builds = state['builds']
        for ob in markers: ob.hide_set(True)
        mode = 'depth'
        request = True; fixture.area.tag_redraw(); yield .5
        assert np.allclose(np.array(sample['accumulated'])[:, 3], 1-(1-fixture.ALPHA)**8, atol=.002)
        fixture.checks.append('Hidden objects do not block slices')
        for ob in markers: ob.hide_set(False); ob.display_type = 'WIRE'
        request = True; fixture.area.tag_redraw(); yield .5
        assert np.allclose(np.array(sample['accumulated'])[:, 3], 1-(1-fixture.ALPHA)**8, atol=.002)
        fixture.checks.append('Wire objects do not block slices')
        for ob in markers: ob.display_type = 'TEXTURED'
        # A real scientific-map material with invalid-pixel alpha holes.
        image = bpy.data.images.new('Opaque map mask', width=2, height=2, alpha=True)
        image.pixels = ([1,1,1,1]+[0,0,0,0])*2
        image.colorspace_settings.name = 'Non-Color'
        mat = maps.material(image, 'occlusion-test')
        nodes = mat.node_tree.nodes
        socket = nodes['Surface mix'].inputs[0]
        for link in list(socket.links): mat.node_tree.links.remove(link)
        socket.default_value = 1.
        ob = markers[0]; ob.data.materials.clear(); ob.data.materials.append(mat)
        ob['frelled_map_token'] = 'occlusion-test'
        ob['frelled_map_stats'] = fixture.json.dumps(dict(texture_origin=0,texture_scale=1,minimum=0,maximum=1))
        values = dict(scaling='NORMALISED',minimum=0,maximum=1,stretch='LINEAR',brightness=1,contrast=1,
                      opacity=.5,display='OPAQUE',palette='GREY')
        maps.apply_appearance(ob, values)
        assert not socket.is_linked and socket.default_value == 1
        fixture.checks.append('Opaque map appearance disconnects invalid-pixel alpha in the native material')
        uv = ob.data.uv_layers.new()
        for loop, coord in zip(uv.data, [(0,0),(1,0),(1,1),(0,1)]): loop.uv = coord
        # Rebuild after changing mesh UVs, then sample below/above the hole edge.
        opaque_gpu.reset()
        positions[0] = (-.8, -.2)
        positions[1] = (-.5, -.2)
        request = True; fixture.area.tag_redraw(); yield .5
        assert not fixture.error, fixture.error
        assert abs(sample['accumulated'][0][3]) < .002
        assert abs(sample['accumulated'][1][3]) < .002
        fixture.checks.append('Opaque scientific map blocks both valid and invalid pixels')
        ob['frelled_scientific_map'] = True
        mat.node_tree.links.new(nodes['Map'].outputs['Alpha'], socket)
        from viewer import map_legend
        legend_update = map_legend.update
        try:
            # This small material fixture intentionally has no region/legend.
            map_legend.update = lambda scene: None
            maps.update(bpy.context.scene)
        finally:
            map_legend.update = legend_update
        assert not socket.is_linked and socket.default_value == 1
        fixture.checks.append('Saved opaque maps are upgraded from image alpha to fully opaque output')
        del ob['frelled_scientific_map']
        ob.hide_set(False)
        state = opaque_gpu.context(bpy.context.window.as_pointer())
        with bpy.context.temp_override(area=fixture.area, region=next(r for r in fixture.area.regions if r.type=='WINDOW')):
            for _ in range(3): opaque_gpu.prepare(bpy.context)
        assert state['builds'] == 3
        fixture.checks.append('Unchanged object geometry is reused across draws')
        values['display'] = 'TRANSPARENT'
        maps.apply_appearance(ob, values)
        assert socket.links[0].from_node == nodes['Valid opacity'] and opaque_gpu.opaque_source(mat) is None
        fixture.checks.append('Transparent map appearance retains valid-pixel alpha and is excluded from depth')
        nodes['Surface mix'].inputs[0].links and mat.node_tree.links.remove(nodes['Surface mix'].inputs[0].links[0])
        nodes['Surface mix'].inputs[0].default_value = .5
        assert opaque_gpu.opaque_source(mat) is None
        fixture.checks.append('Unsupported transparent map output is excluded')
        opaque_gpu.reset()
        return
    # Transparent surfaces require colour insertion between slices, not a depth mask.
    entries = [(i*.02, np.ones((2, 2), np.float32),
        [(-1, i*.02, -1), (1, i*.02, -1), (1, i*.02, 1), (-1, i*.02, 1)]) for i in range(8)]
    for ob, (_, y) in zip(markers, positions):
        entries.append((y, np.zeros((2, 2), np.float32), [tuple(v.co) for v in ob.data.vertices]))
        mat = ob.data.materials[0]
        mat.surface_render_method = 'BLENDED'
        nodes = mat.node_tree.nodes
        mix = nodes.new('ShaderNodeMixShader')
        mix.inputs[0].default_value = .5
        transparent = nodes.new('ShaderNodeBsdfTransparent')
        emission = next(n for n in nodes if n.type == 'EMISSION')
        output = next(n for n in nodes if n.type == 'OUTPUT_MATERIAL')
        mat.node_tree.links.new(transparent.outputs[0], mix.inputs[1])
        mat.node_tree.links.new(emission.outputs[0], mix.inputs[2])
        mat.node_tree.links.new(mix.outputs[0], output.inputs[0])
    entries.sort(key=lambda e: -e[0])
    combined = Renderer([e[1] for e in entries], [e[2] for e in entries],
                        [[(0, 0), (1, 0), (1, 1), (0, 1)]]*len(entries))
    table = np.empty((256, 256, 4), np.float32)
    table[:, :, :3] = fixture.COLOUR
    table[:, :, 3] = fixture.ALPHA
    table[0, 0] = (.5, .01, .01, .5)
    combined.transfer(table)
    fixture.area.spaces.active.region_3d.view_perspective = 'ORTHO'
    for mode in ('eevee', 'baseline', 'depth', 'ordered'):
        cube.display_type = 'TEXTURED' if mode == 'eevee' else 'BOUNDS'
        for ob in markers:
            ob.display_type = 'BOUNDS' if mode == 'ordered' else 'TEXTURED'
        bpy.context.view_layer.update()
        yield .5
        request = True
        fixture.area.tag_redraw()
        yield .5
        if fixture.error:
            raise RuntimeError(fixture.error)
        assert not request
        bpy.ops.screen.screenshot(filepath=str(fixture.OUT/('transparent-'+mode+'.png')))
        fixture.records.append(dict(label='transparent-'+mode, **sample))
        if mode == 'ordered':
            expected = []
            for n in (0, 4, 8):
                back_alpha = 1-(1-fixture.ALPHA)**(8-n)
                back = fixture.COLOUR*back_alpha
                middle = np.array((.5, .01, .01))*.5 + back*.5
                front_alpha = 1-(1-fixture.ALPHA)**n
                colour = fixture.COLOUR*front_alpha + middle*(1-front_alpha)
                expected.append([*colour, 1-.5*(1-fixture.ALPHA)**8])
            delta = float(np.max(np.abs(np.asarray(sample['accumulated'])-expected)))
            assert delta < .002, (sample, expected)
            fixture.checks.append('Transparent: shared ordered pass matches analytic front/inside/behind RGBA within .002')
            fixture.records[-1].update(expected=expected, maximum_error=delta)
    combined.close()


fixture.sequence = steps()
