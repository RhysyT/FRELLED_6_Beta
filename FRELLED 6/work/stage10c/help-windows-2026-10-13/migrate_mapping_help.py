"""Preserve the existing mapping help verbatim in an editable Markdown file."""
from pathlib import Path
import ast
ROOT = Path(__file__).resolve().parents[3]
source = ROOT/'viewer/mapping.py'
text = source.read_text(encoding='utf-8')
tree = ast.parse(text)
panel = next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name == 'FRELLED_PT_mapping_help')
loop = next(n for n in ast.walk(panel) if isinstance(n,ast.For))
paragraphs = ast.literal_eval(loop.iter)
sections = [('Scientific maps and appearance',range(2,6)), ('Renzograms',range(6,8)),
            ('Isosurfaces and segmentation maps',range(8,10)), ('Region axes',range(10,12)),
            ('Survey images',[12]), ('Scaling and mesh limits',range(13,15))]
body = '# Region mapping help\n\n'+'\n\n'.join(paragraphs[:2])+'\n'
for heading,indices in sections:
    body += '\n## '+heading+'\n\n'+'\n\n'.join(paragraphs[i] for i in indices)+'\n'
destination = ROOT/'docs/help/analysis-mapping.md'
assert not destination.exists(), 'Do not overwrite edited help'
destination.write_text(body,encoding='utf-8')
lines = text.splitlines(keepends=True)
del lines[panel.lineno-1:panel.end_lineno]
text = ''.join(lines).replace('FRELLED_PT_mapping_help, FRELLED_PT_mapping)', 'FRELLED_PT_mapping)')
source.write_text(text,encoding='utf-8')
print('Preserved all 15 mapping help paragraphs in Markdown')
