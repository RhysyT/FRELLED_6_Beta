from pathlib import Path
p=Path('FRELLED 6/viewer/catalogue_queries.py');s=p.read_text(encoding='utf-8')
a=s.index('class FRELLED_CatalogueSettings(')
s=s[:a]+'''def mapping_panel_changed(p,context):
    if p.show_mapping: p.show_result_columns=False


def display_panel_changed(p,context):
    if p.show_result_columns: p.show_mapping=False


'''+s[a:]
s=s.replace("show_mapping:BoolProperty(name='Column mappings',default=False)", "show_mapping:BoolProperty(name='Column mappings',default=False,update=mapping_panel_changed)")
s=s.replace("show_result_columns:BoolProperty(name='Choose display columns',default=False)", "show_result_columns:BoolProperty(name='Choose display columns',default=False,update=display_panel_changed)")
s=s.replace("    show_detail:BoolProperty(default=False)", "    show_tables:BoolProperty(name='Browse tables and favourites',default=False)\n    show_detail:BoolProperty(default=False)")
s=s.replace("            p.rules.clear(); p.columns.clear(); p.schema_key=''; set_mapping(p,preset['mapping'])", "            p.rules.clear(); p.columns.clear(); p.schema_key=''; p.show_tables=False; set_mapping(p,preset['mapping'])")
s=s.replace("            p.columns.clear(); p.rules.clear(); p.schema_key=''; set_mapping(p,{})", "            p.columns.clear(); p.rules.clear(); p.schema_key=''; p.show_tables=False; set_mapping(p,{})")
s=s.replace("            p.tables.clear()\n            for table in answer['tables']:", "            p.tables.clear(); p.show_tables=True\n            for table in answer['tables']:")
a=s.index('            if p.tables:',s.index("if p.tab=='CATALOGUE':"));b=s.index("            row=layout.row(); row.prop(p,'row_limit')",a)
chunk=s[a:b];chunk=chunk.replace('            draw_columns(layout,p); draw_mapping(layout,p)\n','')
s=s[:a]+"            layout.prop(p,'show_tables')\n            if p.show_tables:\n"+''.join('    '+line+'\n' for line in chunk.splitlines())+"            else:\n                if not p.show_mapping: draw_columns(layout,p)\n                draw_mapping(layout,p)\n"+s[b:]
a=s.index('            pages=max(1,(len(p.rules)+4)//5)');b=s.index("            layout.label(text='After-download filters cannot recover",a)
chunk=s[a:b];s=s[:a]+"            if not p.show_mapping:\n"+''.join('    '+line+'\n' for line in chunk.splitlines())+s[b:]
p.write_text(s,encoding='utf-8')
p=Path('FRELLED 6/tools/check_catalogue_gui.py');s=p.read_text(encoding='utf-8')
s=s.replace("+['INFO','INFO']", "+['INFO','INFO','MAPPING_CATALOGUE','MAPPING_CONDITIONS','MAPPING_RESULTS','BROWSER']")
s=s.replace("            if tabs[cycle]!='INFO': p.tab=tabs[cycle]", "            target=tabs[cycle]\n            p.show_mapping=target.startswith('MAPPING_');p.show_tables=target=='BROWSER'\n            if target!='INFO': p.tab=target.replace('MAPPING_','') if target!='BROWSER' else 'CATALOGUE'")
s=s.replace("if cycle<3: bpy.ops.screen.screenshot", "if cycle<3 or cycle>=8: bpy.ops.screen.screenshot")
s=s.replace("        assert completed[-1]==tabs[cycle]", "        expected=tabs[cycle].replace('MAPPING_','') if tabs[cycle]!='BROWSER' else 'CATALOGUE'\n        assert completed[-1]==expected")
p.write_text(s,encoding='utf-8')
