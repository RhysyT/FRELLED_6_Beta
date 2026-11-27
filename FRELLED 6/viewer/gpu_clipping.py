"""Shared clipping coefficients for the cube and opaque GPU passes."""
import numpy as np
from mathutils import Vector


def viewport(space):
    if not space.region_3d.use_clip_planes:
        return []
    # Match view_clipping.py's world-space signed-distance threshold.
    return [(*p[:3], p[3]+1e-5) for p in space.region_3d.clip_planes]


def cube(context):
    from . import figure_preview, figure_capture
    planes = viewport(context.space_data)
    owner = figure_preview.target(context.scene, context.space_data, context.view_layer)
    if owner:
        for normal, low, high in figure_capture.box_parameters(owner, context.evaluated_depsgraph_get()):
            planes.extend([(*normal, -low), (*(-v for v in normal), high)])
    return planes


class Buffer:
    def __init__(self):
        self.gpu = None
        self.signature = None

    def set(self, planes, world):
        import gpu
        values = [tuple(world.transposed() @ Vector(p)) for p in planes]
        if len(values) > 12:
            raise ValueError('Too many GPU clipping planes')
        values += [(0, 0, 0, 1)]*(12-len(values))
        signature = tuple(values)
        if signature != self.signature:
            data = np.asarray(values, np.float32).ravel()
            if self.gpu is None:
                self.gpu = gpu.types.GPUUniformBuf(data)
            else:
                self.gpu.update(data)
            self.signature = signature
        return self.gpu


def shader(info, interface):
    interface.smooth('VEC3', 'clipPosition')
    info.typedef_source('struct FrelledClip { vec4 planes[12]; };')
    info.uniform_buf(0, 'FrelledClip', 'clip')
    info.push_constant('INT', 'clipCount')


FRAGMENT = '''
  for(int i=0;i<clipCount;i++) {
    if(dot(clip.planes[i],vec4(clipPosition,1))<0) discard;
  }
'''
