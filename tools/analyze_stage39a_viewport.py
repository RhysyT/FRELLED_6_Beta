"""Display-space metrics from retained native captures, relative to their background."""
import argparse
import json
from pathlib import Path
import numpy as np
from PIL import Image

TOLERANCE=dict(whole=.002,signal=.006,faint=.004)


def measure(native, custom, background):
    if native.shape!=custom.shape:
        raise ValueError('Reference and custom captures must have matching dimensions')
    display_background=12.92*background if background<=.0031308 else 1.055*background**(1/2.4)-.055
    level=np.maximum(np.abs(native-display_background).max(2),
                     np.abs(custom-display_background).max(2))
    signal=level>.04
    faint=(level>.015)&(level<.3)
    delta=np.abs(native-custom)
    y,x,channel=np.unravel_index(np.argmax(delta),delta.shape)
    result=dict(whole=float(delta.mean()),maximum=float(delta.max()),
        signal=float(delta[signal].mean()) if signal.any() else 0,
        faint=float(delta[faint].mean()) if faint.any() else 0,
        signal_pixels=int(signal.sum()),faint_pixels=int(faint.sum()))
    result.update(maximum_at=[int(x),int(y),int(channel)],
        native_at_maximum=native[y,x].tolist(),custom_at_maximum=custom[y,x].tolist(),
        pixels_over_005=int((delta.max(2)>.05).sum()),p999=float(np.quantile(delta,.999)))
    result['within_tolerance']=(all(result[k]<=v for k,v in TOLERANCE.items())
                                and result['signal_pixels']>500 and result['faint_pixels']>100)
    return result


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('folder',type=Path)
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    original=json.loads((args.folder/'report.json').read_text())
    records=[]
    for case in original['comparisons']:
        label=case['label']
        with Image.open(args.folder/(label+'-0-eevee.png')) as image:
            native=np.asarray(image.convert('RGB'),np.float32)/255
        with Image.open(args.folder/(label+'-1-float.png')) as image:
            custom=np.asarray(image.convert('RGB'),np.float32)/255
        result=measure(native,custom,float(label.rsplit('-',1)[1]))
        records.append(dict(label=label,reference_repeat_maximum=case['reference_repeat_maximum'],**result))
    report=dict(passed=all(c['within_tolerance'] for c in records),comparisons=records,
        tolerance=TOLERANCE,mask='RGB contrast relative to the known world background')
    if args.output:
        args.output.parent.mkdir(parents=True,exist_ok=True)
        args.output.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(passed=report['passed'],cases=len(records),
        maxima={key:max(c[key] for c in records) for key in ('whole','signal','faint','maximum')},
        failures=[c for c in records if not c['within_tolerance']]),indent=2))
    if not report['passed']:
        raise SystemExit(1)


if __name__=='__main__':
    main()
