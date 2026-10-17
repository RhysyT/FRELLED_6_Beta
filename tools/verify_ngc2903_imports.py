"""Verify geometry/UV/material parity and packed assets across saved variants."""
import bpy
import hashlib
import json
import runpy
from pathlib import Path
from PIL import Image
import numpy as np

root = Path(__file__).resolve().parents[1]
out = root/'feasibility/ngc2903_imports'
baseline = None
results = []
switcher = (root/'tools/ngc2903_runtime.py').read_text()
runtime=runpy.run_path(str(root/'tools/ngc2903_runtime.py'))
for method in ('independent','joined','edit_mesh'):
    bpy.ops.wm.open_mainfile(filepath=str(out/method/'NGC2903.blend'),use_scripts=False)
    expected_count = 2139 if method=='independent' else 3
    assert len(bpy.data.objects)==len(bpy.data.meshes)==expected_count
    assert len(bpy.data.materials)==len(bpy.data.images)==2139
    assert all(i.packed_file and not i.use_half_precision for i in bpy.data.images)
    assert bpy.data.texts['ngc2903_runtime.py'].as_string()==switcher
    assert bpy.context.scene['slice_step']==1
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                assert area.spaces.active.overlay.show_overlays
                assert area.spaces.active.overlay.show_outline_selected
    fingerprints = []
    for ob in bpy.data.objects:
        mesh = ob.data
        for face in mesh.polygons:
            mat = mesh.materials[face.material_index]
            assert mat.surface_render_method=='BLENDED' and mat.use_transparency_overlap
            assert not mat.use_backface_culling and not mat.use_transparent_shadow
            tex = next(n for n in mat.node_tree.nodes if n.type=='TEX_IMAGE')
            assert tex.image.name==mat.name
            assert tex.interpolation=='Closest' and tex.image.colorspace_settings.name=='Non-Color'
            corners = []
            for loop_index in face.loop_indices:
                vertex = mesh.vertices[mesh.loops[loop_index].vertex_index]
                # All objects are unparented. Hidden objects may not have an
                # evaluated matrix_world yet immediately after opening a file.
                assert ob.parent is None
                coord = ob.matrix_basis @ vertex.co
                uv = mesh.uv_layers.active.data[loop_index].uv
                corners.append(tuple(round(v,5) for v in (*coord,*uv)))
            fingerprints.append((mat.name,tuple(sorted(corners))))
    fingerprints.sort()
    assert len(fingerprints)==2139
    if baseline is None:
        baseline = fingerprints
    assert fingerprints==baseline,(method,next(((a,b) for a,b in zip(fingerprints,baseline) if a!=b),None))
    for filename in (out/method/'textures16').glob('*.png'):
        assert hashlib.sha256(filename.read_bytes()).digest()==hashlib.sha256((out/'independent/textures16'/filename.name).read_bytes()).digest()
    assert [c.name for c in bpy.data.collections if not c.hide_viewport]==['NGC2903_XY']
    if method!='independent':
        for mesh in bpy.data.meshes:
            before=[mesh.materials[p.material_index].name for p in mesh.polygons]
            runtime['set_material_order'](mesh,True)
            assert before==[mesh.materials[p.material_index].name for p in mesh.polygons]
            runtime['set_material_order'](mesh,False)
            assert before==[mesh.materials[p.material_index].name for p in mesh.polygons]
    results.append(dict(method=method,geometry_uv_material_parity=True,packed_images=2139,texture_files_identical_across_methods=True,objects=expected_count,embedded_switcher_matches=True,selection_outlines=True,full_sampling=True,material_reversal_preserves_face_assignment=True))
comparisons = []
for image_path in (out/'joined/review').glob('*.png'):
    a = np.asarray(Image.open(image_path)).astype(float)
    b = np.asarray(Image.open(out/'edit_mesh/review'/image_path.name)).astype(float)
    error = np.abs(a-b)/255
    comparisons.append(dict(image=image_path.name,mean_difference=float(error.mean()),max_difference=float(error.max())))
report = dict(passed=True,checks=results,joined_vs_edit_mesh_review_differences=comparisons,
              limitation='Geometry/texture equality alone does not imply correct transparency order; see the separate directional render checks.')
(out/'verification.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report,indent=2))
