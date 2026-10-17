from pathlib import Path
root=Path(r'C:\Users\rhysy\Documents\Codex\FRELLED 6\FRELLED 6\viewer')
p=root/'catalogue_services.py'; t=p.read_text()
t=t.replace("        sql='SELECT column_name,datatype,unit,ucd,description FROM TAP_SCHEMA.columns WHERE table_name='+results.literal(table_name)",
"""        names=[table_name]
        if provider=='VIZIER': names.append('"'+table_name+'"')
        if provider=='NED' and '.' not in table_name: names.append('NEDTAP.'+table_name)
        sql='SELECT * FROM TAP_SCHEMA.columns WHERE table_name IN ('+','.join(results.literal(n) for n in names)+')'""")
t=t.replace("return dict(tables=[dict(name=str(r['table_name']),description=str(r['description'] or '')) for r in table[:200]],",
"""return dict(tables=[dict(name=str(r['table_name']).strip('"') if provider=='VIZIER' else str(r['table_name']),
                                description=str(results.scalar(r['description']) or '')) for r in table[:200]],""")
t=t.replace("unit=str(get('unit')),ucd=str(get('ucd')),description=str(get('description')),array=False)",
"""unit=str(get('unit')),ucd=str(get('ucd')),description=str(get('description')),
            array=bool('arraysize' in table.colnames and str(get('arraysize')) not in ('','1') and
                       not any(k in str(get('datatype')).lower() for k in ('char','string'))))""")
t=t.replace("if (spec['provider'],spec['table']) in (('NED','objdir'),('SIMBAD','basic')):",
"if (spec['provider'],spec['table'].split('.')[-1]) in (('NED','objdir'),('SIMBAD','basic')):")
p.write_text(t)
# Boolean quality flags need identical local and remote values.
p=root/'catalogue_results.py';t=p.read_text()
t=t.replace("    return repr(value) if isinstance(value,(int,float)) else", "    if isinstance(value,bool): return \"'true'\" if value else \"'false'\"\n    return repr(value) if isinstance(value,(int,float)) else")
t=t.replace("def operand(value, meta, unit=''):\n    if is_numeric(meta):",
"""def operand(value, meta, unit=''):
    if 'bool' in str(meta.get('datatype','')).lower():
        if unit: raise ValueError('Boolean conditions cannot have units.')
        if str(value).lower() not in ('true','false','1','0'): raise ValueError('Enter true or false for a Boolean flag.')
        return str(value).lower() in ('true','1')
    if is_numeric(meta):""")
p.write_text(t)
print('Provider metadata naming and Boolean flags corrected.')

