"""Offline HTML fixture and portable-download integrity checks."""
from regression_paths import work as check_work
from pathlib import Path
import base64, json, re, sys, types
from astropy.table import Table
ROOT=Path(__file__).resolve().parents[1]
package=types.ModuleType('viewer');package.__path__=[str(ROOT/'viewer')];sys.modules['viewer']=package
from viewer import catalogue_html as h, catalogue_results as r
OUT=check_work('viewer-checks/advanced-catalogues/html-polish');OUT.mkdir(parents=True,exist_ok=True)
t=Table({'name':['NGC '+str(i) for i in range(71)],'A deliberately long complete column heading':list(range(71)),'source_id':[9223372036854770001]*71,'type':['[?]']*71,'RA2000':[12.3]*71,'DE2000':[45.6]*71})
t['name'].description='?(n) Object <name> and & identity'
t['type'].description='[?] Genuine uncertainty'
t['RA2000'].unit='deg'
manifest=dict(provider='VIZIER',table='VII/155/rc3',mapping=dict(ra='RA2000',dec='DE2000',name='name'),adql='SELECT <script> __PAYLOAD__')
view=dict(matched=list(range(71)),table_visible=list(range(71)),hidden={'1':{'reason':'nearby'}},settings={})
path=Path(h.snapshot(OUT,t,manifest,view,t.colnames));s=path.read_text(encoding='utf-8')
files=json.loads(re.search(r'id="downloads">(.*?)</script>',s,re.S).group(1))
for name in files: assert base64.b64decode(files[name])==(OUT/name).read_bytes()
assert len(r.load_table(OUT/'filtered.vot'))==71
assert 'Object &lt;name&gt; and &amp; identity' in s and '[?] Genuine uncertainty' in s
assert '?(n) Object' not in s.split('id="data"')[0]
assert 'Marker hiding' not in s
assert 'Open original VizieR table' in s
assert 'SELECT &lt;script&gt; __PAYLOAD__' in s
assert '"9223372036854770001"' in s
print('HTML fixture and 10 export integrity checks passed:',path)
