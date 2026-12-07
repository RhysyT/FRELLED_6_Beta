"""Readable FITS mesh data while Blender owns an edit-mode BMesh."""
from contextlib import contextmanager
from types import SimpleNamespace
import bmesh


@contextmanager
def source(ob):
    if ob.mode != 'EDIT':
        yield ob.data
        return
    # Evaluated meshes expose UVs, but can retain stale edit coordinates. Copy
    # the live BMesh into plain Python records without allocating Blender IDs.
    bm = bmesh.from_edit_mesh(ob.data)
    indices = {vertex:index for index,vertex in enumerate(bm.verts)}
    vertices = [SimpleNamespace(co=vertex.co.copy()) for vertex in bm.verts]
    layers = {name:bm.loops.layers.uv[name] for name in bm.loops.layers.uv.keys()}
    uv = {name:[] for name in layers}
    faces = []
    offset = 0
    for face in bm.faces:
        loops = list(face.loops)
        faces.append(SimpleNamespace(vertices=tuple(indices[loop.vert] for loop in loops),
            material_index=face.material_index, loop_indices=range(offset,offset+len(loops))))
        for name,layer in layers.items():
            uv[name].extend(SimpleNamespace(uv=loop[layer].uv.copy()) for loop in loops)
        offset += len(loops)
    yield SimpleNamespace(vertices=vertices, polygons=faces, materials=ob.data.materials,
                          uv_layers={name:SimpleNamespace(data=data) for name,data in uv.items()})
