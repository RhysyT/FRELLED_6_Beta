"""Retain package identities and compare the native handoff with tested code."""
import json
from pathlib import Path
import shutil

REPO = Path(__file__).resolve().parents[1]
ROOT = REPO.parent/'Beta Release Testing/Stage3H'
OUT = REPO/'docs/phase6-installation/stage3h/evidence'
windows = json.loads((ROOT/'FRELLED_Windows_Stage3H_Harness_r3/manifest.json').read_text())
supplement = json.loads((ROOT/'FRELLED_Windows_Stage3H_Harness_r4/manifest.json').read_text())
linux = json.loads((ROOT/'FRELLED_Linux_Stage3H_Installed_r1/manifest.json').read_text())
code = lambda m: {p:r for p,r in m['files'].items() if p.startswith('extension_source/')}
assert code(windows) == code(supplement) == code(linux)
for name, receipt in [('lifecycle','windows-receipt.json'),('supplement','windows-ui-receipt.json')]:
    r = json.loads((OUT/receipt).read_text())
    assert r['passed'] and all(row['passed'] and all(row['checks'].values()) for row in r['phases'].values())
    assert all(r[k] for k in ('normal_preferences_unchanged','checked_metadata_unchanged','bundles_unchanged'))
shutil.copyfile(ROOT/'Results/linux-x64-r1.json', OUT/'linux-x64-bundle.json')
shutil.copyfile(ROOT/'FRELLED_Linux_Stage3H_Installed_r1/manifest.json', OUT/'linux-x64-manifest.json')
result = dict(passed=True, identical_extension_files=len(code(linux)),
    scope='Linux extension code matches both tested Windows snapshots. Native Linux execution pending.')
(OUT/'code-parity.json').write_text(json.dumps(result,indent=2)+'\n',encoding='ascii')
print(json.dumps(result))
