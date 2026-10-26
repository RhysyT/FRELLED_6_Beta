"""A valid near-MAX_PATH product must not fail because of a longer staging name."""
import json
from pathlib import Path
import sys
import types

from regression_paths import work

REPO = Path(__file__).resolve().parents[1]
package = types.ModuleType('viewer')
package.__path__ = [str(REPO/'FRELLED 6/viewer')]
sys.modules['viewer'] = package
from viewer import spectrum_job as job

OUT = work('publication')
OUT.mkdir(parents=True, exist_ok=True)
stage = OUT
while len(str(stage)) < 231:
    gap = 231-len(str(stage))
    stage = stage.with_name(stage.name+'x') if gap == 1 else stage/('x'*min(40, gap-1))
stage.mkdir(parents=True)
results = OUT/'Results'
results.mkdir()
name = 'Project_001'
source = stage/(name+'_mbspect.txt')
source.write_bytes(b'first science product')
assert len(str(source)) == 255 and len(str(source)+'.publish') > 259
published = job.publish_science(stage, results, [source], name)
assert len(published) == 1 and (results/source.name).read_bytes() == source.read_bytes()
assert not list(stage.glob('.publish-*'))
source.write_bytes(b'replacement science product')
job.publish_science(stage, results, [source], name)
assert (results/source.name).read_bytes() == b'replacement science product'
(OUT/'checks.json').write_text(json.dumps({'success': True, 'checks': ['near-limit publication', 'replacement', 'temporary links consumed']}))
