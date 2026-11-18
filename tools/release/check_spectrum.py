"""Observe the real installed spectrum job without requiring tester clicks."""
import argparse
import json
from pathlib import Path
import sys
import traceback
import types

parser = argparse.ArgumentParser(add_help=False)
parser.add_argument('--installation', type=Path, required=True)
parser.add_argument('--job', type=Path, required=True)
args, remainder = parser.parse_known_args()
package = types.ModuleType('viewer'); package.__path__ = [str(args.installation / 'viewer')]
sys.modules['viewer'] = package
sys.modules['viewer.worker_bootstrap'] = sys.modules['worker_bootstrap']
from PySide6 import QtCore, QtWidgets
from viewer import spectrum_plot_window as window_module
original = window_module.SpectrumWindow.__init__


def observed(self, entries, directory):
    original(self, entries, directory)
    def inspect():
        try:
            import numpy as np
            from viewer.spectrum_plot import save_figure
            expected = np.array(json.loads((args.job / 'expected-spectrum.json').read_text()))
            assert len(entries) == 1
            np.testing.assert_allclose(entries[0].result.extracted, expected, rtol=2e-6, atol=2e-6)
            assert QtCore.qVersion() == '6.9.3'
            backend = QtWidgets.QApplication.instance().platformName()
            assert backend == ('windows' if sys.platform == 'win32' else 'xcb'), backend
            assert self.isVisible() and 'bpy' not in sys.modules
            self.canvas.draw()
            save_figure(self.canvas.figure, args.job / 'spectrum.png')
            assert self.grab().save(str(args.job / 'spectrum-window.png'))
            result = dict(passed=True, qt=QtCore.qVersion(), backend=backend,
                          max_absolute_error=float(np.max(np.abs(entries[0].result.extracted - expected))),
                          module=str(window_module.__file__), isolated=bool(sys.flags.isolated))
        except Exception:
            result = dict(passed=False, error=traceback.format_exc())
        temporary = args.job / 'spectrum.tmp'
        temporary.write_text(json.dumps(result, indent=2), encoding='utf-8')
        temporary.replace(args.job / 'spectrum.json')
        # The controller deliberately cancels this owned, visible Qt worker.
    QtCore.QTimer.singleShot(1200, inspect)
    QtCore.QTimer.singleShot(45000, self.close)


window_module.SpectrumWindow.__init__ = observed
from viewer import spectrum_job
sys.argv = [str(Path(__file__)), *remainder]
raise SystemExit(spectrum_job.main())
