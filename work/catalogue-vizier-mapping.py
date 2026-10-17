from pathlib import Path
p=Path(r'C:\Users\rhysy\Documents\Codex\FRELLED 6\FRELLED 6\viewer\catalogue_services.py')
t=p.read_text()
t=t.replace("ra='_RAJ2000',dec='_DEJ2000',name='Name',id='PGC',type='MType'","ra='RA2000',dec='DE2000',name='name',id='PGC',type='type',aliases='altname',ra_unit='hourangle',dec_unit='deg'")
t=t.replace("spectral='V50'","spectral='RV50max'")
t=t.replace("metadata.append(dict(name=str(get('column_name')),datatype=str(get('datatype')),","metadata.append(dict(name=str(get('column_name')).strip('\"') if provider=='VIZIER' else str(get('column_name')),datatype=str(get('datatype')),")
p.write_text(t)
print('VizieR native identifiers adapted.')

