import sys,time
from pathlib import Path
sys.path.insert(0, 'C:\\Users\\rhysy\\Documents\\Codex\\FRELLED 6\\FRELLED 6\\viewer')
from process_tree import ProcessTree
tree=ProcessTree(1)
process=tree.start([sys.executable, 'C:\\Users\\rhysy\\Documents\\Codex\\FRELLED 6\\FRELLED 6\\work\\viewer-checks\\colour-2d\\containment\\waiting-child.py'],None)
Path('C:\\Users\\rhysy\\Documents\\Codex\\FRELLED 6\\FRELLED 6\\work\\viewer-checks\\colour-2d\\containment\\child-pid.txt').write_text(str(process.pid))
time.sleep(30)
