"""Static analysis only: never imports or executes legacy scripts."""
import ast
import collections
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parent.parent
export = root / 'inventory' / 'exports'
manifest = json.loads((export / 'manifest.json').read_text(encoding='utf-8'))
internal = {t['name'] for t in manifest['texts']}
records = []
sources = list(export.glob('*.py')) + list((root / 'FRELLED_v5.0.2_reference').rglob('*.py')) + list((root / 'inventory' / 'prototypes').rglob('*.py'))
for path in sorted(sources):
    source = path.read_text(encoding='utf-8-sig')
    row = dict(file=str(path.relative_to(root)), lines=len(source.splitlines()),
               imports=[], text_references=[], classes=[], functions=[], operations=[])
    try:
        tree = ast.parse(source)
    except SyntaxError as error:
        row['syntax_error'] = str(error)
        records.append(row)
        continue
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            row['imports'].extend(dict(module=a.name, line=node.lineno) for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            row['imports'].append(dict(module=node.module or '', line=node.lineno))
        elif isinstance(node, ast.Str) and node.s in internal:
            row['text_references'].append(dict(target=node.s, line=node.lineno))
        elif isinstance(node, ast.ClassDef):
            details = dict(name=node.name, line=node.lineno)
            for statement in node.body:
                if isinstance(statement, ast.Assign) and isinstance(statement.value, ast.Str):
                    for target in statement.targets:
                        if isinstance(target, ast.Name) and target.id in ('bl_idname', 'bl_label'):
                            details[target.id] = statement.value.s
            row['classes'].append(details)
        elif isinstance(node, ast.FunctionDef):
            row['functions'].append(dict(name=node.name, line=node.lineno))
    for i, line in enumerate(source.splitlines(), 1):
        if not line.lstrip().startswith('#') and any(s in line for s in
                ['subprocess.', 'os.system(', 'os.chdir(', 'handlers.', 'urlopen(', 'requests.', 'urllib.', 'webbrowser.']):
            row['operations'].append(dict(line=i, text=line.strip()))
    records.append(row)
with (root / 'inventory' / 'static-analysis.json').open('w', encoding='utf-8') as handle:
    json.dump(records, handle, indent=2)
with (root / 'inventory' / 'UI_INDEX.md').open('w', encoding='utf-8') as handle:
    handle.write('# UI and operator inventory\n\nStatic declarations, including help and developer controls; not a claim that all are reachable or working.\n\n| File | Class | Label | Operator ID | Line |\n|---|---|---|---|---:|\n')
    for row in records:
        for cls in row['classes']:
            handle.write('| {} | {} | {} | {} | {} |\n'.format(Path(row['file']).name, cls['name'], cls.get('bl_label',''), cls.get('bl_idname',''), cls['line']))
with (root / 'inventory' / 'SCRIPT_INDEX.md').open('w', encoding='utf-8') as handle:
    handle.write('# Exported text index\n\nVerbatim UTF-8 exports; no application scripts executed. References are static candidates, not a runtime call graph.\n\n| Text | Lines | Auto-run flag | Internal references/imports |\n|---|---:|---|---|\n')
    by_name = {Path(r['file']).name:r for r in records if r['file'].startswith('inventory')}
    for text in sorted(manifest['texts'], key=lambda t:t['name']):
        row = by_name.get(text['name'], {})
        refs = {r['target'] for r in row.get('text_references', [])}
        refs.update(i['module']+'.py' for i in row.get('imports', []) if i['module']+'.py' in internal)
        handle.write('| [{}](exports/{}) | {} | {} | {} |\n'.format(text['name'], text['export'], text['lines'], text['use_module'], ', '.join(sorted(refs))))
print('Files:', len(records), 'lines:', sum(r['lines'] for r in records))
print('Parse errors:', [(r['file'], r['syntax_error']) for r in records if 'syntax_error' in r])
print('Auto-run:', [t['name'] for t in manifest['texts'] if t['use_module']])
print('Scenes:', [(s['name'], s['objects'], list(s['properties'])) for s in manifest['scenes']])
mods = collections.defaultdict(set)
for r in records:
    for i in r['imports']:
        if i['module']+'.py' not in internal:
            mods[i['module']].add(Path(r['file']).name)
print('Non-internal imports:', json.dumps({k: sorted(v) for k,v in mods.items()}, sort_keys=True))
assert all(hashlib.sha256((export / t['export']).read_bytes()).hexdigest() == t['sha256'] for t in manifest['texts'])
print('Verified all exported text hashes.')
