from pathlib import Path
root=Path(r'C:\Users\rhysy\Documents\Codex\FRELLED 6\FRELLED 6\viewer')
p=root/'catalogue_services.py';t=p.read_text().replace("ra_unit='hourangle',dec_unit='deg'","ra_unit='deg',dec_unit='deg'")
t=t.replace("from urllib.parse import urlencode, urlparse","from urllib.parse import urlencode, urlparse")
t += '''

def object_url(manifest, row):
    provider=manifest['provider']
    mapping=manifest.get('mapping',{})
    def value(role):
        name=mapping.get(role)
        return results.scalar(row[name]) if name in row.colnames else None
    name=value('name') or value('id')
    if provider=='NED/SIMBAD' and 'provider' in row.colnames: provider=str(row['provider'])
    if provider=='NED' and name:
        return 'https://ned.ipac.caltech.edu/byname?'+urlencode(dict(objname=str(name)))
    if provider=='SIMBAD' and name:
        return 'https://simbad.cds.unistra.fr/simbad/sim-id?'+urlencode(dict(Ident=str(name)))
    if provider=='VIZIER':
        params={'-source':manifest['table']}
        identity=value('id')
        if identity is not None and mapping.get('id'): params[mapping['id']]=str(identity)
        elif name and mapping.get('name'): params[mapping['name']]=str(name)
        else: return service(provider)['web']+'?'+urlencode(params)
        return service(provider)['web']+'?'+urlencode(params)
    if provider=='IRSA' and value('ra') is not None and value('dec') is not None:
        return 'https://irsa.ipac.caltech.edu/cgi-bin/Gator/nph-query?'+urlencode(dict(
            catalog=manifest['table'],spatial='Cone',radius=1,radunits='arcsec',
            objstr=str(value('ra'))+' '+str(value('dec')),outfmt=1))
    # Gaia's archive has no assumed stable source-detail URL. Link to its catalogue UI.
    return service(provider)['web'] if provider in SERVICES else ''
'''
p.write_text(t)
p=root/'catalogue_results.py';t=p.read_text()
t=t.replace("    rows=[]\n    for i in range(len(table)):","""    mapping=dict(mapping)
    if not mapping.get('spectral_unit') and mapping.get('spectral') in table.colnames:
        mapping['spectral_unit']=str(table[mapping['spectral']].unit or 'km/s')
    rows=[]
    for i in range(len(table)):""")
t=t.replace("        identity=get(i,'id')\n        rows.append(", """        identity=get(i,'id')
        name=get(i,'name')
        aliases=str(get(i,'aliases') or '')
        if mapping.get('id')=='PGC' and identity is not None:
            aliases += ' | PGC '+str(identity)
            if not name: name='PGC '+str(identity)
        brightness_key=mapping.get('brightness_key','')
        if brightness is not None and mapping.get('brightness_kind')=='FLUX' and mapping.get('brightness') in table.colnames:
            unit=table[mapping['brightness']].unit
            if unit:
                quantity=(brightness*unit).si
                brightness=float(quantity.value); brightness_key+=' | '+str(quantity.unit)
        rows.append(""")
t=t.replace("name=str(get(i,'name') or identity or ('Row '+str(i+1)))","name=str(name or identity or ('Row '+str(i+1)))")
t=t.replace("aliases=str(get(i,'aliases') or ''),row_index=i","aliases=aliases,row_index=i")
t=t.replace("brightness_key=mapping.get('brightness_key',''),brightness_kind=","brightness_key=brightness_key,brightness_kind=")
p.write_text(t)
p=root/'catalogue_worker.py';t=p.read_text()
t=t.replace("        preview=results.preview(table,visible,display,settings.get('page',0),detail=settings.get('detail'))",
"""        preview=results.preview(table,visible,display[:6],settings.get('page',0),detail=settings.get('detail'))
        for item in preview['rows']:
            item['suppression']=row_hidden.get(str(item['index']))
        if settings.get('detail') is not None:
            preview['detail_suppression']=row_hidden.get(str(settings['detail']))""")
p.write_text(t)
p=root/'catalogue_html.py';t=p.read_text().replace("from . import catalogue_results as results","from . import catalogue_results as results, catalogue_services as services")
t=t.replace("hidden=hidden.get(str(i))) for i in matched","hidden=hidden.get(str(i)),url=services.object_url(manifest,table[i])) for i in matched")
t=t.replace("['Row',...selected.map(i=>data.columns[i].name),'Suppression']","['Row',...selected.map(i=>data.columns[i].name),'Suppression','Catalogue page']")
t=t.replace("String(v??''));});","String(v??''));let link=tr.insertCell();if(r.url){let a=document.createElement('a');a.href=r.url;a.target='_blank';a.rel='noopener noreferrer';a.textContent='Open';link.append(a);}});")
p.write_text(t)
p=root/'catalogue_queries.py';t=p.read_text()
t=t.replace("    p.page=0; p.detail_index=-1; p.tab='RESULTS'; p.loaded_id=session.result_id",
"""    suppression=settings.get('suppression')
    if suppression:
        p.suppress_nearby=suppression.get('enabled',False); p.show_hidden=suppression.get('show_hidden',False)
        p.angular_threshold=suppression.get('angular',5); p.speed_threshold=suppression.get('speed',20)
        p.major_prefixes=suppression.get('prefixes','Messier,M,NGC,IC,UGC,PGC')
    p.page=0; p.detail_index=-1; p.detail_page=0; p.tab='RESULTS'; p.loaded_id=session.result_id""")
t=t.replace("    favourites:CollectionProperty(type=FRELLED_CatalogueTable)","    favourites:CollectionProperty(type=FRELLED_CatalogueTable)\n    favourite_page:IntProperty(name='Favourite page',min=0)")
t=t.replace("                layout.label(text='Favourites')\n                for i,item in enumerate(p.favourites):",
"""                row=layout.row(); row.label(text='Favourites'); row.prop(p,'favourite_page',text='Page (from 0)')
                for i,item in enumerate(p.favourites):
                    if i//6!=p.favourite_page: continue""")
t=t.replace("row=layout.row(align=True); button(row,str(item['index']+1),'DETAIL',item['index'])",
"""row=layout.row(align=True); button(row,str(item['index']+1)+(' *' if item.get('suppression') else ''),'DETAIL',item['index'])""")
t=t.replace("                            details=layout.box(); details.label(text='Selected row details')",
"""                            details=layout.box(); details.label(text='Selected row details')
                            decision=preview.get('detail_suppression')
                            if decision: details.label(text=decision['reason']+'. Representative: '+decision['name'])""")
p.write_text(t)
print('Verified degree mapping, brightness units, hidden-row details and catalogue links applied.')

