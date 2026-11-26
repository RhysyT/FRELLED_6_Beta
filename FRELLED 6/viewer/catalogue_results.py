"""Typed result tables, condition trees and proximity suppression (no Blender)."""
from collections import defaultdict
import csv
import hashlib
import json
import math
from pathlib import Path
import re
import threading

import numpy as np
from astropy import units as u
from astropy.coordinates import SkyCoord
from astropy.io.votable import parse, from_table, writeto
from astropy.io.votable import converters
from scipy.spatial import cKDTree

VERSION = 1
C_KMS = 299792.458
_PARSER_LOCK = threading.RLock()

OPERATORS = ('EQ','NE','LT','LE','GT','GE','BETWEEN','BETWEEN_EX','IN','CONTAINS','STARTS','KNOWN','UNKNOWN')


def scalar(value):
    if np.ma.is_masked(value): return None
    if isinstance(value, np.ndarray): return [scalar(v) for v in value]
    if isinstance(value, np.generic): value = value.item()
    if isinstance(value, bytes): return value.decode('utf-8', errors='replace')
    if isinstance(value, complex): return dict(real=scalar(value.real),imag=scalar(value.imag))
    if isinstance(value, float) and not math.isfinite(value): return None
    return value


def columns(table):
    return [dict(name=n, datatype=str(table[n].dtype), unit=str(table[n].unit or ''),
                 description=table[n].description or '', ucd=table[n].meta.get('ucd',''),
                 array=table[n].ndim != 1 or table[n].dtype.kind=='c' or (table[n].dtype.kind=='O' and any(isinstance(v,(np.ndarray,list,tuple)) for v in table[n][:8]))) for n in table.colnames]


def load_table(path, byte_limit=None):
    path = Path(path)
    if byte_limit and path.stat().st_size > byte_limit: raise ValueError('Catalogue exceeded its byte budget.')
    # Astropy's fast signed-long binary converter accepts a C long null value.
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
        finally: converters.Long.binparse=original
    def resources(items):
        for resource in items:
            yield resource
            yield from resources(resource.resources)
    infos = list(document.infos)
    for resource in resources(document.resources): infos.extend(resource.infos)
    for node in infos:
        if node.name == 'QUERY_STATUS' and str(node.value).upper() in ('ERROR','OVERFLOW'):
            raise ValueError('Incomplete catalogue response: '+str(node.content or node.value))
    return document.get_first_table().to_table(use_names_over_ids=True)


def save_table(table, path):
    writeto(from_table(table), str(path))


def write_json(path, value):
    path = Path(path); temporary = path.with_suffix(path.suffix+'.tmp')
    temporary.write_text(json.dumps(value, ensure_ascii=False, allow_nan=False), encoding='utf-8')
    temporary.replace(path)


def identifier(name):
    if not name or any(ord(c)<32 for c in name): raise ValueError('Invalid catalogue identifier.')
    return '"'+name.replace('"','""')+'"'


def table_identifier(name):
    return identifier(name) if '/' in name else '.'.join(identifier(p) for p in name.split('.'))


def literal(value):
    if isinstance(value,bool): return "'true'" if value else "'false'"
    return repr(value) if isinstance(value,(int,float)) else "'"+str(value).replace("'","''")+"'"


def rule_tree(rules, stage):
    chosen = [r for r in rules if r.get('stage','POST') == stage]
    by_id = {int(r['id']):r for r in chosen}
    if len(by_id)!=len(chosen) or 0 in by_id: raise ValueError('Invalid condition identifiers.')
    children = defaultdict(list)
    for rule in chosen:
        parent = int(rule.get('parent',0))
        if parent and (parent not in by_id or by_id[parent].get('kind')!='GROUP'):
            raise ValueError('A condition needs a group parent in the same download stage.')
        children[parent].append(rule)
    seen = set()
    def build(parent, depth=0):
        if depth>16: raise ValueError('Condition groups are nested too deeply.')
        nodes = []
        for rule in children[parent]:
            key = int(rule['id'])
            if key in seen: raise ValueError('Condition groups contain a cycle.')
            seen.add(key)
            if rule.get('kind') == 'GROUP':
                nested = build(key,depth+1)
                if nested: nodes.append(dict(logic=rule.get('logic','ALL'),children=nested))
            else: nodes.append(rule)
        return nodes
    result = dict(logic='ALL',children=build(0))
    if len(seen)!=len(chosen): raise ValueError('Condition groups contain a cycle.')
    return result


def dependencies(tree):
    if 'children' in tree:
        return set().union(*(dependencies(n) for n in tree['children'])) if tree['children'] else set()
    return {tree['column']}


def is_numeric(meta):
    return any(k in str(meta.get('datatype','')).lower() for k in ('int','short','long','float','double','real','decimal'))


def operand(value, meta, unit=''):
    if 'bool' in str(meta.get('datatype','')).lower():
        if unit: raise ValueError('Boolean conditions cannot have units.')
        if str(value).lower() not in ('true','false','1','0'): raise ValueError('Enter true or false for a Boolean flag.')
        return str(value).lower() in ('true','1')
    if is_numeric(meta):
        if any(k in str(meta['datatype']).lower() for k in ('float','double','real','decimal')):
            numeric = float(value)
        else:
            try: numeric = int(value)
            except ValueError: numeric = float(value)
        if not math.isfinite(numeric): raise ValueError('Condition values must be finite.')
        if unit:
            if not meta.get('unit'): raise ValueError('This column has no physical unit.')
            numeric = float((numeric*u.Unit(unit)).to_value(u.Unit(meta['unit'])))
        return numeric
    if unit: raise ValueError('Text conditions cannot have units.')
    return str(value)


def operands(rule, meta):
    op = rule['op']
    if op not in OPERATORS: raise ValueError('Unknown condition operator.')
    if op in ('KNOWN','UNKNOWN'): return []
    if op=='IN':
        raw = rule.get('value','')
        values = json.loads(raw) if raw.strip().startswith('[') else next(csv.reader([raw]))
        if not isinstance(values,list) or not values: raise ValueError('Enter a non-empty value list.')
    else: values = [rule.get('value','')]
    if op in ('BETWEEN','BETWEEN_EX'): values.append(rule.get('upper',''))
    values = [operand(v,meta,rule.get('unit','')) for v in values]
    if op in ('BETWEEN','BETWEEN_EX') and values[0]>values[1]: raise ValueError('Lower limit exceeds upper limit.')
    if op in ('CONTAINS','STARTS') and is_numeric(meta): raise ValueError('Text matching needs a text column.')
    return values


def compile_condition(tree, metadata, quote=identifier, negate=False):
    if 'children' in tree:
        logic = tree.get('logic','ALL')
        if logic not in ('ALL','ANY','NONE'): raise ValueError('Unknown group logic.')
        if logic=='NONE': join,child_negate=(' OR ',False) if negate else (' AND ',True)
        elif logic=='ALL': join,child_negate=(' OR ',True) if negate else (' AND ',False)
        else: join,child_negate=(' AND ',True) if negate else (' OR ',False)
        parts = [compile_condition(n,metadata,quote,child_negate) for n in tree['children']]
        return '('+join.join(parts)+')' if parts else ('1=0' if negate else '1=1')
    name = tree['column']
    if name not in metadata: raise ValueError('Unknown condition column: '+name)
    meta = metadata[name]
    if meta.get('array'): raise ValueError('Array-valued column "'+name+'" needs an expert query.')
    field = quote(name); op = tree['op']; values = operands(tree,meta)
    if op in ('KNOWN','UNKNOWN'):
        return field+(' IS NOT NULL' if (op=='KNOWN')!=negate else ' IS NULL')
    if op=='IN': result=field+' IN ('+','.join(map(literal,values))+')'
    elif op=='BETWEEN': result=field+' BETWEEN '+literal(values[0])+' AND '+literal(values[1])
    elif op=='BETWEEN_EX': result='('+field+'>'+literal(values[0])+' AND '+field+'<'+literal(values[1])+')'
    elif op in ('CONTAINS','STARTS'):
        if any(c in values[0] for c in ('%','_')):
            raise ValueError('Before-download text matching cannot contain % or _. Use expert ADQL.')
        result=field+' LIKE '+literal(('%' if op=='CONTAINS' else '')+values[0]+'%')
    else: result=field+dict(EQ='=',NE='<>',LT='<',LE='<=',GT='>',GE='>=')[op]+literal(values[0])
    return '('+field+' IS NULL OR NOT ('+result+'))' if negate else result


def evaluate(table, tree):
    if 'children' in tree:
        masks = [evaluate(table,n) for n in tree['children']]
        if not masks: return np.ones(len(table),dtype=bool)
        logic = tree.get('logic','ALL')
        if logic not in ('ALL','ANY','NONE'): raise ValueError('Unknown group logic.')
        combined=(np.logical_and if logic=='ALL' else np.logical_or).reduce(masks)
        return ~combined if logic=='NONE' else combined
    name = tree['column']
    if name not in table.colnames: raise ValueError('Column '+name+' was not retrieved. Select it and download again.')
    col = table[name]; meta = next(c for c in columns(table) if c['name']==name)
    if meta['array']: raise ValueError('Array-valued column "'+name+'" needs an expert query.')
    values = operands(tree,meta); op = tree['op']; known = ~np.ma.getmaskarray(col)
    if np.issubdtype(col.dtype,np.number): known &= np.isfinite(np.asarray(col))
    if op=='KNOWN': return known
    if op=='UNKNOWN': return ~known
    data = np.asarray(col)
    if op in ('CONTAINS','STARTS'):
        test = (lambda v: values[0] in str(v)) if op=='CONTAINS' else (lambda v:str(v).startswith(values[0]))
        mask = np.fromiter((test(scalar(v)) for v in col),bool,len(col))
    elif op=='IN': mask = np.isin(data,values)
    elif op=='BETWEEN': mask = (data>=values[0]) & (data<=values[1])
    elif op=='BETWEEN_EX': mask = (data>values[0]) & (data<values[1])
    else: mask = dict(EQ=np.equal,NE=np.not_equal,LT=np.less,LE=np.less_equal,GT=np.greater,GE=np.greater_equal)[op](data,values[0])
    return known & mask


def spectral_redshift(value, mapping):
    if value is None: return None
    value = float(value)
    if not math.isfinite(value): return None
    kind = mapping.get('spectral_kind','REDSHIFT')
    if kind=='REDSHIFT': z = value
    else:
        beta = (value*u.Unit(mapping.get('spectral_unit') or 'km/s')).to_value(u.km/u.s)/C_KMS
        if kind=='OPTICAL': z = beta
        elif kind=='RADIO': z = beta/(1-beta) if beta<1 else float('nan')
        elif kind=='RELATIVISTIC': z = math.sqrt((1+beta)/(1-beta))-1 if abs(beta)<1 else float('nan')
        else: raise ValueError('Unknown spectral convention.')
    return z if math.isfinite(z) and z>-1 else None


def spectral_value(redshift, mapping):
    """Inverse of the catalogue velocity/redshift conventions, in mapped units."""
    z=float(redshift)
    if not math.isfinite(z) or z<=-1: raise ValueError('Invalid spectral range.')
    kind=mapping.get('spectral_kind','REDSHIFT')
    if kind=='REDSHIFT': return z
    if kind=='OPTICAL': beta=z
    elif kind=='RADIO': beta=z/(1+z)
    elif kind=='RELATIVISTIC': beta=((1+z)**2-1)/((1+z)**2+1)
    else: raise ValueError('Unknown spectral convention.')
    return float((beta*C_KMS*u.km/u.s).to_value(u.Unit(mapping.get('spectral_unit') or 'km/s')))


def resolve_region_rules(rules, mapping, field):
    resolved=[]
    for original in rules:
        rule=dict(original)
        signature=json.dumps([rule.get(k,'') for k in ('column','op','value','upper','unit')])
        if rule.get('region_range') and rule.get('auto_values')==signature and field.get('redshift_range'):
            mapped=dict(mapping)
            mapped['spectral_unit']=mapped.get('spectral_unit') or rule.get('unit') or 'km/s'
            limits=sorted(spectral_value(z,mapped) for z in field['redshift_range'])
            rule.update(value=format(limits[0],'.15g'),upper=format(limits[1],'.15g'))
        resolved.append(rule)
    return resolved


def column_description(text):
    """Readable compact label, retaining missing-value and note flags separately."""
    text=str(text or '').strip()
    missing=bool(re.match(r'^\*?\?\s*',text))
    note=bool(re.match(r'^\*|^\^?\{?\(n\)\}?',text))
    clean=re.sub(r'^(?:\*?\?\s*|\*\s*|\^?\{?\(n\)\}?\s*)+', '',text)
    return clean,missing,note


def object_label(common, identity, prefix='', fallback=''):
    def present(value):
        return '' if value is None else str(value).strip()
    common,identity,prefix=present(common),present(identity),present(prefix)
    if common: return common
    if identity: return (prefix+' '+identity).strip() if prefix else identity
    return fallback


def mapped_rows(table, mapping, provider, result_id):
    for role in ('ra','dec'):
        if mapping.get(role) not in table.colnames: raise ValueError('Confirm the '+role+' output column before marker import.')
    mapped=[r for r in ('ra','dec','name','id','prefix') if mapping.get(r)]
    for role in mapped:
        if mapping[role] not in table.colnames: raise ValueError('Confirm the '+role+' output column before marker import.')
    if any(table[mapping[r]].ndim!=1 for r in mapped):
        raise ValueError('Marker coordinates and naming values must be scalar columns.')
    lon = np.ma.asarray(table[mapping['ra']],dtype=float).filled(np.nan)
    lat = np.ma.asarray(table[mapping['dec']],dtype=float).filled(np.nan)
    lon = (lon*u.Unit(mapping.get('ra_unit') or table[mapping['ra']].unit or 'deg')).to_value(u.deg)
    lat = (lat*u.Unit(mapping.get('dec_unit') or table[mapping['dec']].unit or 'deg')).to_value(u.deg)
    valid = np.isfinite(lon)&np.isfinite(lat)&(np.abs(lat)<=90)
    ra = np.full(len(table),np.nan); dec = ra.copy()
    if valid.any():
        sky = SkyCoord(lon[valid]*u.deg,lat[valid]*u.deg,frame=mapping.get('sky_frame','icrs').lower()).icrs
        ra[valid]=sky.ra.deg; dec[valid]=sky.dec.deg
    def get(i,role):
        name=mapping.get(role)
        return scalar(table[name][i]) if name in table.colnames else None
    mapping=dict(mapping)
    if not mapping.get('spectral_unit') and mapping.get('spectral') in table.colnames:
        mapping['spectral_unit']=str(table[mapping['spectral']].unit or 'km/s')
    rows=[]
    for i in range(len(table)):
        brightness=get(i,'brightness')
        if brightness is not None:
            try: brightness=float(brightness)
            except (ValueError,TypeError): brightness=None
        if brightness is not None and not math.isfinite(brightness): brightness=None
        identity=get(i,'id')
        name=get(i,'name')
        prefix=get(i,'prefix')
        aliases=str(get(i,'aliases') or '')
        if mapping.get('id')=='PGC' and identity is not None and not prefix:
            prefix='PGC' if not re.match(r'^PGC\s*\d',str(identity),re.I) else None
        qualified_id=object_label(None,identity,prefix,'')
        if qualified_id and qualified_id!=str(name or '') and qualified_id not in aliases.split(' | '):
            aliases=(aliases+' | ' if aliases else '')+qualified_id
        brightness_key=mapping.get('brightness_key','')
        if brightness is not None and mapping.get('brightness_kind')=='FLUX' and mapping.get('brightness') in table.colnames:
            unit=table[mapping['brightness']].unit
            if unit:
                quantity=(brightness*unit).si
                brightness=float(quantity.value); brightness_key+=' | '+str(quantity.unit)
        label=object_label(name,identity,prefix,'Row '+str(i+1))
        catalogue_id=qualified_id or (str(name).strip() if name is not None else '') or str(i)
        rows.append(dict(provider=provider,name=str(label),
            ra=float(ra[i]) if valid[i] else None,dec=float(dec[i]) if valid[i] else None,
            redshift=spectral_redshift(get(i,'spectral'),mapping),object_type=str(get(i,'type') or ''),
            aliases=aliases,row_index=i,row_key=result_id+':'+str(i),
            catalogue_id=catalogue_id,brightness=brightness,
            brightness_key=brightness_key,brightness_kind=mapping.get('brightness_kind','MAGNITUDE')))
    if provider=='NED/SIMBAD' and 'provider' in table.colnames:
        for row in rows: row['provider']=str(table['provider'][row['row_index']])
    return rows


def suppress(rows, angular=5., speed=20., prefixes='Messier,M,NGC,IC,UGC,PGC', *, major_only=False, preferred=False):
    if not math.isfinite(angular) or angular<=0 or not math.isfinite(speed) or speed<0:
        raise ValueError('Invalid nearby-object thresholds.')
    if not rows: return {}
    names=[p.strip() for p in prefixes.split(',') if p.strip()]
    pattern=re.compile(r'(?:^|[|;,\s])(?:'+'|'.join(re.escape(p) for p in names)+r')\s*\d',re.I) if names else None
    major=lambda r:bool(pattern and pattern.search(r['name']+' '+r.get('aliases','')))
    if preferred:
        # A reproducible random tie break prevents repeated previews/HTML exports
        # from changing which marker represents the same cached catalogue rows.
        ordered=sorted(range(len(rows)),key=lambda i:(not major(rows[i]),rows[i].get('redshift') is None,
            hashlib.sha256(rows[i]['row_key'].encode('utf-8')).digest()))
    else:
        ordered=sorted(range(len(rows)),key=lambda i:(not major(rows[i]),rows[i].get('catalogue_id',''),rows[i]['row_key']))
    slots=defaultdict(list)
    for position,index in enumerate(ordered):
        row=rows[index]
        if not preferred and row.get('brightness_key'):
            slots[(major(row),row['brightness_key'],row.get('brightness_kind'))].append(position)
    for positions in slots.values():
        def key(i):
            r=rows[i]; v=r.get('brightness')
            return (v is None,0 if v is None else (v if r.get('brightness_kind')=='MAGNITUDE' else -v),r.get('catalogue_id',''),r['row_key'])
        indices=sorted((ordered[p] for p in positions),key=key)
        for p,i in zip(positions,indices): ordered[p]=i
    vectors=np.array([[math.cos(math.radians(r['dec']))*math.cos(math.radians(r['ra'])),
                       math.cos(math.radians(r['dec']))*math.sin(math.radians(r['ra'])),
                       math.sin(math.radians(r['dec']))] for r in rows])
    tree=cKDTree(vectors); chord=2*math.sin(math.radians(angular/3600)/2)
    hidden={}; retained=set()
    for index in ordered:
        row=rows[index]
        if major_only and not major(row): continue
        if row['row_key'] in hidden: continue
        retained.add(index)
        for neighbour in tree.query_ball_point(vectors[index],chord+1e-14):
            other=rows[neighbour]
            if major_only and major(other): continue
            if neighbour==index or neighbour in retained or other['row_key'] in hidden: continue
            a,b=row.get('redshift'),other.get('redshift')
            if a is not None and b is not None and C_KMS*abs(a-b)>speed+1e-9: continue
            separation=math.degrees(2*math.asin(min(1.,np.linalg.norm(vectors[index]-vectors[neighbour])/2)))*3600
            hidden[other['row_key']]=dict(representative=row['row_key'],name=row['name'],separation=separation,
                reason='Sky proximity only (unknown velocity)' if a is None or b is None else 'Sky and measured velocity proximity')
    return hidden


def sorted_indices(table,indices,column='',descending=False):
    """Stable offline preview sorting, with missing values last in either order."""
    indices=np.asarray(indices,dtype=np.int64)
    if not column: return indices.tolist()
    if column not in table.colnames: raise ValueError('Sort column was not retrieved.')
    values=table[column][indices]
    if values.ndim!=1: raise ValueError('Choose a scalar column for sorting.')
    known=~np.ma.getmaskarray(values)
    data=np.asarray(values)
    if np.issubdtype(data.dtype,np.number): known &= np.isfinite(data)
    actual=data[known]
    if actual.dtype.kind=='O': actual=np.asarray([str(scalar(v)) for v in actual])
    if descending:
        order=len(actual)-1-np.argsort(actual[::-1],kind='stable')[::-1]
    else: order=np.argsort(actual,kind='stable')
    return np.concatenate((indices[known][order],indices[~known])).tolist()


def column_pages(widths, budget, maximum=6):
    """Partition ordered columns into contiguous pages that fit their headings."""
    pages=[]; start=0; used=0
    for index,width in enumerate(widths):
        if index>start and (index-start>=maximum or used+width>budget):
            pages.append((start,index)); start=index; used=0
        used+=width
    pages.append((start,len(widths)))
    return pages


def preview(table, indices, display, page=0, size=8, detail=None):
    names=[n for n in display if n in table.colnames]
    page=max(0,min(int(page),max(0,(len(indices)-1)//size)))
    result=dict(page=page,pages=max(1,math.ceil(len(indices)/size)),columns=names,
        rows=[dict(index=int(i),number=page*size+offset+1,values=[scalar(table[n][i]) for n in names])
              for offset,i in enumerate(indices[page*size:(page+1)*size])])
    if detail is not None and 0<=detail<len(table):
        result['detail']={n:scalar(table[n][detail]) for n in table.colnames}
    return result

