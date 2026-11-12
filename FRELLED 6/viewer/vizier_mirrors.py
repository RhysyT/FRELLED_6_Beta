"""Bounded VizieR ASU backups for the structured catalogue builder, without bpy.

The mirrors do not supply TAP. Never translate arbitrary ADQL or accept a
truncated field as a complete filtered result. Apply the builder's condition
tree locally only after the complete candidate field fits both budgets.
"""
from pathlib import Path
from urllib.parse import urlencode
from urllib.error import HTTPError
import xml.etree.ElementTree as ET

import numpy as np
from astropy import units as u
from astropy.coordinates import Angle, SkyCoord
from astropy.table import MaskedColumn
from . import catalogue_results as results, query_transport as transport

ROOTS = ('https://vizier.cds.unistra.fr', 'https://vizier.cfa.harvard.edu',
         'https://vizier.idia.ac.za')
KEYS = ('catalogue_cds', 'catalogue_harvard', 'catalogue_idia')
LABELS = ('CDS catalogues', 'Harvard mirror', 'South African mirror')
TAP = 'https://tapvizier.cds.unistra.fr/TAPVizieR/tap'


def local_name(node):
    return node.tag.split('}')[-1]


def document(body):
    root = ET.fromstring(body)
    if local_name(root) != 'VOTABLE':
        raise ValueError('VizieR did not return a catalogue response.')
    for info in root.iter():
        if local_name(info) != 'INFO': continue
        name = info.get('name', '').lower()
        value = info.get('value', '')
        message = value+' '+(info.text or '')
        if name == 'error' or (name == 'query_status' and value.upper() in ('ERROR', 'OVERFLOW')):
            raise ValueError('Incomplete VizieR response: '+message)
        if name == 'warning' and any(w in message.lower() for w in ('truncat', 'overflow', 'incomplete')):
            raise ValueError('Incomplete VizieR response: '+message)
    return root


def normalize(table, xml_table):
    """Match TAP's numeric-degree sky columns, including empty/masked columns."""
    for field in xml_table:
        name = field.get('name')
        kind = field.get('xtype')
        if local_name(field) != 'FIELD' or kind not in ('hms', 'dms') or name not in table.colnames:
            continue
        column = table[name]
        values = [results.scalar(v) for v in column]
        missing = [v is None or not str(v).strip() for v in values]
        degrees = [0. if null else Angle(str(v), unit=u.hourangle if kind == 'hms' else u.deg).degree
                   for v, null in zip(values, missing)]
        meta = {k: value for k, value in column.meta.items() if k not in ('xtype', '_votable_string_dtype')}
        description = (column.description or '').replace('(hours)', '(degrees)')
        table.replace_column(name, MaskedColumn(degrees, name=name, dtype=float, mask=missing,
            unit='deg', description=description, meta=meta))
    return table


class Client:
    def __init__(self, sources=None, status=None):
        self.sources = sources if sources is not None else {key: True for key in KEYS}
        self.status = status
        self.failed = set()
        self.root = ROOTS[0]
        self.protocol = 'TAP'
        self.tap_available = False

    def say(self, message):
        if self.status: self.status(message)

    def run(self, tap, asu):
        failures = []
        for index, (key, root, label) in enumerate(zip(KEYS, ROOTS, LABELS)):
            if not self.sources.get(key, True) or key in self.failed: continue
            self.say('Using VizieR '+label+'...')
            try:
                if index == 0:
                    if not self.tap_available:
                        body = transport.request(TAP+'/availability', timeout=4, attempts=1, max_body=65536)[0]
                        xml = ET.fromstring(body)
                        if not any(local_name(n) == 'available' and (n.text or '').strip().lower() == 'true' for n in xml.iter()):
                            raise ConnectionError('TAP reports unavailable')
                        self.tap_available = True
                    answer = tap()
                else:
                    answer = asu(root)
            except Exception as exc:
                cause = exc.__cause__ or exc
                if not (transport.transient(cause) or isinstance(cause, (ET.ParseError, ConnectionError)) or
                        isinstance(cause, HTTPError) and cause.code == 404):
                    raise
                self.failed.add(key)
                failures.append(label+': '+transport.describe(cause))
                self.say('VizieR '+label+' unavailable. Trying the next enabled source...')
            else:
                self.root = root
                self.protocol = 'TAP' if index == 0 else 'ASU'
                return answer
        raise ValueError('No enabled VizieR source is available. '+
            (' '.join(failures) if failures else 'Enable a catalogue source in "Survey mirrors".'))

    def request(self, root, params, byte_limit):
        body = transport.request(root+'/viz-bin/votable?'+urlencode(params),
            timeout=20, attempts=1, max_body=byte_limit, status=self.status)[0]
        return body, document(body)

    def discover(self, directory, search, table_name, tap):
        def asu(root):
            params = {'-out.max': 0, '-out': '**', '-meta.all': 1, '-meta.max': 201}
            if table_name: params['-source'] = table_name
            elif search.strip(): params['-words'] = search.strip()
            else: raise ValueError('Enter a catalogue name or search term for the VizieR mirrors.')
            body, xml = self.request(root, params, 8*1024*1024)
            tables = [n for n in xml.iter() if local_name(n) == 'TABLE']
            if not table_name:
                return dict(tables=[dict(name=n.get('name', ''), description=next(
                    (c.text or '' for c in n if local_name(c) == 'DESCRIPTION'), '')) for n in tables[:200]], more=len(tables)>200)
            matches = [n for n in tables if n.get('name') == table_name]
            if len(matches) != 1 or len(tables) != 1: raise ValueError('No exact table found. Check the VizieR table name.')
            path = Path(directory)/'metadata.vot'
            path.write_bytes(body)
            table = normalize(results.load_table(path), matches[0])
            return dict(version=1, service='VIZIER', table=table_name, columns=results.columns(table),
                capabilities=dict(builder=True, expert_adql=False, joins=False, asynchronous=False),
                documentation=root+'/viz-bin/VizieR?'+urlencode({'-source': table_name}))
        return self.run(tap, asu)

    def fetch(self, spec, field, path, tap):
        def asu(root):
            if spec.get('expert'):
                raise ValueError('Expert ADQL requires the main CDS TAP service. The VizieR mirrors support the '
                    'catalogue query builder. Turn off "Expert ADQL" to use them.')
            mapping = spec['mapping']
            tree = spec.get('remote_conditions', dict(logic='ALL', children=[]))
            if any(rule.get('region_range') for rule in spec.get('rules', [])):
                tree = results.rule_tree(results.resolve_region_rules(spec['rules'], mapping, field), 'PRE')
            selected = set(spec.get('retrieve', [])) | results.dependencies(tree) | set(spec.get('local_dependencies', []))
            selected.update(mapping.get(role) for role in ('ra','dec','name','id','prefix','type','spectral','brightness','aliases') if mapping.get(role))
            columns = {c['name']: c for c in spec['columns']}
            if not selected or selected-set(columns): raise ValueError('Choose valid output columns and reload the column definitions.')
            params = {'-source': spec['table'], '-out': ','.join(c for c in columns if c in selected),
                      '-out.max': int(spec['row_limit'])+1}
            # Use the server's spatial index only for the catalogue's own sky
            # coordinates. Alternative user mappings require a bounded full read.
            ra = columns.get(mapping.get('ra'), {})
            dec = columns.get(mapping.get('dec'), {})
            degree_mapping = all(u.Unit(mapping.get(role+'_unit') or meta.get('unit') or 'deg') == u.deg
                                 for role, meta in (('ra', ra), ('dec', dec)))
            if ('pos.eq.ra' in ra.get('ucd', '') and 'pos.eq.dec' in dec.get('ucd', '') and
                    'meta.main' in ra.get('ucd', '') and 'meta.main' in dec.get('ucd', '') and degree_mapping and
                    mapping.get('sky_frame', 'icrs').lower() in ('icrs', 'fk5')):
                # ASU's numeric parser does not reliably accept scientific
                # notation for tiny radii. Decimal points also disambiguate RA.
                params.update({'-c': format(field['ra'], '.10f')+' '+format(field['dec'], '+.10f'),
                               '-c.eq': 'J2000', '-c.rd': format(field['radius'], '.12f')})
            body, xml = self.request(root, params, spec['byte_limit'])
            tables = [n for n in xml.iter() if local_name(n) == 'TABLE']
            if len(tables) != 1 or tables[0].get('name') != spec['table']:
                raise ValueError('The mirror did not return the exact requested VizieR table.')
            Path(path).write_bytes(body)
            table = normalize(results.load_table(path, spec['byte_limit']), tables[0])
            if len(table) > spec['row_limit']:
                raise ValueError('Mirror candidate field exceeded its row budget before filtering. Narrow the field or increase the budget.')
            missing = selected-set(table.colnames)
            if missing: raise ValueError('Mirror columns differ. Load columns again: '+', '.join(sorted(missing)))
            # Fail before caching if the complete field exceeds the budget. This
            # prevents local PRE filtering from hiding a truncated response.
            self.say('Filtering the complete VizieR mirror field...')
            mask = results.evaluate(table, tree)
            if mapping.get('ra') and mapping.get('dec'):
                rows = results.mapped_rows(table, mapping, 'VIZIER', 'candidate')
                centre = SkyCoord(field['ra']*u.deg, field['dec']*u.deg)
                inside = np.zeros(len(table), dtype=bool)
                valid = [r for r in rows if r['ra'] is not None and r['dec'] is not None]
                if valid:
                    sky = SkyCoord([r['ra'] for r in valid]*u.deg, [r['dec'] for r in valid]*u.deg)
                    inside[[r['row_index'] for r in valid]] = centre.separation(sky).deg <= field['radius']+1e-9
                mask &= inside
            table = table[mask][[c for c in columns if c in selected]]
            results.save_table(table, path)
            if Path(path).stat().st_size > spec['byte_limit']: raise ValueError('Catalogue exceeded its byte budget.')
            return table
        return self.run(tap, asu)
