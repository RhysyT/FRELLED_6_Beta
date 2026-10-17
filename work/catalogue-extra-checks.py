from pathlib import Path
p=Path(r'C:\Users\rhysy\Documents\Codex\FRELLED 6\FRELLED 6\tools\check_catalogue_core.py')
t=p.read_text(encoding='utf-8')
old="(OUT/'checks.json').write_text(json.dumps(checks,indent=2))"
new="""# Provider-style BINARY data must keep signed 64-bit nulls and identifiers exact.
from astropy.io.votable import from_table,writeto,converters
binary=Table()
binary['id']=MaskedColumn([9223372036854770001,-9223372036854775808],mask=[False,True],dtype='int64')
converter_before=converters.Long.binparse
writeto(from_table(binary),str(OUT/'binary-long.vot'),tabledata_format='binary')
binary_loaded=r.load_table(OUT/'binary-long.vot')
check('binary64_exact',int(binary_loaded['id'][0])==9223372036854770001)
check('binary64_null_mask',np.ma.is_masked(binary_loaded['id'][1]))
check('converter_restored',converters.Long.binparse is converter_before)
flags=Table(dict(flag=[True,False]))
check('boolean_local',r.evaluate(flags,rule('flag','EQ','true')).tolist()==[True,False])
check('boolean_remote',r.compile_condition(rule('flag','EQ','true'),{c['name']:c for c in r.columns(flags)})=='"flag"=\\'true\\'')
velocity=Table(dict(ra=[0.],dec=[0.],name=['v'],speed=[1000000.]))
velocity['speed'].unit='m/s'
check('velocity_column_unit_used',np.isclose(r.mapped_rows(velocity,dict(ra='ra',dec='dec',name='name',spectral='speed',spectral_kind='OPTICAL'),'TEST','v')[0]['redshift'],1000/r.C_KMS))
array_table=Table(dict(vector=np.array([[1.,2.],[3.,4.]])))
raises('array_filter_rejected',lambda:r.evaluate(array_table,rule('vector','EQ','1')))
irsa_spec=dict(spec,provider='IRSA',table='fp_psc')
irsa_sql=s.builder(irsa_spec,field)
check('irsa_unquoted_identifiers','FROM fp_psc' in irsa_sql and '"ra"' not in irsa_sql)
check('irsa_geometry_first',irsa_sql.index('CONTAINS')<irsa_sql.index(' OR '))
check('html_object_links','Catalogue page' in text)
(OUT/'checks.json').write_text(json.dumps(checks,indent=2),encoding='utf-8')"""
assert old in t
p.write_text(t.replace(old,new),encoding='utf-8')

