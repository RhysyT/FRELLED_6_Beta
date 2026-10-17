"""Check saved evidence completeness and local report links; no Blender run."""
from pathlib import Path
import json,hashlib,re,ctypes,os
from urllib.parse import unquote
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'work/viewer-checks/multivolume-step1'
read=lambda name:json.loads((OUT/name).read_text(encoding='utf-8-sig'))
b=read('benchmark.json');m=read('m33-benchmark.json');a=read('accuracy.json');s=read('supplement.json');ep=read('endpoints.json');ops=read('operations.json')
assert b['complete'] and len(b['cases'])==48 and m['complete'] and len(m['cases'])==12
assert a['complete'] and len(a['cases'])==152 and len(s)==29 and len(ep)==3 and len(ops)==9
assert all('error' not in row for row in ops)
for case in b['cases']+m['cases']:
    r=case['resources'];n=case['count'];factor=100 if case['mode']=='3D' else 1
    assert r['scalar_images']==3*n*factor
    assert r['materials']==3*factor*(1 if case['method']=='shared' else n)
    assert r['objects']==(3*n if case['method']=='separate' else 3)
    assert case['orbit']['frames']==72 and case['power']['ac']==1
for row in a['controls']:
    if row['kind']=='colour-only':assert row['max_alpha_change']==0 and row['other_volume_parameters_unchanged'] and row['objects_unchanged'] and row['materials_unchanged'] and row['planes_unchanged']
assert all(row['opaque_pixels']>0 and row['zero_pixels']>0 for row in ep)
for row in s:
    for key in ('max_difference_from_base','max_alpha_difference_from_base','max_difference_from_previous'):
        if key in row:assert row[key]==0
missing=[]
documents=[ROOT/'docs/MULTI_VOLUME_EXPERIMENTS.md',ROOT/'docs/MULTI_VOLUME_PLAN.md',ROOT.parent/'Roadmap.md',ROOT.parent/'docs/CURRENT.md',ROOT.parent/'docs/EVIDENCE_INDEX.md']
for doc in documents:
    for link in re.findall(r'\]\(([^)]+)\)',doc.read_text(encoding='utf-8')):
        if '://' in link or link.startswith('#'):continue
        target=(doc.parent/unquote(link.split('#')[0])).resolve()
        if not target.exists():missing.append(dict(document=str(doc),link=link))
assert not missing,missing
master=ROOT/'FRELLED_v6.0.0_dev.blend';master_hash=hashlib.sha256(master.read_bytes()).hexdigest().upper()
assert master_hash=='B307D7F9CFA53906AAC24E635B2AF946670114AEEDC95560AA5EA7BDAF9529AA'
class MemoryStatus(ctypes.Structure):
    _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong)]+[(n,ctypes.c_ulonglong) for n in ('total_phys','available_phys','total_page','available_page','total_virtual','available_virtual','extended_virtual')]
memory=MemoryStatus();memory.length=ctypes.sizeof(memory);assert ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(memory))
report=dict(complete=True,benchmark_cases=60,render_count=18+150+29+3,assembly_cases=9,invalid_shared_eight_cases=4,checked_links=True,master_sha256=master_hash,total_physical_gib=memory.total_phys/2**30,processor=os.environ.get('PROCESSOR_IDENTIFIER'),logical_processors=os.cpu_count(),source_hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in Path(__file__).parent.glob('*.py')})
(OUT/'audit.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
