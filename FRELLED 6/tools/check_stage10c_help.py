"""Bounded registration, templates, button types and query-help isolation checks."""
from pathlib import Path
from types import SimpleNamespace
import sys,json,hashlib
import bpy
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'work/stage10c/help-windows-2026-10-13'
sys.path.insert(0,str(ROOT))
from bl_ui import properties_scene
original=[(c,c.__dict__.get('poll')) for c in properties_scene.classes if issubclass(c,bpy.types.Panel)]
import viewer
from viewer import panel_help as h, catalogue_help as q
report={}
def check(name,value):
    assert value,name
    report[name]=True
def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()
query_hashes={name:digest(q.HELP_ROOT/name) for title,name in q.PAGES.values()}
viewer.register()
check('fifteen_pages',len(h.PAGES)==15)
check('help_is_properties_window',h.FRELLED_PT_panel_help.bl_space_type=='PROPERTIES' and h.FRELLED_PT_panel_help.bl_region_type=='WINDOW')
check('help_classes_registered',all(cls.is_registered for cls in h.CLASSES))
class Layout:
    def __init__(self): self.calls=[]
    def operator(self,*args,**kwargs):
        props=SimpleNamespace();self.calls.append((args,kwargs,props));return props
    def popover(self,*args,**kwargs): raise AssertionError('Help must not use a popover')
for key,(title,filename) in h.PAGES.items():
    layout=Layout();h.button(layout,key)
    args,kwargs,props=layout.calls[0]
    check('icon_operator_'+key,args==('frelled.panel_help_open',) and kwargs==dict(text='',icon='QUESTION') and props.page==key)
    check('editable_file_'+key,(q.HELP_ROOT/filename).exists())
    check('grouped_file_'+key,any(kind=='heading' for kind,text in q.read_section(filename)))
check('mapping_guidance_preserved',sum(kind=='paragraph' for kind,text in q.read_section('analysis-mapping.md'))==15)
for catalogue,panel in ((True,False),(False,True),(False,False)):
    screen={'frelled_catalogue_help':catalogue,'frelled_panel_help':panel}
    context=SimpleNamespace(window=SimpleNamespace(screen=screen),area=SimpleNamespace(type='PROPERTIES'))
    check('panel_poll_'+str(catalogue)+str(panel),h.FRELLED_PT_panel_help.poll(context)==panel)
    check('query_poll_'+str(catalogue)+str(panel),q.FRELLED_PT_catalogue_help.poll(context)==catalogue)
check('query_pages_unchanged',set(q.PAGES)=={'GLOBAL','CATALOGUE','CONDITIONS','RESULTS'})
viewer.unregister()
check('native_polls_restored',all(c.__dict__.get('poll') is poll for c,poll in original))
check('resources_cleaned',not h._keymaps and not h._native_handles and not h._panel_polls and not bpy.app.timers.is_registered(h.maintain_windows))
viewer.register();viewer.unregister()
check('registration_cycle',all(c.__dict__.get('poll') is poll for c,poll in original))
check('query_files_unchanged',all(digest(q.HELP_ROOT/name)==value for name,value in query_hashes.items()))
(OUT/'checks.json').write_text(json.dumps(report,indent=2))
print(f'Stage10c help: {len(report)} background assertions passed')
