"""Separate-process Qt window, imported only for Graphical mode."""
from dataclasses import replace
from pathlib import Path

from PySide6 import QtCore, QtGui, QtWidgets
from matplotlib import get_data_path
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg, NavigationToolbar2QT
from matplotlib.figure import Figure

from .spectrum_plot import draw_spectrum, intensity_scale, save_figure
from .spectrum_ages import product_name


class SpectrumWindow(QtWidgets.QMainWindow):
    def __init__(self, entries, directory):
        super().__init__()
        # Matplotlib already bundles this font. It also works on Qt's offscreen
        # platform, where Windows font discovery may be unavailable.
        font_path = Path(get_data_path())/'fonts/ttf/DejaVuSans.ttf'
        font_id = QtGui.QFontDatabase.addApplicationFont(str(font_path))
        families = QtGui.QFontDatabase.applicationFontFamilies(font_id)
        if families:
            self.setFont(QtGui.QFont(families[0], 9))
        self.entries, self.directory = entries, Path(directory)
        self.save_directories = [Path(entry.result.metadata.get('results_directory', directory)) for entry in entries]
        self.options = [replace(entry.options) for entry in entries]
        job = entries[0].result.metadata.get('job_label', '')
        self.setWindowTitle('FRELLED — Spectra'+(' — '+job if job else ''))
        self.resize(1120, 780)
        central = QtWidgets.QWidget()
        self.setCentralWidget(central)
        layout = QtWidgets.QVBoxLayout(central)
        row = QtWidgets.QHBoxLayout()
        row.addWidget(QtWidgets.QLabel('Region'))
        self.regions = QtWidgets.QComboBox()
        self.regions.addItems([entry.name for entry in entries])
        self.regions.setToolTip('Choose the region whose saved analysis is shown.')
        row.addWidget(self.regions, 1)
        self.save_button = QtWidgets.QPushButton('Save As…')
        row.addWidget(self.save_button)
        layout.addLayout(row)
        self.canvas = FigureCanvasQTAgg(Figure(figsize=(10, 6)))
        self.toolbar = NavigationToolbar2QT(self.canvas, self)
        # Both save affordances use the same destination/format workflow.
        for action in self.toolbar.actions():
            if action.text() == 'Save':
                action.triggered.disconnect()
                action.triggered.connect(self.save_as)
        layout.addWidget(self.toolbar)
        layout.addWidget(self.canvas, 1)
        row = QtWidgets.QHBoxLayout()
        self.toggles = {}
        for key, title in (('masks', 'Masks'), ('profile', 'Profile bounds'),
                           ('baseline', 'Baseline'), ('peak', 'Peak'), ('widths', 'Widths'),
                           ('title', 'Title'), ('legend', 'Legend'), ('description', 'Description')):
            box = QtWidgets.QCheckBox(title)
            box.setToolTip({'masks': 'Show dashed boundaries of intervals excluded from the baseline fit.',
                'profile': 'Show dotted boundaries of the measurement interval.',
                'baseline': 'Show the fitted baseline, or zero for a baseline-subtracted spectrum.',
                'peak': 'Show the emission peak or absorption minimum used for the widths.',
                'widths': 'Show 20% and 50% crossings. Circles maximise the width and crosses minimise it.',
                'title': 'Show the input comment, or the region name for a blank/default comment.',
                'legend': 'Show the key to the spectrum and measurement symbols.',
                'description': 'Show coordinates, total flux, S/N and maximised line properties below the plot.'}[key])
            self.toggles[key] = box
            row.addWidget(box)
            box.toggled.connect(self.controls_changed)
        row.addStretch()
        layout.addLayout(row)
        row = QtWidgets.QHBoxLayout()
        self.ymin_label = QtWidgets.QLabel('Y minimum')
        row.addWidget(self.ymin_label)
        self.ymin = QtWidgets.QLineEdit()
        row.addWidget(self.ymin)
        row.addWidget(QtWidgets.QLabel('Y maximum'))
        self.ymax = QtWidgets.QLineEdit()
        row.addWidget(self.ymax)
        self.apply_limits = QtWidgets.QPushButton('Apply Y limits')
        self.auto_limits = QtWidgets.QPushButton('Automatic Y limits')
        row.addWidget(self.apply_limits)
        row.addWidget(self.auto_limits)
        layout.addLayout(row)
        row = QtWidgets.QHBoxLayout()
        row.addWidget(QtWidgets.QLabel('Axes width/height'))
        self.aspect = QtWidgets.QDoubleSpinBox()
        self.aspect.setRange(.1, 10.)
        self.aspect.setDecimals(3)
        self.aspect.setSingleStep(.1)
        self.aspect.setToolTip('Physical width divided by height of the plotting area. Set 1 for square axes.')
        row.addWidget(self.aspect)
        self.automatic_aspect = QtWidgets.QCheckBox('Fit available space')
        self.automatic_aspect.setToolTip('Let the plotting area follow the window size.')
        row.addWidget(self.automatic_aspect)
        self.internal_ticks = QtWidgets.QCheckBox('Internal ticks')
        self.internal_ticks.setToolTip('Draw ticks inside the plotting area. When disabled, ticks point outwards.')
        row.addWidget(self.internal_ticks)
        self.toggles['internal_ticks'] = self.internal_ticks
        self.internal_ticks.toggled.connect(self.controls_changed)
        self.sexagesimal = QtWidgets.QCheckBox('Sexagesimal coordinates')
        self.sexagesimal.setToolTip('Show RA as hours and Dec as degrees, minutes and seconds. Disable for decimal degrees.')
        row.addWidget(self.sexagesimal)
        self.toggles['sexagesimal'] = self.sexagesimal
        self.sexagesimal.toggled.connect(self.controls_changed)
        row.addStretch()
        layout.addLayout(row)
        self.aspect.valueChanged.connect(self.aspect_changed)
        self.automatic_aspect.toggled.connect(self.aspect_changed)
        self.apply_limits.clicked.connect(self.set_limits)
        self.auto_limits.clicked.connect(self.clear_limits)
        self.regions.currentIndexChanged.connect(self.select_region)
        self.save_button.clicked.connect(self.save_as)
        self.select_region(0)

    def select_region(self, index):
        options = self.options[index]
        for key, box in self.toggles.items():
            with QtCore.QSignalBlocker(box):
                box.setChecked(getattr(options, key))
        with QtCore.QSignalBlocker(self.automatic_aspect), QtCore.QSignalBlocker(self.aspect):
            self.automatic_aspect.setChecked(options.aspect_ratio is None)
            self.aspect.setValue(options.aspect_ratio or 1.)
            self.aspect.setEnabled(options.aspect_ratio is not None)
        self.redraw()

    def redraw(self):
        index = self.regions.currentIndex()
        self.axes, self.groups = draw_spectrum(self.canvas.figure, self.entries[index], self.options[index])
        self.scale, unit = intensity_scale(self.entries[index].result)
        self.ymin_label.setText(f'Y minimum [{unit}]')
        self.axes.callbacks.connect('ylim_changed', self.update_limit_fields)
        self.update_limit_fields()
        self.toolbar.update()
        self.canvas.draw_idle()
        entry = self.entries[index]
        request = entry.result.metadata.get('request', {})
        detail = f'{entry.name} | {request.get("weighting", "").capitalize()} | Width {request.get("widths", "")} | {request.get("convention", "")} | Baseline {request.get("baseline_degree", "off") if request.get("baseline_enabled") else "off"}'
        self.statusBar().showMessage(detail)

    def controls_changed(self):
        options = self.options[self.regions.currentIndex()]
        for key, box in self.toggles.items():
            setattr(options, key, box.isChecked())
        # Preserve the current zoom/pan when toggling annotations.
        limits = self.axes.get_xlim(), self.axes.get_ylim()
        self.redraw()
        self.axes.set_xlim(limits[0])
        self.axes.set_ylim(limits[1])

    def update_limit_fields(self, axes=None):
        low, high = self.axes.get_ylim()
        self.ymin.setText(format(low, '.10g'))
        self.ymax.setText(format(high, '.10g'))

    def aspect_changed(self):
        options = self.options[self.regions.currentIndex()]
        options.aspect_ratio = None if self.automatic_aspect.isChecked() else self.aspect.value()
        self.aspect.setEnabled(options.aspect_ratio is not None)
        limits = self.axes.get_xlim(), self.axes.get_ylim()
        self.redraw()
        self.axes.set_xlim(limits[0])
        self.axes.set_ylim(limits[1])

    def set_limits(self):
        index = self.regions.currentIndex()
        try:
            options = replace(self.options[index], ylim=(float(self.ymin.text())/self.scale,
                                                         float(self.ymax.text())/self.scale))
        except ValueError as exc:
            QtWidgets.QMessageBox.warning(self, 'Y limits', str(exc))
            return
        self.options[index] = options
        self.redraw()

    def clear_limits(self):
        self.options[self.regions.currentIndex()].ylim = None
        self.select_region(self.regions.currentIndex())

    def save_as(self):
        index = self.regions.currentIndex()
        try:
            name = product_name(self.entries[index].name)
        except ValueError:
            name = 'Spectrum'
        filters = {'PNG (*.png)': '.png', 'Postscript (*.ps)': '.ps',
                   'PDF (*.pdf)': '.pdf', 'SVG (*.svg)': '.svg'}
        filename, selected = QtWidgets.QFileDialog.getSaveFileName(self, 'Save spectrum',
            str(self.save_directories[index]/(name+'.png')), ';;'.join(filters),
            options=QtWidgets.QFileDialog.Option.DontConfirmOverwrite)
        if not filename:
            return
        path = Path(filename).with_suffix(filters[selected])
        overwrite = path.exists()
        if overwrite and QtWidgets.QMessageBox.question(self, 'Replace plot?',
            f'Replace "{path.name}"?', QtWidgets.QMessageBox.StandardButton.Yes |
            QtWidgets.QMessageBox.StandardButton.No, QtWidgets.QMessageBox.StandardButton.No
        ) != QtWidgets.QMessageBox.StandardButton.Yes:
            return
        try:
            save_figure(self.canvas.figure, path, overwrite=overwrite)
        except Exception as exc:
            QtWidgets.QMessageBox.warning(self, 'Could not save spectrum', str(exc))
            return
        self.directory = path.parent
        self.save_directories[index] = path.parent
        self.statusBar().showMessage('Saved '+str(path))


def run_window(entries, directory):
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    window = SpectrumWindow(entries, directory)
    window.show()
    app.exec()
