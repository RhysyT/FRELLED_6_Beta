"""Earlier M33 navigation checks, rebased to preserve their original evidence."""
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
source = ROOT/'tools/check_navigation.py'
text = source.read_text().replace("OUT=ROOT/'work/viewer-checks/navigation'",
                                  "OUT=ROOT/'work/stage10b/navigation-2026-10-13/m33-regression'")
# The old timeline-only fixture omitted geometry and shape. New cursor locking
# uses the cube shape as well as its original slice indices.
text = text.replace("dict(indices={'XY':[0,20,40,79]}",
                    "dict(shape=[80,270,300],indices={'XY':[0,20,40,79]}")
exec(compile(text,str(source),'exec'),{'__file__':str(source),'__name__':'__main__'})
