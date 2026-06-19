from PySide6.QtWidgets import QMainWindow, QFileDialog, QMessageBox
from PySide6.QtCore import Slot, Signal, Qt
from views.ui_mainwindow import Ui_MainWindow
from views.exporter import ExportDialog
import pyqtgraph as pg

class MainWindow(QMainWindow):
    # Signals emitted by the View for the Controller to handle
    file_selected = Signal(str)
    parameter_changed = Signal(dict)

    def __init__(self):
        super().__init__()
        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)
        
        # Cache for last physics results
        self.last_physics_results = {}
        
        # Plot curves placeholders
        self.raw_curve = self.ui.raw_plot.plot(pen=pg.mkPen('#00adb5', width=1.5))
        self.processed_curve = self.ui.processed_plot.plot(pen=pg.mkPen('#ff5722', width=1.5))
        
        # Secondary overlay curve for physics fitting (dotted neon green line)
        self.fit_curve = self.ui.processed_plot.plot(
            pen=pg.mkPen('#00e676', width=2.0, style=Qt.PenStyle.DashLine)
        )
        self.fit_curve.hide()
        
        # Connect UI interactions
        self.ui.drop_zone.fileDropped.connect(self._on_file_dropped)
        self.ui.drop_zone.clicked.connect(self._on_browse_file)
        self.ui.export_button.clicked.connect(self._on_export_clicked)
        
        # Connect baseline parameter changes
        self.ui.baseline_combo.currentTextChanged.connect(self._on_baseline_type_changed)
        self.ui.baseline_poly_spin.valueChanged.connect(self._on_param_changed)
        self.ui.baseline_median_spin.valueChanged.connect(self._on_param_changed)
        
        # Connect main filter changes
        self.ui.sample_rate_spin.valueChanged.connect(self._on_param_changed)
        self.ui.filter_combo.currentTextChanged.connect(self._on_filter_type_changed)
        self.ui.cutoff_spin.valueChanged.connect(self._on_param_changed)
        self.ui.order_spin.valueChanged.connect(self._on_param_changed)
        self.ui.ma_window_spin.valueChanged.connect(self._on_param_changed)
        
        # Connect Wavelet parameters
        self.ui.wavelet_type_combo.currentTextChanged.connect(self._on_param_changed)
        self.ui.wavelet_thresh_combo.currentTextChanged.connect(self._on_param_changed)
        self.ui.wavelet_mode_combo.currentTextChanged.connect(self._on_param_changed)
        
        # Connect EMD parameters
        self.ui.emd_imfs_spin.valueChanged.connect(self._on_param_changed)
        self.ui.emd_exclude_input.textChanged.connect(self._on_param_changed)
        
        # Connect Physics parameters
        self.ui.analysis_combo.currentTextChanged.connect(self._on_analysis_type_changed)
        self.ui.schottky_temp_spin.valueChanged.connect(self._on_param_changed)
        self.ui.schottky_area_input.textChanged.connect(self._on_param_changed)
        self.ui.schottky_richardson_spin.valueChanged.connect(self._on_param_changed)
        self.ui.fet_channel_l_spin.valueChanged.connect(self._on_param_changed)
        self.ui.fet_channel_w_spin.valueChanged.connect(self._on_param_changed)
        self.ui.fet_c_ox_input.textChanged.connect(self._on_param_changed)
        self.ui.fet_vd_spin.valueChanged.connect(self._on_param_changed)
        
        # Initialize dynamic parameter visibilities
        self._on_baseline_type_changed(self.ui.baseline_combo.currentText())
        self._on_filter_type_changed(self.ui.filter_combo.currentText())
        self._on_analysis_type_changed(self.ui.analysis_combo.currentText())

    @Slot(str)
    def _on_file_dropped(self, filepath: str):
        self.file_selected.emit(filepath)

    @Slot()
    def _on_browse_file(self):
        filepath, _ = QFileDialog.getOpenFileName(
            self, "Open Measurement Data", "", "Data Files (*.csv *.txt)"
        )
        if filepath:
            self.file_selected.emit(filepath)

    @Slot()
    def _on_export_clicked(self):
        # Make sure data is loaded
        if self.raw_curve.xData is None or len(self.raw_curve.xData) == 0:
            QMessageBox.warning(self, "No Data", "Please load a measurement dataset before exporting.")
            return
            
        x_raw = self.raw_curve.xData
        y_raw = self.raw_curve.yData
        x_proc = self.processed_curve.xData
        y_proc = self.processed_curve.yData
        
        x_fit = None
        y_fit = None
        if self.fit_curve.isVisible() and self.fit_curve.xData is not None and len(self.fit_curve.xData) > 0:
            x_fit = self.fit_curve.xData
            y_fit = self.fit_curve.yData
            
        # Determine appropriate axis labels
        analysis_type = self.ui.analysis_combo.currentText()
        if analysis_type == "Schottky Fit":
            xlabel = "Bias Voltage (V)"
            ylabel = "Current (A)"
            fit_label = "Thermionic Model Fit"
        elif analysis_type == "FET Mobility":
            xlabel = "Gate Voltage Vg (V)"
            ylabel = "Drain Current Id (A) / gm (A/V)"
            fit_label = "Transconductance gm"
        else:
            xlabel = "Time (s)"
            ylabel = "Signal Amplitude (V)"
            fit_label = "Fitting Curve"
            
        # Launch export dialog
        dialog = ExportDialog(
            parent=self,
            x_raw=x_raw, y_raw=y_raw,
            x_proc=x_proc, y_proc=y_proc,
            x_fit=x_fit, y_fit=y_fit,
            xlabel=xlabel, ylabel=ylabel,
            fit_label=fit_label,
            metadata=self.last_physics_results
        )
        dialog.exec()

    @Slot(str)
    def _on_baseline_type_changed(self, baseline_type: str):
        is_poly = (baseline_type == "Polynomial")
        is_median = (baseline_type == "Moving Median")
        
        self.ui.baseline_poly_spin.setVisible(is_poly)
        lbl_poly = self.ui.form_layout.labelForField(self.ui.baseline_poly_spin)
        if lbl_poly:
            lbl_poly.setVisible(is_poly)
            
        self.ui.baseline_median_spin.setVisible(is_median)
        lbl_med = self.ui.form_layout.labelForField(self.ui.baseline_median_spin)
        if lbl_med:
            lbl_med.setVisible(is_median)
            
        self._on_param_changed()

    @Slot(str)
    def _on_filter_type_changed(self, filter_type: str):
        is_ma = (filter_type == "Moving Average")
        is_butter = filter_type in ["Lowpass", "Highpass"]
        is_wavelet = (filter_type == "Wavelet Denoising")
        is_emd = (filter_type == "EMD Filter")
        
        self.ui.ma_window_spin.setVisible(is_ma)
        lbl = self.ui.form_layout.labelForField(self.ui.ma_window_spin)
        if lbl:
            lbl.setVisible(is_ma)
        
        self.ui.cutoff_spin.setVisible(is_butter)
        lbl = self.ui.form_layout.labelForField(self.ui.cutoff_spin)
        if lbl:
            lbl.setVisible(is_butter)
        self.ui.order_spin.setVisible(is_butter)
        lbl = self.ui.form_layout.labelForField(self.ui.order_spin)
        if lbl:
            lbl.setVisible(is_butter)
            
        self.ui.wavelet_type_combo.setVisible(is_wavelet)
        lbl = self.ui.form_layout.labelForField(self.ui.wavelet_type_combo)
        if lbl:
            lbl.setVisible(is_wavelet)
            
        self.ui.wavelet_thresh_combo.setVisible(is_wavelet)
        lbl = self.ui.form_layout.labelForField(self.ui.wavelet_thresh_combo)
        if lbl:
            lbl.setVisible(is_wavelet)
            
        self.ui.wavelet_mode_combo.setVisible(is_wavelet)
        lbl = self.ui.form_layout.labelForField(self.ui.wavelet_mode_combo)
        if lbl:
            lbl.setVisible(is_wavelet)
            
        self.ui.emd_imfs_spin.setVisible(is_emd)
        lbl = self.ui.form_layout.labelForField(self.ui.emd_imfs_spin)
        if lbl:
            lbl.setVisible(is_emd)
            
        self.ui.emd_exclude_input.setVisible(is_emd)
        lbl = self.ui.form_layout.labelForField(self.ui.emd_exclude_input)
        if lbl:
            lbl.setVisible(is_emd)
        
        self._on_param_changed()

    @Slot(str)
    def _on_analysis_type_changed(self, analysis_type: str):
        is_schottky = (analysis_type == "Schottky Fit")
        is_fet = (analysis_type == "FET Mobility")
        
        # Schottky controls visibility
        self.ui.schottky_temp_spin.setVisible(is_schottky)
        lbl = self.ui.form_layout.labelForField(self.ui.schottky_temp_spin)
        if lbl:
            lbl.setVisible(is_schottky)
        self.ui.schottky_area_input.setVisible(is_schottky)
        lbl = self.ui.form_layout.labelForField(self.ui.schottky_area_input)
        if lbl:
            lbl.setVisible(is_schottky)
        self.ui.schottky_richardson_spin.setVisible(is_schottky)
        lbl = self.ui.form_layout.labelForField(self.ui.schottky_richardson_spin)
        if lbl:
            lbl.setVisible(is_schottky)
            
        # FET controls visibility
        self.ui.fet_channel_l_spin.setVisible(is_fet)
        lbl = self.ui.form_layout.labelForField(self.ui.fet_channel_l_spin)
        if lbl:
            lbl.setVisible(is_fet)
        self.ui.fet_channel_w_spin.setVisible(is_fet)
        lbl = self.ui.form_layout.labelForField(self.ui.fet_channel_w_spin)
        if lbl:
            lbl.setVisible(is_fet)
        self.ui.fet_c_ox_input.setVisible(is_fet)
        lbl = self.ui.form_layout.labelForField(self.ui.fet_c_ox_input)
        if lbl:
            lbl.setVisible(is_fet)
        self.ui.fet_vd_spin.setVisible(is_fet)
        lbl = self.ui.form_layout.labelForField(self.ui.fet_vd_spin)
        if lbl:
            lbl.setVisible(is_fet)
            
        self._on_param_changed()

    def _on_param_changed(self):
        # Gather Schottky Area and FET Cox with safe float conversion
        try:
            schottky_area = float(self.ui.schottky_area_input.text())
        except ValueError:
            schottky_area = 1e-8
            
        try:
            fet_c_ox = float(self.ui.fet_c_ox_input.text())
        except ValueError:
            fet_c_ox = 1.15e-7
            
        params = {
            "sample_rate": self.ui.sample_rate_spin.value(),
            "filter_type": self.ui.filter_combo.currentText(),
            "cutoff_freq": self.ui.cutoff_spin.value(),
            "filter_order": self.ui.order_spin.value(),
            "ma_window": self.ui.ma_window_spin.value(),
            
            # Baseline
            "baseline_correct": self.ui.baseline_combo.currentText(),
            "baseline_poly_deg": self.ui.baseline_poly_spin.value(),
            "baseline_median_window": self.ui.baseline_median_spin.value(),
            
            # Wavelet
            "wavelet_type": self.ui.wavelet_type_combo.currentText(),
            "wavelet_threshold": self.ui.wavelet_thresh_combo.currentText(),
            "wavelet_mode": self.ui.wavelet_mode_combo.currentText(),
            
            # EMD
            "emd_max_imfs": self.ui.emd_imfs_spin.value(),
            "emd_exclude_imfs": self.ui.emd_exclude_input.text(),
            
            # Physics Extraction
            "analysis_type": self.ui.analysis_combo.currentText(),
            "schottky_temp": self.ui.schottky_temp_spin.value(),
            "schottky_area": schottky_area,
            "schottky_richardson": self.ui.schottky_richardson_spin.value(),
            "fet_channel_l": self.ui.fet_channel_l_spin.value(),
            "fet_channel_w": self.ui.fet_channel_w_spin.value(),
            "fet_c_ox": fet_c_ox,
            "fet_vd": self.ui.fet_vd_spin.value()
        }
        self.parameter_changed.emit(params)

    def display_extracted_physics(self, results: dict):
        """Displays numerical extraction results and plots model overlay curves."""
        self.last_physics_results = results
        res_type = results.get("type", "None")
        
        if res_type == "Schottky Fit":
            self.ui.results_label.setText(
                f"<b>MODEL: Thermionic Emission</b><br><br>"
                f"Barrier Height (Φ<sub>B</sub>):<br>  <font color='#00e676'><b>{results['phi_b']:.4f} eV</b></font><br>"
                f"Ideality Factor (n):<br>  <font color='#00e676'><b>{results['n']:.4f}</b></font><br>"
                f"Sat. Current (I<sub>0</sub>):<br>  {results['i0']:.4e} A<br>"
                f"R-squared: {results['r_squared']:.4f}"
            )
            
            self.fit_curve.setData(results["fitted_x"], results["fitted_y"])
            self.fit_curve.show()
            
            self.ui.raw_plot.getAxis('bottom').setLabel('Bias Voltage', units='V')
            self.ui.raw_plot.getAxis('left').setLabel('Current', units='A')
            self.ui.processed_plot.getAxis('bottom').setLabel('Bias Voltage', units='V')
            self.ui.processed_plot.getAxis('left').setLabel('Current', units='A')
            
        elif res_type == "FET Mobility":
            self.ui.results_label.setText(
                f"<b>MODEL: Field-Effect Mobility</b><br><br>"
                f"FE Mobility (μ<sub>FE</sub>):<br>  <font color='#00e676'><b>{results['mobility']:.4f} cm<sup>2</sup>/Vs</b></font><br>"
                f"Max Transcond (g<sub>m</sub>):<br>  {results['gm_max']:.4e} A/V<br>"
                f"Vg at Max g<sub>m</sub>:<br>  {results['vg_at_max_gm']:.2f} V"
            )
            
            self.fit_curve.setData(results["vg_fit"], results["gm_curve"])
            self.fit_curve.show()
            
            self.ui.raw_plot.getAxis('bottom').setLabel('Gate Voltage (Vg)', units='V')
            self.ui.raw_plot.getAxis('left').setLabel('Drain Current (Id)', units='A')
            self.ui.processed_plot.getAxis('bottom').setLabel('Gate Voltage (Vg)', units='V')
            self.ui.processed_plot.getAxis('left').setLabel('Drain Current (Id) / gm', units='A')
            
        else:
            self.ui.results_label.setText("No analysis run yet.\nSelect a Physics Model.")
            self.fit_curve.clear()
            self.fit_curve.hide()
            
            self.ui.raw_plot.getAxis('bottom').setLabel('Time', units='s')
            self.ui.raw_plot.getAxis('left').setLabel('Amplitude', units='V')
            self.ui.processed_plot.getAxis('bottom').setLabel('Time', units='s')
            self.ui.processed_plot.getAxis('left').setLabel('Amplitude', units='V')

    def update_plots(self, raw_time, raw_signal, processed_time, processed_signal):
        """Updates both pyqtgraph plots with new signal data."""
        n_points = len(raw_signal)
        downsample = max(1, n_points // 100000)
        
        if downsample > 1:
            self.raw_curve.setData(raw_time[::downsample], raw_signal[::downsample])
            self.processed_curve.setData(processed_time[::downsample], processed_signal[::downsample])
        else:
            self.raw_curve.setData(raw_time, raw_signal)
            self.processed_curve.setData(processed_time, processed_signal)

    def set_file_info(self, filepath: str):
        """Updates file name labels in the sidebar."""
        filename = filepath.split('/')[-1]
        self.ui.file_info_label.setText(f"Loaded: {filename}\nPath: {filepath}")

    def update_status(self, status_msg: str, duration_sec: float = None):
        """Updates text on the status bar."""
        self.ui.status_left.setText(f"Status: {status_msg}")
        if duration_sec is not None:
            self.ui.status_right.setText(f"Processing: {duration_sec * 1000:.2f} ms")
        else:
            self.ui.status_right.setText("Processing: N/A")

    def show_error(self, message: str):
        """Displays an error message dialog and updates status."""
        self.update_status(f"Error: {message}")
        QMessageBox.critical(self, "Error", message)
