"""Independent high-precision checks for the lookup's narrow-range boundaries."""
from decimal import Decimal, localcontext
import importlib.util
import json
from pathlib import Path
import sys

import numpy as np
import OpenImageIO as oiio

REPO=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REPO/'FRELLED 6/viewer'))
import work_paths


def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    result=importlib.util.module_from_spec(spec);spec.loader.exec_module(result)
    return result


transfer=module('narrow_transfer',REPO/'FRELLED 6/viewer/transfer.py')
lookup=module('narrow_lookup',REPO/'tools/probe_lookup_transfer.py')
OUT=work_paths.directory('narrow-check')
existing=REPO.parent/'Beta Release Testing/ML1/build4/domain/small_log_span.exr'
reader=oiio.ImageInput.open(str(existing))
if reader is None:raise FileNotFoundError(existing)
pixels=np.flipud(reader.read_image(format=oiio.FLOAT));reader.close()
f=pixels[:256,256:,0].ravel();l=pixels[256:,256:,0].ravel()
mismatches=np.flatnonzero((f>0)!=(l>0))
assert mismatches.tolist()==[43690]
assert l[43690]==0 and f[43690]>0


def decimal_alpha(index,config):
    with localcontext() as context:
        context.prec=80
        encoded=Decimal(index)/Decimal(65535)
        a=Decimal.from_float(config['encoding']['low'])
        b=Decimal.from_float(config['encoding']['high'])
        physical=a*((b/a).ln()*encoded).exp()
        low,high=map(Decimal.from_float,config['alpha_range'])
        if low==high:result=Decimal(0)
        elif config['alpha_log']:result=(physical/low).ln()/(high/low).ln()
        else:result=(physical-low)/(high-low)
        result=max(Decimal(0),min(Decimal(1),result))
        if index==0:result=Decimal(0)
        result*=Decimal.from_float(config['opacity'])
        if result<Decimal.from_float(config['clip']):result=Decimal(0)
        return float(result),str(physical)


config=lookup.configuration(alpha_range=(.1,.10001),colour_range=(.2,.20002))
expected,physical=decimal_alpha(43690,config)
assert expected==0
known=dict(index=43690,encoded_fraction='43690/65535 = 2/3',
           mathematical_decimal_range_value='0.001 * 1000**(2/3) = 0.1',
           physical_value_using_binary64_encoding_bounds=physical,
           expected_alpha=expected,rendered_F_alpha=float(f[43690]),rendered_L_alpha=float(l[43690]),
           conclusion='The lookup is correct at the flagged lower boundary. The existing graph has a small positive residual.')

rows=[]
for anchor,physical_anchor in ((21845,Decimal('.01')),(43690,Decimal('.1'))):
    indices=sorted(set([0,1,65534,65535,*range(anchor-4,anchor+5)]))
    for width in (Decimal('.001'),Decimal('.00001'),Decimal('.0000001'),Decimal('.000000001')):
        for fraction in (Decimal(0),Decimal('.25'),Decimal('.75'),Decimal(1)):
            low=float(physical_anchor-fraction*width);high=float(physical_anchor+(1-fraction)*width)
            for reverse in (False,True):
                bounds=(high,low) if reverse else (low,high)
                for logarithmic in (False,True):
                    config=lookup.configuration(alpha_range=bounds,colour_range=bounds,
                                                alpha_log=logarithmic,colour_log=logarithmic)
                    table=lookup.table(config,None,transfer.remap).reshape(65536,4)
                    expected=np.array([decimal_alpha(i,config)[0] for i in indices],dtype=np.float64)
                    error=np.abs(table[indices,3]-expected)
                    passed=bool(np.isfinite(table).all() and error.max()<=1e-7)
                    rows.append(dict(anchor_index=anchor,range=list(bounds),reverse=reverse,
                                     logarithmic=logarithmic,range_width=str(width),anchor_fraction=str(fraction),
                                     compared_indices=indices,maximum_absolute_alpha_error=float(error.max()),passed=passed))

passed=all(r['passed'] for r in rows)
report=dict(passed=passed,known_boundary=known,configuration_count=len(rows),
            independent_sample_count=sum(len(r['compared_indices']) for r in rows),
            maximum_absolute_alpha_error=max(r['maximum_absolute_alpha_error'] for r in rows),
            decimal_precision=80,tolerance=1e-7,cases=rows)
(OUT/'narrow.json').write_text(json.dumps(report,indent=2)+'\n')
print('LOOKUP_NARROW',passed,'configurations',len(rows),'max alpha error',report['maximum_absolute_alpha_error'],flush=True)
if not passed:
    print('FAILED_CASES',json.dumps([r for r in rows if not r['passed']],indent=2),flush=True)
assert passed,'Narrow-range independent reference comparison failed'
