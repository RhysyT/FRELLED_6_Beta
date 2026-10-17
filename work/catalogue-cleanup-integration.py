from pathlib import Path
root=Path(r'C:\Users\rhysy\Documents\Codex\FRELLED 6')
path=root/'FRELLED 6/viewer/runtime.py';text=path.read_text()
old='    query_import.cancel()\n    modes.cancel()'
assert old in text
path.write_text(text.replace(old,'    query_import.cancel()\n    from . import catalogue_queries\n    catalogue_queries.cancel()\n    modes.cancel()'))
path=root/'FRELLED 6/viewer/catalogue_queries.py';text=path.read_text()
# Keep previews bounded regardless of the number of columns selected for the HTML output.
text=text.replace("preview['columns'][:6]","preview['columns'][:6]")
# Inspect detail fields in bounded pages rather than creating a huge popup for wide catalogues.
text=text.replace("    detail_index:IntProperty(default=-1)","    detail_index:IntProperty(default=-1)\n    detail_page:IntProperty(name='Detail page',min=0)")
text=text.replace("                            for name,value in preview['detail'].items(): details.label(text=name+': '+str(value)[:160])",
"                            items=list(preview['detail'].items())\n                            details.prop(p,'detail_page',text='Detail page (from 0)')\n                            for name,value in items[p.detail_page*8:(p.detail_page+1)*8]: details.label(text=name+': '+str(value)[:160])")
path.write_text(text)

