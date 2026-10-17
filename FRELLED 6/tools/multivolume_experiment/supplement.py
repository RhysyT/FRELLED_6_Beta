"""Small M33, opacity endpoints and two-source branch controls."""
from pathlib import Path
import sys,json,numpy as np
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent));import engine as e
rows=[]
def check(s,label,axis='XY',sign=1,paired=False):
    if paired:
        ca,aa=e.rgba(s['fixtures'][0],s['props'][0]);cb,ab=e.rgba(s['fixtures'][1],s['props'][1])
        s['reference_fields']=[(cb,aa)];s['reference_signature']=repr([vars(p) for p in s['props']])
    actual=e.render(s,label,axis,sign);expected=e.reference(s,axis,sign);delta=abs(actual-expected)
    np.savez_compressed(e.OUT/'accuracy'/f'{label}.npz',actual=actual,expected=expected)
    rows.append(dict(label=label,method=s['method'],mode=s['mode'],max_rgb=float(delta[:,:,:3].max()),mean_rgb=float(delta[:,:,:3].mean()),max_alpha=float(delta[:,:,3].max()),maximum_alpha=float(actual[:,:,3].max())))
    (e.OUT/'supplement.json').write_text(json.dumps(rows,indent=2));print('SUPPLEMENT',rows[-1],flush=True);return actual
for mode in ('3D','2D'):
    for method in e.METHODS:
        s=e.build(method,2,mode,fixtures=json.loads((e.OUT/'m33-fixtures.json').read_text(encoding='utf-8-sig')))
        for axis in ('XY','XZ','ZY'):check(s,f'm33-{method}-{mode}-{axis}',axis)
        if mode=='2D':
            for p,g,r in zip(s['props'],s['groups'],s['fixtures']):
                p.opacity=1;p.log_scale=False;p.low=0;p.high=.01;p.clip_alpha=.5;e.update(g,p,r['manifest']['settings'])
            check(s,f'opaque-endpoints-XZ-{method}',axis='XZ')
    s=e.build('shared',2,mode)
    for ob in s['objects']:
        for _,_,mat in s['records'][ob.name]:
            nodes,links=mat.node_tree.nodes,mat.node_tree.links
            ga=nodes['Source 0'].outputs['Color'].links[0].to_node;gb=nodes['Source 1'].outputs['Color'].links[0].to_node
            emission=next(n for n in nodes if n.type=='EMISSION');mix=next(n for n in nodes if n.type=='MIX_SHADER')
            links.new(gb.outputs['Colour'],emission.inputs[0]);links.new(ga.outputs['Alpha'],mix.inputs[0])
    base=check(s,f'paired-{mode}-base',paired=True)
    p=s['props'][1];p.opacity=0;p.clip_alpha=1;e.update(s['groups'][1],p,s['fixtures'][1]['manifest']['settings'])
    edited=check(s,f'paired-{mode}-irrelevant-B-opacity',paired=True);rows[-1]['max_difference_from_base']=float(abs(base-edited).max())
    p.independent_colours=True;p.clow=.01;p.chigh=.6;p.colour_log=True;p.scheme='viridis';e.update(s['groups'][1],p,s['fixtures'][1]['manifest']['settings'])
    edited=check(s,f'paired-{mode}-B-colour',paired=True);rows[-1]['max_alpha_difference_from_base']=float(abs(base[:,:,3]-edited[:,:,3]).max());rows[-1]['max_rgb_difference_from_base']=float(abs(base[:,:,:3]-edited[:,:,:3]).max())
    # Source A's colour controls have no route to the output.
    p=s['props'][0];p.independent_colours=True;p.clow=.4;p.chigh=.7;p.scheme='green';e.update(s['groups'][0],p,s['fixtures'][0]['manifest']['settings'])
    edited2=check(s,f'paired-{mode}-irrelevant-A-colour',paired=True);rows[-1]['max_difference_from_previous']=float(abs(edited-edited2).max())
(e.OUT/'supplement.json').write_text(json.dumps(rows,indent=2))
