from pathlib import Path
root=Path(r'C:\Users\rhysy\Documents\Codex\FRELLED 6\FRELLED 6\viewer')
p=root/'catalogue_results.py';t=p.read_text(encoding='utf-8')
t=t.replace('def compile_condition(tree, metadata):','def compile_condition(tree, metadata, quote=identifier):')
t=t.replace('compile_condition(n,metadata) for n','compile_condition(n,metadata,quote) for n')
t=t.replace("field = identifier(name); op = tree['op']","field = quote(name); op = tree['op']")
p.write_text(t,encoding='utf-8')
p=root/'catalogue_services.py';t=p.read_text(encoding='utf-8')
t=t.replace('def builder(spec, field):','''def native_identifier(provider,name,table=False):
    if provider=='IRSA':
        if not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*(?:\\.[A-Za-z_][A-Za-z0-9_]*)*',name):
            raise ValueError('IRSA needs its native unquoted identifiers. Use expert ADQL for other expressions.')
        return name
    return results.table_identifier(name) if table else results.identifier(name)


def builder(spec, field):''')
t=t.replace("    clauses=[results.compile_condition(tree,metadata)]",
"""    quote=lambda name:native_identifier(spec['provider'],name)
    condition=results.compile_condition(tree,metadata,quote)
    clauses=[] if condition=='1=1' else [condition]""")
t=t.replace("ra,dec=results.identifier(mapping['ra']),results.identifier(mapping['dec'])","ra,dec=quote(mapping['ra']),quote(mapping['dec'])")
t=t.replace("clauses.append('CONTAINS('+point+','+shape+')=1')","clauses.insert(0,'CONTAINS('+point+','+shape+')=1')")
t=t.replace("results.identifier(type_col)","quote(type_col)").replace("results.identifier(z_col)","quote(z_col)").replace("results.identifier(name_col)","quote(name_col)")
t=t.replace("return 'SELECT '+','.join(results.identifier(n) for n in metadata if n in selected)+' FROM '+results.table_identifier(spec['table'])+' WHERE '+' AND '.join(clauses)",
"""return 'SELECT '+','.join(quote(n) for n in metadata if n in selected)+' FROM '+native_identifier(spec['provider'],spec['table'],table=True)+(' WHERE '+' AND '.join(clauses) if clauses else '')""")
p.write_text(t,encoding='utf-8')
print('IRSA unquoted identifier dialect applied.')

