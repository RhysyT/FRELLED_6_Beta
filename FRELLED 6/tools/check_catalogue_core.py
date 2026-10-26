"""Bounded numerical and provider-contract checks, without Blender or live queries."""
from regression_paths import work as check_work
from pathlib import Path
import json, sys, types
import numpy as np
from astropy.table import Table, MaskedColumn
from astropy import units as u
ROOT=Path(__file__).resolve().parents[1]
package=types.ModuleType('viewer'); package.__path__=[str(ROOT/'viewer')]; sys.modules['viewer']=package
from viewer import catalogue_results as r, catalogue_services as s, catalogue_html as h, catalogue_worker as worker
OUT=check_work('viewer-checks/advanced-catalogues/core'); OUT.mkdir(parents=True,exist_ok=True)
checks={}
def check(name,condition):
    assert condition,name
    checks[name]=True
def raises(name,call):
    try: call()
    except (ValueError,KeyError,TypeError): checks[name]=True
    else: raise AssertionError(name)
def rule(column,op,value='',**kwargs): return dict(column=column,op=op,value=value,**kwargs)
table=Table()
table['name']=['survey faint','NGC 1','survey bright','unknown']
table['ra']=[359.9999,0.,.0002,.005]; table['ra'].unit='deg'
table['dec']=[0.,0.,0.,0.]; table['dec'].unit='deg'
table['source_id']=np.array([9223372036854770000,9223372036854770001,9223372036854770002,9223372036854770003],dtype='int64')
table['z']=MaskedColumn([.001,.001,.001,0.],mask=[False,False,False,True])
table['mag']=MaskedColumn([18.,14.,12.,0.],mask=[False,False,False,True])
table['morph']=['S','E','S','?']
table['velocity']=[1000.,1100.,1200.,1300.]; table['velocity'].unit='km/s'
table['name'].description='Object <name> and & identity'
r.save_table(table,OUT/'table.vot')
loaded=r.load_table(OUT/'table.vot')
check('integer64_votable_roundtrip',int(loaded['source_id'][1])==9223372036854770001)
check('missing_values_roundtrip',np.ma.is_masked(loaded['z'][3]))
check('units_roundtrip',str(loaded['velocity'].unit)=='km / s')
check('description_roundtrip',loaded['name'].description==table['name'].description)
check('scalar_integer_exact',r.scalar(loaded['source_id'][0])==9223372036854770000)
for op,value,expected in [('EQ','14',[1]),('NE','14',[0,2]),('LT','14',[2]),('LE','14',[1,2]),('GT','14',[0]),('GE','14',[0,1]),('KNOWN','',[0,1,2]),('UNKNOWN','',[3]),('IN','12,14',[1,2])]:
    check('local_'+op,np.flatnonzero(r.evaluate(table,rule('mag',op,value))).tolist()==expected)
check('between',np.flatnonzero(r.evaluate(table,rule('mag','BETWEEN','12',upper='15'))).tolist()==[1,2])
check('text_contains',np.flatnonzero(r.evaluate(table,rule('name','CONTAINS','survey'))).tolist()==[0,2])
check('text_starts',np.flatnonzero(r.evaluate(table,rule('name','STARTS','NGC'))).tolist()==[1])
check('native_morphology',np.flatnonzero(r.evaluate(table,rule('morph','EQ','E'))).tolist()==[1])
check('unit_conversion',np.flatnonzero(r.evaluate(table,rule('velocity','LE','1100000',unit='m/s'))).tolist()==[0,1])
check('integer_condition_exact',np.flatnonzero(r.evaluate(table,rule('source_id','EQ','9223372036854770001'))).tolist()==[1])
nested=dict(logic='ANY',children=[dict(logic='ALL',children=[rule('morph','EQ','S'),rule('mag','LT','15')]),rule('name','STARTS','NGC')])
check('nested_any_all',np.flatnonzero(r.evaluate(table,nested)).tolist()==[1,2])
metadata={c['name']:c for c in r.columns(table)}
sql=r.compile_condition(nested,metadata)
check('adql_nested_logic',' OR ' in sql and ' AND ' in sql and '"mag"<15.0' in sql)
check('adql_units','1100.0' in r.compile_condition(rule('velocity','LE','1100000',unit='m/s'),metadata))
check('adql_integer_exact','9223372036854770001' in r.compile_condition(rule('source_id','EQ','9223372036854770001'),metadata))
check('quoted_identifiers',r.identifier('a"b')=='"a""b"')
check('quoted_strings',r.literal("O'Brien")=="'O''Brien'")
raises('invalid_missing_column',lambda:r.evaluate(table,rule('not_downloaded','EQ','1')))
raises('invalid_range',lambda:r.evaluate(table,rule('mag','BETWEEN','20',upper='10')))
raises('invalid_unit',lambda:r.evaluate(table,rule('velocity','GT','1',unit='Jy')))
raises('remote_wildcard_rejected',lambda:r.compile_condition(rule('name','CONTAINS','a_b'),metadata))
raises('group_cycle_rejected',lambda:r.rule_tree([dict(id=1,parent=2,kind='GROUP',stage='POST'),dict(id=2,parent=1,kind='GROUP',stage='POST')],'POST'))
raises('cross_stage_parent_rejected',lambda:r.rule_tree([dict(id=1,parent=0,kind='GROUP',stage='PRE'),dict(id=2,parent=1,kind='RULE',stage='POST')],'POST'))
mapping=dict(ra='ra',dec='dec',name='name',id='source_id',spectral='z',spectral_kind='REDSHIFT',brightness='mag',brightness_key='test B magnitude',brightness_kind='MAGNITUDE')
rows=r.mapped_rows(table,mapping,'TEST','fixture')
check('mapped_ids_exact',rows[1]['catalogue_id']=='9223372036854770001')
check('mapped_unknown_spectrum',rows[3]['redshift'] is None)
hidden=r.suppress(rows,5,20)
check('major_identifier_wins',hidden['fixture:0']['name']=='NGC 1' and hidden['fixture:2']['name']=='NGC 1')
check('known_speed_difference_retained',not r.suppress([dict(rows[0],redshift=.001),dict(rows[1],redshift=.01)],5,20))
check('unknown_speed_sky_only',len(r.suppress([dict(rows[0],redshift=None),rows[1]],5,20))==1)
check('brightness_magnitude_order',r.suppress([dict(rows[0],name='a'),dict(rows[2],name='b')],5,20)['fixture:0']['name']=='b')
check('incomparable_brightness_stable_identity',r.suppress([dict(rows[0],name='a',brightness_key='B'),dict(rows[2],name='b',brightness_key='R')],5,20)['fixture:2']['name']=='a')
chain=[dict(rows[0],ra=i*4/3600,name='source '+str(i),row_key='chain:'+str(i),catalogue_id=str(i),brightness_key='') for i in range(3)]
chain_hidden=r.suppress(chain,5,20)
check('no_transitive_chain',set(chain_hidden)=={'chain:1'})
check('angular_exact_boundary',len(r.suppress([dict(chain[0],ra=0),dict(chain[1],ra=5/3600)],5,20))==1)
check('angular_outside_boundary',not r.suppress([dict(chain[0],ra=0),dict(chain[1],ra=5.01/3600)],5,20))
check('speed_exact_boundary',len(r.suppress([dict(chain[0],redshift=0),dict(chain[1],redshift=20/r.C_KMS)],5,20))==1)
check('optical_velocity',np.isclose(r.spectral_redshift(1000,dict(spectral_kind='OPTICAL',spectral_unit='km/s')),1000/r.C_KMS))
check('radio_velocity',np.isclose(r.spectral_redshift(1000,dict(spectral_kind='RADIO',spectral_unit='km/s')),1000/(r.C_KMS-1000)))
check('relativistic_velocity',np.isclose(r.spectral_redshift(1000,dict(spectral_kind='RELATIVISTIC',spectral_unit='km/s')),np.sqrt((1+1000/r.C_KMS)/(1-1000/r.C_KMS))-1))
check('negative_redshift_retained',r.spectral_redshift(-.001,dict(spectral_kind='REDSHIFT'))==-.001)
check('invalid_redshift_unknown',r.spectral_redshift(-1,dict(spectral_kind='REDSHIFT')) is None)
galactic=Table(dict(l=[0.],b=[0.],name=['GC']))
galrow=r.mapped_rows(galactic,dict(ra='l',dec='b',name='name',sky_frame='galactic'),'TEST','gal')[0]
check('galactic_conversion',abs(galrow['ra']-266.405)<.01 and abs(galrow['dec']+28.936)<.01)
spec=dict(provider='GAIA',table='gaiadr3.gaia_source',columns=r.columns(table),mapping=mapping,retrieve=['morph'],local_dependencies=['velocity'],remote_conditions=nested)
field=dict(ra=0.,dec=0.,radius=.01,polygon=[[359.99,-.01],[.01,-.01],[.01,.01],[359.99,.01]])
query=s.builder(spec,field)
check('builder_dependencies','velocity' in query and 'source_id' in query and 'morph' in query)
check('builder_polygon',"'ICRS'" in query and 'POLYGON' in query)
check('service_job_validation',all(s.valid_job(v['base']+'/async/123',k) for k,v in s.SERVICES.items()))
check('foreign_job_rejected',not s.valid_job('https://evil.example/async/123','GAIA'))
check('wrong_job_path_rejected',not s.valid_job(s.SERVICES['GAIA']['base']+'/asyncness/123','GAIA'))
raises('budget_bytes',lambda:r.load_table(OUT/'table.vot',1))
view=dict(visible=[1,3],matched=[0,1,3],hidden={'0':dict(reason='nearby',name='NGC 1')},settings={})
manifest=dict(provider='TEST',table='fixture',adql='SELECT "source_id" <script>',mapping=mapping,links=[])
html=Path(h.snapshot(OUT/'html',table,manifest,view,['name','source_id']))
text=html.read_text(encoding='utf-8')
check('html_integer_exact','9223372036854770001' in text and '"9223372036854770001"' in text)
check('html_escaping','&lt;script&gt;' in text and 'Object &lt;name&gt; and &amp; identity' in text)
check('html_download_matches',len(r.load_table(OUT/'html/filtered.vot'))==len(view['matched']))
check('paged_preview',len(r.preview(table,[0,1,2,3],['name'],page=1,size=2)['rows'])==2)
empty_display=r.preview(table,[0,1],[])
check('explicit_empty_preview_columns',empty_display['columns']==[] and all(row['values']==[] for row in empty_display['rows']))
# The VOTable status must be honoured even when rows are otherwise well-formed.
body=(OUT/'table.vot').read_text(encoding='utf-8')
position=body.index('</RESOURCE>')
(OUT/'overflow.vot').write_text(body[:position]+'<INFO name="QUERY_STATUS" value="OVERFLOW">limited</INFO>'+body[position:],encoding='utf-8')
raises('overflow_status_rejected',lambda:r.load_table(OUT/'overflow.vot'))
# Provider-style BINARY data must keep signed 64-bit nulls and identifiers exact.
from astropy.io.votable import from_table,writeto,converters
binary=Table()
binary['id']=MaskedColumn([9223372036854770001,-9223372036854775808],mask=[False,True],dtype='int64')
converter_before=converters.Long.binparse
import base64,struct
encoded=base64.b64encode(struct.pack('>qq',9223372036854770001,-9223372036854775808)).decode()
(OUT/'binary-long.vot').write_text('<VOTABLE version="1.3" xmlns="http://www.ivoa.net/xml/VOTable/v1.3"><RESOURCE><TABLE><FIELD name="id" datatype="long"><VALUES null="-9223372036854775808"/></FIELD><DATA><BINARY><STREAM encoding="base64">'+encoded+'</STREAM></BINARY></DATA></TABLE></RESOURCE></VOTABLE>',encoding='utf-8')
binary_loaded=r.load_table(OUT/'binary-long.vot')
check('binary64_exact',int(binary_loaded['id'][0])==9223372036854770001)
check('binary64_null_mask',np.ma.is_masked(binary_loaded['id'][1]))
check('converter_restored',converters.Long.binparse is converter_before)
flags=Table(dict(flag=[True,False]))
check('boolean_local',r.evaluate(flags,rule('flag','EQ','true')).tolist()==[True,False])
check('boolean_remote',r.compile_condition(rule('flag','EQ','true'),{c['name']:c for c in r.columns(flags)})=='"flag"=\'true\'')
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
revealed=dict(view,visible=[0,1,3],settings=dict(mapping=mapping,suppression=dict(show_hidden=True)))
revealed['hidden']={'0':dict(reason='nearby',name='NGC 1',representative='fixture:1')}
revealed_html=Path(h.snapshot(OUT/'revealed',table,dict(manifest,provider='SIMBAD',mapping={}),revealed,['name'])).read_text(encoding='utf-8')
check('html_table_never_proximity_hidden','id="hidden"' not in revealed_html and '3 matched table rows' in revealed_html)
check('html_uses_current_mappings','sim-id?Ident=' in revealed_html)
check('html_no_marker_hiding_column','Marker hiding' not in revealed_html and 'r.hidden' not in revealed_html)
check('editable_major_aliases',len(r.suppress([dict(chain[0],name='survey',aliases='IC 42'),dict(chain[1],name='b')],5,20))==1)
check('gaia_indexed_native_identifiers','POINT(\'ICRS\',ra,dec)' in query and 'FROM gaiadr3.gaia_source' in query)
check('irsa_galactic_native_geometry',"'GALACTIC'" not in s.builder(dict(irsa_spec,mapping=dict(mapping,sky_frame='galactic')),field))
pgc_table=Table(dict(ra=[0.],dec=[0.],name=['NGC 1'],PGC=['PGC 1']))
pgc_row=r.mapped_rows(pgc_table,dict(ra='ra',dec='dec',name='name',id='PGC'),'VIZIER','pgc')[0]
check('string_pgc_identity_exact',pgc_row['catalogue_id']=='PGC 1')
check('string_pgc_alias_not_duplicated',pgc_row['aliases']=='PGC 1')
ties=[dict(chain[0],catalogue_id='z',brightness=12.,brightness_key='B',brightness_kind='MAGNITUDE'),dict(chain[1],catalogue_id='a',brightness=12.,brightness_key='B',brightness_kind='MAGNITUDE')]
check('equal_brightness_uses_stable_identity',r.suppress(ties,5,20)['chain:0']['representative']=='chain:1')
zero_name=Table(dict(ra=[0.],dec=[0.],name=np.array([0],dtype='int64')))
zero_row=r.mapped_rows(zero_name,dict(ra='ra',dec='dec',name='name'),'TEST','zero')[0]
check('numeric_name_identity_zero_preserved',zero_row['name']=='0' and zero_row['catalogue_id']=='0')
named=Table(dict(ra=[0.,0.,0.],dec=[0.,0.,0.],common=['Messier 1','',''],counter=[42,43,44],prefix=['NGC','IC','']))
named_mapping=dict(ra='ra',dec='dec',name='common',id='counter',prefix='prefix')
named_rows=r.mapped_rows(named,named_mapping,'VIZIER','names')
check('common_name_precedes_prefixed_id',named_rows[0]['name']=='Messier 1' and named_rows[0]['catalogue_id']=='NGC 42')
check('prefix_combines_with_object_id',named_rows[1]['name']=='IC 43' and named_rows[1]['catalogue_id']=='IC 43')
check('object_id_without_prefix',named_rows[2]['name']=='44')
check('unnamed_row_fallback',r.mapped_rows(named,dict(ra='ra',dec='dec'),'VIZIER','unnamed')[0]['name']=='Row 1')
check('prefix_id_used_in_nearby_preference',r.suppress([dict(named_rows[0],name='survey',aliases='NGC 42'),dict(named_rows[1],name='survey',aliases='')],5,20)['names:1']['name']=='survey')
(OUT/'checks.json').write_text(json.dumps(checks,indent=2),encoding='utf-8')
print('ADVANCED_CORE',len(checks),'checks passed')

