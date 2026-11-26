"""Supported TAP services, metadata discovery and bounded UWS retrieval."""
from datetime import datetime, timezone
from pathlib import Path
import re
import time
from urllib.parse import urlencode, urlparse, urljoin
from urllib.error import HTTPError
from urllib.request import Request, HTTPRedirectHandler, build_opener
import xml.etree.ElementTree as ET
from . import catalogue_results as results, query_transport, simbad_service

SERVICES = {
    'NED': dict(label='NED',base='https://ned.ipac.caltech.edu/tap',web='https://ned.ipac.caltech.edu/'),
    'SIMBAD': dict(label='SIMBAD',base='https://simbad.cds.unistra.fr/simbad/sim-tap',web='https://simbad.cds.unistra.fr/'),
    'VIZIER': dict(label='VizieR',base='https://tapvizier.cds.unistra.fr/TAPVizieR/tap',web='https://vizier.cds.unistra.fr/viz-bin/VizieR'),
    'GAIA': dict(label='ESA Gaia',base='https://gea.esac.esa.int/tap-server/tap',web='https://gea.esac.esa.int/archive/'),
    'IRSA': dict(label='NASA/IPAC IRSA',base='https://irsa.ipac.caltech.edu/TAP',web='https://irsa.ipac.caltech.edu/applications/Gator/'),
}
PRESETS = {
    'NED': dict(label='NED objects',provider='NED',table='objdir',mapping=dict(ra='ra',dec='dec',name='prefname',id='objid',type='prefphytype',spectral='z',spectral_kind='REDSHIFT')),
    'SIMBAD': dict(label='SIMBAD objects',provider='SIMBAD',table='basic',mapping=dict(ra='ra',dec='dec',name='main_id',id='oid',type='otype',spectral='rvz_redshift',spectral_kind='REDSHIFT')),
    'GAIA': dict(label='Gaia DR3 sources',provider='GAIA',table='gaiadr3.gaia_source',mapping=dict(ra='ra',dec='dec',name='designation',id='source_id',spectral='radial_velocity',spectral_kind='OPTICAL',spectral_unit='km/s',spectral_frame='barycentric',brightness='phot_g_mean_mag',brightness_key='Gaia DR3 G magnitude',brightness_kind='MAGNITUDE')),
    '2MASS_PSC': dict(label='2MASS point sources',provider='IRSA',table='fp_psc',mapping=dict(ra='ra',dec='dec',name='designation',brightness='j_m',brightness_key='2MASS J magnitude',brightness_kind='MAGNITUDE')),
    '2MASS_XSC': dict(label='2MASS extended sources',provider='IRSA',table='fp_xsc',mapping=dict(ra='ra',dec='dec',name='designation',brightness='j_m_k20fe',brightness_key='2MASS J isophotal magnitude',brightness_kind='MAGNITUDE')),
    'ALLWISE': dict(label='AllWISE sources',provider='IRSA',table='allwise_p3as_psd',mapping=dict(ra='ra',dec='dec',name='designation',brightness='w1mpro',brightness_key='AllWISE W1 profile magnitude',brightness_kind='MAGNITUDE')),
    'RC3': dict(label='RC3 bright galaxies',provider='VIZIER',table='VII/155/rc3',mapping=dict(ra='RA2000',dec='DE2000',name='name',id='PGC',type='type',aliases='altname',ra_unit='deg',dec_unit='deg',spectral='cz',spectral_kind='OPTICAL',spectral_unit='km/s',brightness='BT',brightness_key='RC3 total B magnitude',brightness_kind='MAGNITUDE')),
    'HIPASS': dict(label='HIPASS H I sources',provider='VIZIER',table='VIII/73/hicat',mapping=dict(ra='RAJ2000',dec='DEJ2000',name='HIPASS',spectral='RV50max',spectral_kind='OPTICAL',spectral_unit='km/s',spectral_frame='heliocentric',brightness='Sint',brightness_key='HIPASS integrated H I flux',brightness_kind='FLUX')),
}


def service(provider):
    if provider not in SERVICES: raise ValueError('Unsupported catalogue service.')
    return SERVICES[provider]


def canonical_job(url, provider):
    base=urlparse(service(provider)['base']+'/async'); parsed=urlparse(url)
    hosts={base.hostname}
    if provider=='SIMBAD':
        hosts.update(('simbad.u-strasbg.fr','simbad.cfa.harvard.edu','simbad.harvard.edu'))
    try: port=parsed.port
    except ValueError: return None
    suffix=parsed.path[len(base.path)+1:] if parsed.path.startswith(base.path+'/') else ''
    if (parsed.scheme not in ('https','http') or parsed.hostname not in hosts or
            port not in (None,80 if parsed.scheme=='http' else 443) or
            parsed.username or parsed.password or parsed.query or parsed.fragment or
            suffix in ('.','..') or not re.fullmatch(r'[A-Za-z0-9_.-]+',suffix)):
        return None
    if provider=='SIMBAD':
        # A Harvard job lives on Harvard. Never rewrite it to Strasbourg.
        root = simbad_service.ROOTS[1] if parsed.hostname in ('simbad.cfa.harvard.edu','simbad.harvard.edu') else simbad_service.ROOTS[0]
        return root+parsed.path
    return base._replace(path=parsed.path).geturl()


def valid_job(url, provider):
    return canonical_job(url,provider)==url


def uws_mutation(url,data=None,method=None,timeout=60):
    """Return the UWS redirect itself. Never resubmit after a redirect failure."""
    class NoRedirect(HTTPRedirectHandler):
        def redirect_request(self,req,fp,code,msg,headers,newurl): return None
    request=Request(url,data=data,method=method,headers={
        'User-Agent':'FRELLED/6','Content-Type':'application/x-www-form-urlencoded'})
    try:
        with build_opener(NoRedirect()).open(request,timeout=timeout) as response:
            body=response.read(65537)
            if len(body)>65536: raise ValueError('TAP job response exceeded its size allowance.')
            return body,response.geturl()
    except HTTPError as exc:
        if exc.code in (301,302,303) and exc.headers.get('Location'):
            return b'',urljoin(url,exc.headers['Location'])
        raise


def cleanup(url, provider):
    if not valid_job(url,provider): raise ValueError('Invalid TAP job URL.')
    try:
        if provider in ('NED','IRSA'):
            uws_mutation(url,data=b'ACTION=DELETE',timeout=10)
        else:
            try: uws_mutation(url,method='DELETE',timeout=10)
            except Exception:
                if provider=='GAIA':
                    key=urlparse(url).path.rsplit('/',1)[-1]
                    body,_=uws_mutation(service(provider)['base']+'/deletejobs',
                        data=urlencode(dict(JOB_IDS=key)).encode(),timeout=10)
                else: body,_=uws_mutation(url,data=b'ACTION=DELETE',timeout=10)
                if b'QUERY_STATUS' in body and b'ERROR' in body:
                    raise ValueError('Service refused TAP job deletion.')
    except Exception:
        # Some gateways delete a job but return an error while generating their
        # redirect response. Confirm its absence before clearing cleanup state.
        try: query_transport.request(url+'/phase',attempts=1,timeout=10,max_body=65536)
        except HTTPError as exc:
            if exc.code in (404,410): return
        raise


def asynchronous(provider, parameters, status=None, job_state=None, max_body=128*1024*1024):
    base=(simbad_service.select(status)+'/simbad/sim-tap' if provider=='SIMBAD' else service(provider)['base']); job=None
    try:
        if status: status('Submitting asynchronous '+service(provider)['label']+' query...')
        values=parameters if provider=='IRSA' else dict(parameters,PHASE='RUN',EXECUTIONDURATION=600)
        body,location=uws_mutation(base+'/async',
            data=urlencode(values).encode(),
            timeout=query_transport.REQUEST_TIMEOUT)
        location=location.rstrip('/')
        canonical=canonical_job(location,provider)
        if canonical: job=canonical
        else:
            if not body: raise ValueError('Service returned an unsupported TAP job address: '+location)
            root=ET.fromstring(body)
            key=next((n.text for n in root.iter() if n.tag.split('}')[-1]=='jobId'),None)
            if not key or '/' in key: raise ValueError('Service did not return a TAP job identifier.')
            job=base+'/async/'+key
        if not valid_job(job,provider): raise ValueError('Service returned an invalid TAP job URL.')
        if job_state: job_state(dict(url=job,provider=provider))
        deadline=time.monotonic()+720
        waits=0
        while time.monotonic()<deadline:
            phase=query_transport.request(job+'/phase',status=status,max_body=65536)[0].decode().strip().upper()
            if phase=='COMPLETED':
                if status: status('Downloading completed catalogue table...')
                return query_transport.request(job+'/results/result',status=status,max_body=max_body)[0]
            if phase in ('ERROR','ABORT','ABORTED'):
                error=query_transport.request(job+'/error',attempts=1,max_body=65536)[0].decode(errors='replace')
                raise ValueError(provider+' TAP '+phase+': '+re.sub('<[^>]*>',' ',error)[:1000])
            if phase=='PENDING':
                uws_mutation(job+'/phase',data=b'PHASE=RUN')
            elif phase not in ('QUEUED','EXECUTING','HELD','SUSPENDED'):
                raise ValueError('Unknown TAP job status: '+phase)
            waits+=1
            if status: status(provider+f' query {phase.lower()}. Waiting for the service ({waits}/{query_transport.wait_retries()})...')
            if waits>=query_transport.wait_retries():
                raise ValueError(provider+f' query did not finish after {waits} service checks. Adjust "Maximum retries" in "Survey mirrors" or try again later.')
            time.sleep(2)
        raise ValueError('Asynchronous catalogue query exceeded its twelve-minute allowance.')
    finally:
        if job:
            try: cleanup(job,provider)
            except Exception as exc: print('FRELLED catalogue cleanup:',exc)
            else:
                if job_state: job_state(None)


def fetch(provider, adql, path, row_limit=100000, byte_limit=128*1024*1024,
          status=None, job_state=None, asynchronous_query=True):
    if not re.match(r'^\s*(?:--[^\n]*\n\s*)*SELECT\b',adql,re.I):
        raise ValueError('Expert ADQL must be a SELECT query.')
    values=dict(REQUEST='doQuery',LANG='ADQL',FORMAT='votable_plain' if provider=='GAIA' else 'votable',MAXREC=int(row_limit)+1,QUERY=adql)
    if asynchronous_query:
        body=asynchronous(provider,values,status,job_state,byte_limit)
    elif provider=='SIMBAD':
        body=simbad_service.sync(urlencode(values).encode(),status=status,max_body=byte_limit)[0]
    else:
        body=query_transport.request(service(provider)['base']+'/sync',data=urlencode(values).encode(),
                                     status=status,max_body=byte_limit)[0]
    Path(path).write_bytes(body)
    table=results.load_table(path,byte_limit)
    if len(table)>row_limit: raise ValueError('Catalogue exceeded its row budget. Narrow the query or increase the budget.')
    return table


def metadata_array(datatype, arraysize):
    """TAP_SCHEMA may use -1 for unspecified scalar size (not a vector)."""
    kind=str(datatype).lower()
    if any(k in kind for k in ('char','string')): return False
    size=str(arraysize or '').strip()
    return size not in ('', '1', '-1', '1.0', '-1.0') or 'array' in kind or '[]' in kind


def discover(provider, directory, search='', table_name='', status=None, mirror_client=None, _tap_only=False):
    if provider=='VIZIER' and not _tap_only:
        from .vizier_mirrors import Client
        client=mirror_client or Client(status=status)
        answer=client.discover(directory,search,table_name,
            lambda:discover(provider,directory,search,table_name,status,_tap_only=True))
        answer['vizier_root']=client.root
        answer['protocol']=client.protocol
        return answer
    directory=Path(directory)
    if table_name:
        names=[table_name]
        if provider=='VIZIER': names.append('"'+table_name+'"')
        if provider=='NED' and '.' not in table_name: names.append('NEDTAP.'+table_name)
        sql='SELECT * FROM TAP_SCHEMA.columns WHERE table_name IN ('+','.join(results.literal(n) for n in names)+')'
    else:
        pattern='%'+search+'%'
        sql='SELECT TOP 201 table_name,description FROM TAP_SCHEMA.tables'
        if provider=='GAIA':
            # Gaia's TAP_SCHEMA view rejects LIKE predicates. Its bounded table
            # inventory is small, so search names and descriptions locally.
            sql='SELECT table_name,description FROM TAP_SCHEMA.tables'
        elif search: sql+=' WHERE table_name LIKE '+results.literal(pattern)+' OR description LIKE '+results.literal(pattern)
    table=fetch(provider,sql,directory/'metadata.vot',row_limit=10000,byte_limit=8*1024*1024,
                status=status,asynchronous_query=False)
    if not table_name:
        if provider=='GAIA' and search:
            table=table[[search.lower() in (str(row['table_name'])+' '+str(results.scalar(row['description']) or '')).lower() for row in table]]
        return dict(tables=[dict(name=str(r['table_name']).strip('"') if provider=='VIZIER' else str(r['table_name']),
                                description=str(results.scalar(r['description']) or '')) for r in table[:200]],
                    more=len(table)>200)
    metadata=[]
    for row in table:
        get=lambda n: results.scalar(row[n]) or ''
        metadata.append(dict(name=str(get('column_name')).strip('"') if provider=='VIZIER' else str(get('column_name')),datatype=str(get('datatype')),
            unit=str(get('unit')),ucd=str(get('ucd')),description=str(get('description')),
            array=metadata_array(get('datatype'),get('arraysize') if 'arraysize' in table.colnames else '')))
    if not metadata: raise ValueError('No columns found. Check the exact service and table name.')
    return dict(version=1,service=provider,table=table_name,columns=metadata,
        capabilities=dict(builder=True,expert_adql=True,joins=True,asynchronous=True),
        documentation=catalogue_url(provider,table_name))


def validate_mapping(mapping, metadata):
    names={c['name'] for c in metadata if not c.get('array')}
    return {k:v for k,v in mapping.items() if k not in ('ra','dec','name','id','prefix','type','spectral','brightness','aliases') or v in names}


def native_identifier(provider,name,table=False):
    if provider=='GAIA' and re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*',name):
        return name
    if provider=='IRSA':
        if not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*',name):
            raise ValueError('IRSA needs its native unquoted identifiers. Use expert ADQL for other expressions.')
        return name
    return results.table_identifier(name) if table else results.identifier(name)


def builder(spec, field):
    metadata={c['name']:c for c in spec['columns']}
    mapping=spec['mapping']; tree=spec.get('remote_conditions',dict(logic='ALL',children=[]))
    if any(rule.get('region_range') for rule in spec.get('rules',[])):
        tree=results.rule_tree(results.resolve_region_rules(spec['rules'],mapping,field),'PRE')
    selected=set(spec.get('retrieve',[])) | results.dependencies(tree) | set(spec.get('local_dependencies',[]))
    selected.update(mapping.get(role) for role in ('ra','dec','name','id','prefix','type','spectral','brightness','aliases') if mapping.get(role))
    if not selected: raise ValueError('Choose at least one output column.')
    missing=selected-set(metadata)
    if missing: raise ValueError('Columns are absent from this table: '+', '.join(sorted(missing)))
    arrays=sorted(name for name in selected if metadata[name].get('array'))
    if arrays: raise ValueError('Array-valued columns need an expert query: '+', '.join(arrays)+'.')
    quote=lambda name:native_identifier(spec['provider'],name)
    condition=results.compile_condition(tree,metadata,quote)
    clauses=[] if condition=='1=1' else [condition]
    if mapping.get('ra') and mapping.get('dec'):
        ra,dec=quote(mapping['ra']),quote(mapping['dec'])
        # Column units are explicit. String sexagesimal coordinates need expert ADQL.
        for role,unit in (('ra','deg'),('dec','deg')):
            meta=metadata[mapping[role]]
            if not results.is_numeric(meta): raise ValueError('String coordinates need a numeric coordinate mapping or expert ADQL.')
            factor=(1*u.Unit(mapping.get(role+'_unit') or meta.get('unit') or unit)).to_value(u.deg)
            if factor!=1:
                if role=='ra': ra='('+ra+'*'+repr(float(factor))+')'
                else: dec='('+dec+'*'+repr(float(factor))+')'
        frame=mapping.get('sky_frame','icrs').lower()
        if frame=='galactic':
            centre=SkyCoord(field['ra']*u.deg,field['dec']*u.deg,frame='icrs').galactic
            coords=','.join(map(str,(centre.l.deg,centre.b.deg,field['radius'])))
            shape='CIRCLE('+coords+')' if spec['provider']=='IRSA' else "CIRCLE('GALACTIC',"+coords+')'
            point='POINT('+ra+','+dec+')' if spec['provider']=='IRSA' else "POINT('GALACTIC',"+ra+','+dec+')'
        else:
            # IRSA's current geometry omits the deprecated frame argument.
            point='POINT('+ra+','+dec+')' if spec['provider']=='IRSA' else "POINT('ICRS',"+ra+','+dec+')'
            if field.get('polygon'):
                coords=','.join(format(float(v),'.12g') for p in field['polygon'] for v in p)
                shape='POLYGON('+coords+')' if spec['provider']=='IRSA' else "POLYGON('ICRS',"+coords+')'
            else:
                coords=','.join(format(float(field[k]),'.12g') for k in ('ra','dec','radius'))
                shape='CIRCLE('+coords+')' if spec['provider']=='IRSA' else "CIRCLE('ICRS',"+coords+')'
        clauses.insert(0,'CONTAINS('+point+','+shape+')=1')
    basic=spec.get('basic_settings',{})
    if (spec['provider'],spec['table'].split('.')[-1]) in (('NED','objdir'),('SIMBAD','basic')):
        from . import query_catalog
        provider=spec['provider']; codes=query_catalog.type_codes(provider,basic.get('types',[]))
        type_col='prefphytype' if provider=='NED' else 'otype'
        z_col='z' if provider=='NED' else 'rvz_redshift'
        name_col='prefname' if provider=='NED' else 'main_id'
        if codes: clauses.append(quote(type_col)+' IN ('+','.join(results.literal(c) for c in codes)+')')
        if basic.get('redshifts_only'):
            clauses.append(quote(z_col)+' > -1')
            if basic.get('in_range') and field.get('redshift_range') is not None:
                lo,hi=field['redshift_range']
                clauses.append(quote(z_col)+' BETWEEN '+repr(float(lo))+' AND '+repr(float(hi)))
        for option,prefixes in query_catalog.SURVEY_PREFIXES.items():
            if basic.get(option):
                clauses.extend(quote(name_col)+' NOT LIKE '+results.literal(prefix+'%') for prefix in prefixes)
    return 'SELECT '+','.join(quote(n) for n in metadata if n in selected)+' FROM '+native_identifier(spec['provider'],spec['table'],table=True)+(' WHERE '+' AND '.join(clauses) if clauses else '')


# Imported late to keep dependency errors explicit in the worker.
from astropy import units as u
from astropy.coordinates import SkyCoord



def object_url(manifest, row):
    provider=manifest['provider']
    mapping=manifest.get('mapping',{})
    def value(role):
        name=mapping.get(role)
        return results.scalar(row[name]) if name in row.colnames else None
    common=value('name'); identity=value('id'); prefix=value('prefix')
    name=results.object_label(common,identity,prefix,'')
    if provider=='NED/SIMBAD' and 'provider' in row.colnames: provider=str(row['provider'])
    if provider=='NED' and name:
        return 'https://ned.ipac.caltech.edu/byname?'+urlencode(dict(objname=str(name)))
    if provider=='SIMBAD' and name:
        root=manifest.get('simbad_root',simbad_service.ROOTS[0])
        if root not in simbad_service.ROOTS: root=simbad_service.ROOTS[0]
        return root+'/simbad/sim-id?'+urlencode(dict(Ident=str(name)))
    if provider=='VIZIER':
        from .vizier_mirrors import ROOTS
        root=manifest.get('vizier_root',ROOTS[0])
        if root not in ROOTS: root=ROOTS[0]
        web=root+'/viz-bin/VizieR'
        params={'-source':manifest['table']}
        if identity is not None and mapping.get('id'): params[mapping['id']]=str(identity)
        elif common is not None and mapping.get('name'): params[mapping['name']]=str(common)
        else: return web+'?'+urlencode(params)
        return web+'?'+urlencode(params)
    if provider=='IRSA' and value('ra') is not None and value('dec') is not None:
        return 'https://irsa.ipac.caltech.edu/cgi-bin/Gator/nph-query?'+urlencode(dict(
            catalog=manifest['table'],spatial='Cone',radius=1,radunits='arcsec',
            objstr=str(value('ra'))+' '+str(value('dec')),outfmt=1))
    # Gaia's archive has no assumed stable source-detail URL. Link to its catalogue UI.
    return service(provider)['web'] if provider in SERVICES else ''


def catalogue_url(provider,table,simbad_root=None,vizier_root=None):
    if provider=='VIZIER':
        from .vizier_mirrors import ROOTS
        root=vizier_root if vizier_root in ROOTS else ROOTS[0]
        return root+'/viz-bin/VizieR?'+urlencode({'-source':table})
    if provider=='IRSA': return 'https://irsa.ipac.caltech.edu/cgi-bin/Gator/nph-dd?'+urlencode(dict(catalog=table))
    if provider=='GAIA': return 'https://gea.esac.esa.int/archive/documentation/GDR3/'
    if provider=='SIMBAD':
        root=simbad_root if simbad_root in simbad_service.ROOTS else simbad_service.ROOTS[0]
        return root+('/simbad/guide/otypes.htx' if root==simbad_service.ROOTS[1] else '/guide/otypes.htx')
    return 'https://ned.ipac.caltech.edu/Documents/Guides/Interface/TAP'
