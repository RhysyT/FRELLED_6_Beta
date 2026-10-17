"""Normalized shader conversion graphs; unused transfer paths stay disconnected."""
import math
import struct
from .transfer import log_span


def set_value(socket, value):
    """Compare in Blender's float32 precision; equal writes still dirty shaders."""
    def f32(number):
        return struct.unpack('f', struct.pack('f', number))[0]
    if isinstance(value, (tuple, list)):
        value = tuple(f32(v) for v in value)
        same = tuple(socket.default_value) == value
    else:
        value = f32(value)
        same = socket.default_value == value
    if not same:
        socket.default_value = value
    return not same


def build(nodes, links, scalar):
    def op(operation, *inputs, name=None):
        node = nodes.new('ShaderNodeMath')
        node.operation = operation
        if name:
            node.name = name
        for i, value in enumerate(inputs):
            if isinstance(value, (float, int)):
                node.inputs[i].default_value = value
            else:
                links.new(value, node.inputs[i])
        return node.outputs[0]

    def value(name):
        node = nodes.new('ShaderNodeValue'); node.name = name
        return node.outputs[0]

    def select(condition, no, yes):
        return op('ADD', op('MULTIPLY', op('SUBTRACT', 1, condition), no), op('MULTIPLY', condition, yes))

    def expm1(x):
        # Cubic near zero avoids float32 cancellation in exp(x)-1.
        small = op('LESS_THAN', op('ABSOLUTE', x), .01)
        series = op('MULTIPLY', x, op('ADD', 1, op('MULTIPLY', x, op('ADD', .5, op('MULTIPLY', x, 1/6)))))
        return select(small, op('SUBTRACT', op('EXPONENT', x), 1), series)

    def log1p(x):
        small = op('LESS_THAN', op('ABSOLUTE', x), .01)
        series = op('MULTIPLY', x, op('ADD', 1, op('MULTIPLY', x, op('ADD', -.5, op('MULTIPLY', x, 1/3)))))
        return select(small, op('LOGARITHM', op('ADD', 1, x), math.e), series)

    span = value('Transfer span')
    denominator = value('Transfer denominator')
    negative_exp = value('Transfer negative exp')
    coefficient = value('Transfer small coefficient')
    small_span = value('Transfer small span')
    exponent = op('EXPONENT', op('MULTIPLY', op('SUBTRACT', scalar, 1), span))
    numerator = op('MULTIPLY', exponent, op('MULTIPLY', -1, expm1(op('MULTIPLY', -1, op('MULTIPLY', scalar, span)))))
    op('DIVIDE', numerator, denominator, name='Decoded linear')
    small_log = op('DIVIDE', log1p(op('MULTIPLY', scalar, coefficient)), span)
    big_log = op('DIVIDE', op('ADD', span, op('LOGARITHM',
        op('ADD', negative_exp, op('MULTIPLY', scalar, denominator)), math.e)), span)
    converted = select(small_span, big_log, small_log)
    # Blender's log(0) fallback must never turn an encoded zero into a maximum.
    op('MULTIPLY', converted, op('GREATER_THAN', scalar, 0), name='Encoded logarithmic')


def configure(group, settings, opacity_log, colour_log):
    if settings['log']:
        span = log_span(settings)
    else:
        span = 1.0  # Disconnected paths; linear displays need no valid log range.
    constants = {'Transfer span': span, 'Transfer denominator': -math.expm1(-span),
                 'Transfer negative exp': math.exp(-span),
                 'Transfer small coefficient': math.expm1(min(span, 1)),
                 'Transfer small span': float(span <= 1)}
    for name, value in constants.items():
        socket = group.nodes[name].outputs[0]
        set_value(socket, value)
    for name, logarithmic in (('Live range', opacity_log), ('Colour range', colour_log)):
        source = (group.nodes['Decoded linear'].outputs[0] if settings['log'] else
                  group.nodes['Scalar input'].outputs['Scalar'])
        destination = group.nodes[name].inputs['Value']
        if not destination.links or destination.links[0].from_socket != source:
            group.links.new(source, destination)


def display(group, channels):
    """Live range logs use texture uniforms, so sliders do not rewire shaders."""
    nodes, links = group.nodes, group.links
    def op(operation,*values):
        n=nodes.new('ShaderNodeMath');n.operation=operation
        for i,v in enumerate(values):
            if isinstance(v,(int,float)):n.inputs[i].default_value=v
            else:links.new(v,n.inputs[i])
        return n.outputs[0]
    def choose(t,a,b):
        return op('ADD',op('MULTIPLY',op('SUBTRACT',1,t),a),op('MULTIPLY',t,b))
    for name,first in (('Live range',16),('Colour range',20)):
        q=nodes[name].outputs[0]
        destinations=[link.to_socket for link in list(q.links)]
        span,denominator,coefficient,reverse=channels[first:first+4]
        u=choose(reverse,q,op('SUBTRACT',1,q))
        x=op('MULTIPLY',u,coefficient)
        series=op('MULTIPLY',x,op('ADD',1,op('MULTIPLY',x,op('ADD',-.5,op('MULTIPLY',x,1/3)))))
        small=op('DIVIDE',choose(op('LESS_THAN',x,.01),op('LOGARITHM',op('ADD',1,x),math.e),series),span)
        large=op('DIVIDE',op('ADD',span,op('LOGARITHM',op('ADD',op('EXPONENT',op('MULTIPLY',-1,span)),op('MULTIPLY',u,denominator)),math.e)),span)
        curve=choose(op('LESS_THAN',span,1),large,small)
        curve=op('MULTIPLY',curve,op('GREATER_THAN',u,0))
        curve=choose(reverse,curve,op('SUBTRACT',1,curve))
        result=choose(op('GREATER_THAN',span,0),q,curve)
        for socket in destinations:links.new(result,socket)
