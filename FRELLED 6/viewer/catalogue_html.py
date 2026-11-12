"""Generate a portable HTML snapshot of the same catalogue selection."""
import base64
import csv
from html import escape
import json
from pathlib import Path
import re
from . import catalogue_results as results, catalogue_services as services, catalogue_display


def snapshot(directory, table, manifest, view, display, display_settings=None):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    matched = view['matched']
    visible = view.get('table_visible', matched)
    results.save_table(table[visible], directory / 'filtered.vot')
    with (directory / 'filtered.csv').open('w', newline='', encoding='utf-8') as stream:
        writer = csv.writer(stream)
        writer.writerow(table.colnames)
        for row in table[visible]:
            writer.writerow([results.scalar(row[n]) for n in table.colnames])

    def browser_value(value):
        value = results.scalar(value)
        if isinstance(value, list):
            return [browser_value(v) for v in value]
        if isinstance(value, dict):
            return {k: browser_value(v) for k, v in value.items()}
        if isinstance(value, int) and abs(value) > 2**53:
            return str(value)
        return value

    effective = dict(manifest, mapping=view.get('settings', {}).get('mapping', manifest.get('mapping', {})))
    source=manifest.get('source')
    presentation, converted=catalogue_display.prepare(table,effective.get('mapping',{}),visible,
        display_settings,source[0] if source else None)
    payload = dict(columns=results.columns(table), display=display,
                   presentation=presentation,
                   rows=[dict(index=int(i), values=[browser_value(table[n][i]) for n in table.colnames],
                              url=services.object_url(effective, table[i]),converted=conversion) for i,conversion in zip(visible,converted)])
    encoded = json.dumps(payload, ensure_ascii=False, allow_nan=False).replace('<', '\\u003c').replace('&', '\\u0026')
    definitions = ''.join(
        '<tr><td><label><input type="checkbox" class="column" value="'+str(i)+'">'+escape(c['name'])+
        '</label></td><td>'+escape(c['unit'])+'</td><td>'+escape(results.column_description(c['description'])[0])+'</td></tr>'
        for i, c in enumerate(results.columns(table)))
    provenance = escape(json.dumps({k: manifest.get(k) for k in
        ('provider', 'table', 'field', 'mapping', 'remote_conditions', 'source', 'completed_utc', 'simbad_root', 'vizier_root', 'protocol', 'retrieval_note')
        if k!='simbad_root' or manifest.get(k)}, indent=2))
    links = list(manifest.get('links', []))
    if manifest.get('provider') == 'VIZIER' and manifest.get('table'):
        links.append(dict(url=services.catalogue_url('VIZIER', manifest['table'],vizier_root=manifest.get('vizier_root')), label='Open original VizieR table'))
    links = ' · '.join('<a href="'+escape(link['url'], quote=True)+'" rel="noopener noreferrer" target="_blank">'+escape(link['label'])+'</a>' for link in links)
    original = directory / '../../table.vot'
    if not original.is_file():
        original = directory / 'original.vot'
        results.save_table(table, original)
    downloads = {name: base64.b64encode(path.read_bytes()).decode('ascii') for name, path in
                 [('filtered.csv', directory/'filtered.csv'), ('filtered.vot', directory/'filtered.vot'), ('original.vot', original)]}
    replacements = {'__COUNTS__': f'{len(table)} downloaded · {len(visible)} matched table rows',
        '__LINKS__': links, '__DEFINITIONS__': definitions, '__ADQL__': escape(manifest.get('adql', '')),
        '__PROVENANCE__': provenance, '__FILTERS__': escape(json.dumps(view.get('settings', {}), indent=2)),
        '__PAYLOAD__': encoded, '__DOWNLOADS__': json.dumps(downloads),
        '__DISPLAY_SCRIPT__':Path(__file__).with_name('catalogue_display.js').read_text(encoding='utf-8')}
    body = Path(__file__).with_suffix('.html').read_text(encoding='utf-8')
    body = re.sub('|'.join(map(re.escape, replacements)), lambda m: replacements[m.group()], body)
    target = directory/'results.html'
    target.write_text(body, encoding='utf-8')
    return str(target)
