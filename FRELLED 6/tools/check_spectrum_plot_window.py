"""Exercise the real Graphical worker/event loop, optionally on the Windows desktop."""
import argparse
import json
import os
from pathlib import Path
import sys
import types
from unittest.mock import patch
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--desktop', action='store_true')
args = parser.parse_args()
if not args.desktop:
    os.environ['QT_QPA_PLATFORM'] = 'offscreen'
else:
    os.environ.pop('QT_QPA_PLATFORM', None)
package = types.ModuleType('viewer')
package.__path__ = [str(ROOT/'viewer')]
sys.modules['viewer'] = package
from PySide6 import QtCore, QtWidgets
from viewer.spectrum_plot_window import SpectrumWindow
from viewer.spectrum_worker import main

output = ROOT/'work/spectral-plotting'/('desktop-' if args.desktop else 'event-loop-')
output = output.with_name(output.name+uuid4().hex[:10])
checks, errors = [], []
original_show = SpectrumWindow.show


def show_and_check(window):
    original_show(window)
    index = 0

    def visit():
        nonlocal index
        try:
            window.regions.setCurrentIndex(index)
            assert window.axes.get_title() == window.entries[index].name
            assert window.canvas.isVisible()
            assert window.windowHandle().isExposed()
            checks.append(window.entries[index].name)
            window.canvas.draw()
            if index == 1:
                window.grab().save(str(output/'window.png'))
                data = window.entries[index].result.residual.copy()
                window.sexagesimal.click()
                assert '°' in window.canvas.figure.texts[0].get_text()
                assert (window.entries[index].result.residual == data).all()
                window.canvas.draw()
                window.grab().save(str(output/'window-decimal.png'))
                window.sexagesimal.click()
            index += 1
            if index < len(window.entries):
                QtCore.QTimer.singleShot(350, visit)
            else:
                window.close()
        except Exception as exc:
            errors.append(str(exc))
            window.close()

    QtCore.QTimer.singleShot(700, visit)


sys.argv = ['spectrum_worker', '--request', str(ROOT/'work/spectral-plotting/examples/request.json'),
            '--output', str(output), '--plot-mode', 'graphical', '--save-mode', 'quick']
with patch.object(SpectrumWindow, 'show', show_and_check):
    code = main()
assert not errors, errors
assert code == 1, code  # Intentionally rejected M33 input.
assert len(checks) == 5, checks
status = json.loads((output/'plot-preview-status.json').read_text())
assert status['status'] == 'closed', status
assert not list(output.rglob('*logspec*')) and not list(output.rglob('diagnostics.npz'))
(output/'window-checks.json').write_text(json.dumps(dict(checked=checks,
    desktop=args.desktop, preview=status, quick_no_spectra=True), indent=2))
print(f'Graphical worker: five region selections, event loop, Quick output and clean closure passed. {output}')
