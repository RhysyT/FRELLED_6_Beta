from pathlib import Path
root=Path(r'C:\Users\rhysy\Documents\Codex\FRELLED 6\FRELLED 6\viewer')
p=root/'catalogue_queries.py';t=p.read_text()
t=t.replace('def specification(context):','def specification(context,allow_empty_expert=False):')
t=t.replace("if p.expert and not adql.strip():","if p.expert and not adql.strip() and not allow_empty_expert:")
t=t.replace("entries,_=fields(context); sql=services.builder(specification(context),entries[0][2])",
"""entries,_=fields(context)
                try: sql=services.builder(specification(context,allow_empty_expert=True),entries[0][2])
                except ValueError:
                    sql='SELECT *\\nFROM '+science.table_identifier(p.table_name)""")
t=t.replace("        if action in ('RULE','GROUP'): add_rule(p,action); return",
"""        if action in ('RULE','GROUP'):
            if p.expert: p.rule_stage='POST'
            add_rule(p,action); return""")
t=t.replace("        if action in ('BRIGHTER','FAINTER'):\n","        if action in ('BRIGHTER','FAINTER'):\n            if p.expert: p.rule_stage='POST'\n")
t=t.replace("        if action=='TYPE':\n","        if action=='TYPE':\n            if p.expert: p.rule_stage='POST'\n")
t=t.replace("            if p.expert:\n                layout.label(text='Edited ADQL",
"""            if p.expert:
                row=layout.row(); row.label(text='After-download conditions')
                button(row,'Add condition','RULE'); button(row,'Add group','GROUP')
                layout.label(text='Edited ADQL""")
t=t.replace("if p.provider in ('NED','SIMBAD'):\n                layout.label","if p.provider in ('NED','SIMBAD') and not p.expert:\n                layout.label")
# Native strings must not be truncated in the table cache.
t=t.replace("np.array([r[name] for r in rows],dtype=dtype)","np.array([r[name] for r in rows],dtype='U' if dtype.startswith('U') else dtype)")
p.write_text(t)

