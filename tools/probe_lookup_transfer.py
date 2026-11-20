"""Single-component PNG16 transfer-table experiment, independent of Blender."""
import numpy as np

ENCODING = dict(low=.001, high=1., log=True)
PRESETS = {
    'neutral': dict(label='Grey, full logarithmic range'),
    'linear': dict(label='Grey, linear display', alpha_log=False, colour_log=False),
    'inverted': dict(label='Grey, reversed ranges', alpha_range=(1.,.001), colour_range=(1.,.001)),
    'ranges': dict(label='Independent colour/opacity ranges', alpha_range=(.004,.6), colour_range=(.02,.3)),
    'contrast': dict(label='Brightness and contrast', brightness=.12, contrast=1.7, affect=True),
    'clip': dict(label='Opacity cutoff', clip=.0237),
    'viridis': dict(label='Viridis colour scheme', scheme='viridis'),
    'hot': dict(label='Hot with tint', scheme='hot', tint=(.8,1.,.7)),
}


def configuration(preset='neutral', opacity=.1, **overrides):
    if preset not in PRESETS:
        raise ValueError('Unknown display preset: '+preset)
    result=dict(encoding=dict(ENCODING),alpha_range=(.001,1.),colour_range=(.001,1.),
                alpha_log=True,colour_log=True,opacity=float(opacity),clip=0.,
                brightness=0.,contrast=1.,affect=True,scheme='GREY',tint=(1.,1.,1.))
    result.update({k:v for k,v in PRESETS[preset].items() if k!='label'})
    result.update(overrides)
    return result


def table(config, palette, remap, bits=16):
    """Enumerate every encoded scalar. remap is the authoritative transfer.remap."""
    if bits not in (8,16):
        raise ValueError('Only finite unsigned PNG8/PNG16 scalar grids are covered')
    scalar=np.arange(2**bits,dtype=np.float64)/(2**bits-1)
    alpha=remap(scalar,config['encoding'],*config['alpha_range'],config['alpha_log'])
    colour=remap(scalar,config['encoding'],*config['colour_range'],config['colour_log'])
    colour=np.clip((colour-.5)*config['contrast']+.5+config['brightness'],0,1)
    if config['affect']:
        alpha=np.clip((alpha-.5)*config['contrast']+.5+config['brightness'],0,1)
    alpha=alpha*config['opacity']*(scalar>0)
    alpha=np.where(alpha<config['clip'],0.,alpha)
    if config['scheme']=='GREY':
        rgb=np.repeat(colour[:,None],3,axis=1)
    else:
        indices=np.minimum(np.floor(colour*256).astype(np.int32),255)
        rgb=np.asarray(palette,dtype=np.float64)[indices,:3]
    result=np.empty((len(scalar),4),dtype=np.float32)
    result[:,:3]=rgb*np.asarray(config['tint'],dtype=np.float64)
    result[:,3]=alpha
    if not np.isfinite(result).all():
        raise ValueError('Transfer table contains nonfinite values')
    return result.reshape((256,256,4) if bits==16 else (1,256,4))
