"""Observe the real Qt preview, then leave it open for Blender checks."""
import os
from pathlib import Path
import runpy
import sys
import types

package = types.ModuleType('viewer')
package.__path__ = [str(Path(__file__).resolve().parents[1]/'FRELLED 6/viewer')]
sys.modules['viewer'] = package
sys.modules['viewer.worker_bootstrap'] = sys.modules['worker_bootstrap']
from PySide6 import QtCore
from viewer import spectrum_plot_window

original = spectrum_plot_window.SpectrumWindow.show
out = Path(os.environ['FRELLED_FEEDBACK_OUT'])


def show(window):
    original(window)
    def capture():
        window.canvas.draw()
        assert window.grab().save(str(out/'spectrum-window.png'))
        (out/'plot-visible.txt').write_text('visible')
    QtCore.QTimer.singleShot(700, capture)
    QtCore.QTimer.singleShot(60000, window.close)


spectrum_plot_window.SpectrumWindow.show = show
runpy.run_module('viewer.spectrum_job', run_name='__main__')
