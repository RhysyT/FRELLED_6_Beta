from pathlib import Path
root=Path(r'C:\Users\rhysy\Documents\Codex\FRELLED 6\FRELLED 6\viewer')
p=root/'catalogue_results.py';t=p.read_text()
t=t.replace("import re\n","import re\nimport threading\n")
t=t.replace("from astropy.io.votable import parse, from_table, writeto","from astropy.io.votable import parse, from_table, writeto\nfrom astropy.io.votable import converters")
t=t.replace("OPERATORS = ","_PARSER_LOCK = threading.RLock()\n\nOPERATORS = ")
t=t.replace("    if isinstance(value, float) and not math.isfinite(value): return None","    if isinstance(value, complex): return dict(real=scalar(value.real),imag=scalar(value.imag))\n    if isinstance(value, float) and not math.isfinite(value): return None")
t=t.replace("array=table[n].ndim != 1)","array=table[n].ndim != 1 or table[n].dtype.kind=='c' or (table[n].dtype.kind=='O' and any(isinstance(v,(np.ndarray,list,tuple)) for v in table[n][:8])))")
t=t.replace("    document = parse(path, verify='warn')",'''    # Astropy's fast signed-long binary converter accepts a C long null value.
    # Windows C long is 32-bit, while TAP commonly sends the signed 64-bit
    # minimum as a null sentinel. Keep the dependency untouched and replace
    # only this conversion for the duration of our own protected parse.
    with _PARSER_LOCK:
        original=converters.Long.binparse
        def exact_long(self,read):
            data=read(8)
            if len(data)!=8: raise EOFError('Incomplete 64-bit catalogue value.')
            value=int.from_bytes(data,byteorder='big',signed=True)
            return value,self.null is not None and value==self.null
        try:
            converters.Long.binparse=exact_long
            document=parse(path,verify='warn')
        finally: converters.Long.binparse=original''')
t=t.replace("def preview(table, indices, display, page=0, size=20, detail=None):","def preview(table, indices, display, page=0, size=8, detail=None):")
p.write_text(t)
p=root/'catalogue_queries.py';t=p.read_text()
t=t.replace("    show_mapping:BoolProperty(name='Column mappings',default=False)","    show_mapping:BoolProperty(name='Column mappings',default=False)\n    show_result_columns:BoolProperty(name='Choose display columns',default=False)\n    show_detail:BoolProperty(default=False)")
t=t.replace("            if action=='DETAIL': p.detail_index=self.index","            if action=='DETAIL': p.detail_index=self.index; p.show_detail=True")
t=t.replace("        if action=='LOAD':","        if action=='ROWS': p.show_detail=False; return\n        if action=='LOAD':")
t=t.replace("box.prop(rule,'logic',expand=True)","box.row().prop(rule,'logic',expand=True)")
t=t.replace("if col: box.label(text=","if col and (col.unit or col.description): box.label(text=")
start=t.index("                    preview=json.loads(session.preview_json)")
end=t.index("            layout.label(text='The cumulative allowance",start)
replacement='''                    preview=json.loads(session.preview_json)
                    if not p.show_mapping and not p.show_result_columns:
                        if p.show_detail and preview.get('detail'):
                            details=layout.box(); details.label(text='Selected row details')
                            decision=preview.get('detail_suppression')
                            if decision: details.label(text=decision['reason']+'. Representative: '+decision['name'])
                            items=list(preview['detail'].items())
                            details.prop(p,'detail_page',text='Detail page (from 0)')
                            for name,value in items[p.detail_page*8:(p.detail_page+1)*8]:
                                details.label(text=name+': '+str(value)[:160])
                            button(layout,'Back to result rows','ROWS')
                        elif preview.get('columns'):
                            shown=preview['columns'][:6]; header=layout.row()
                            header.label(text='Row')
                            for name in shown:
                                col=next((c for c in p.columns if c.name==name),None)
                                header.label(text=(name+(' ('+col.unit+')' if col and col.unit else ''))[:26])
                            for item in preview['rows']:
                                row=layout.row(align=True)
                                button(row,str(item['index']+1)+(' *' if item.get('suppression') else ''),'DETAIL',item['index'])
                                for value in item['values'][:6]:
                                    row.label(text=str(value if value is not None else '—')[:28])
                            row=layout.row(); button(row,'Previous','PREVIOUS')
                            row.label(text=f'Page {preview["page"]+1}/{preview["pages"]}'); button(row,'Next','NEXT')
                    row=layout.row(); button(row,'Apply to markers','APPLY'); button(row,'Open HTML results','HTML')
                    layout.prop(p,'show_result_columns')
                    if p.show_result_columns: draw_columns(layout,p)
                    draw_mapping(layout,p)
'''
t=t[:start]+replacement+t[end:]
p.write_text(t)
p=root/'catalogue_html.py';t=p.read_text().replace("Array.isArray(v)?JSON.stringify(v)","typeof v==='object'&&v!==null?JSON.stringify(v)")
p.write_text(t)
p=root.parent/'tools/check_catalogue_gui.py';t=p.read_text().replace('x=900,y=31','x=390,y=31')
p.write_text(t)
print('Contained integer parser and bounded result dialog applied.')

