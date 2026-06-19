import os
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QComboBox, 
    QSpinBox, QDoubleSpinBox, QCheckBox, QPushButton, QFileDialog, 
    QFormLayout, QFrame, QMessageBox
)
from PySide6.QtCore import Qt, Slot
from models.plot_exporter import export_publication_figure

class ExportDialog(QDialog):
    def __init__(self, parent=None, x_raw=None, y_raw=None, x_proc=None, y_proc=None, 
                 x_fit=None, y_fit=None, xlabel="Time (s)", ylabel="Amplitude (V)", 
                 fit_label="Fit", metadata=None):
        super().__init__(parent)
        self.setWindowTitle("Export Publication Figure")
        self.resize(360, 480)
        self.setObjectName("ExportDialog")
        
        # Save data references
        self.x_raw = x_raw
        self.y_raw = y_raw
        self.x_proc = x_proc
        self.y_proc = y_proc
        self.x_fit = x_fit
        self.y_fit = y_fit
        self.xlabel = xlabel
        self.ylabel = ylabel
        self.fit_label = fit_label
        self.metadata = metadata
        
        self.setStyleSheet("""
            QDialog#ExportDialog {
                background-color: #202020;
            }
            QLabel {
                color: #e0e0e0;
            }
            QComboBox, QSpinBox, QDoubleSpinBox, QLineEdit {
                background-color: #2d2d2d;
                color: #e0e0e0;
                border: 1px solid #444444;
                border-radius: 4px;
                padding: 4px;
            }
            QComboBox:hover, QSpinBox:hover, QDoubleSpinBox:hover {
                border-color: #00adb5;
            }
            QPushButton {
                background-color: #2d2d2d;
                color: #e0e0e0;
                border: 1px solid #444444;
                border-radius: 4px;
                padding: 6px 12px;
                font-weight: bold;
            }
            QPushButton:hover {
                border-color: #00adb5;
                background-color: #353535;
            }
            QPushButton#btn_export {
                background-color: #00adb5;
                color: #ffffff;
                border: none;
            }
            QPushButton#btn_export:hover {
                background-color: #00c4cc;
            }
        """)
        
        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        
        # Form layout
        form = QFormLayout()
        form.setSpacing(10)
        
        # Preset Select
        self.preset_combo = QComboBox(self)
        self.preset_combo.addItems(["Nature Style", "APS Style", "Custom"])
        form.addRow(QLabel("Style Preset:"), self.preset_combo)
        
        # Width Select
        self.width_combo = QComboBox(self)
        self.width_combo.addItems(["Single Column (89mm)", "Double Column (183mm)"])
        form.addRow(QLabel("Figure Width:"), self.width_combo)
        
        # Format Select
        self.format_combo = QComboBox(self)
        self.format_combo.addItems(["PDF Vector (*.pdf)", "SVG Vector (*.svg)", "PNG Raster (*.png)"])
        form.addRow(QLabel("Image Format:"), self.format_combo)
        
        # DPI Select (mostly for PNG)
        self.dpi_spin = QSpinBox(self)
        self.dpi_spin.setRange(72, 2400)
        self.dpi_spin.setValue(300)
        self.dpi_spin.setSuffix(" DPI")
        form.addRow(QLabel("Resolution:"), self.dpi_spin)
        
        layout.addLayout(form)
        
        # Divider
        div = QFrame(self)
        div.setFrameShape(QFrame.HLine)
        div.setStyleSheet("background-color: #444444;")
        layout.addWidget(div)
        
        # Custom parameters header
        self.custom_label = QLabel("Custom Styling (Enabled in 'Custom' Mode)", self)
        self.custom_label.setStyleSheet("font-weight: bold; color: #00adb5;")
        layout.addWidget(self.custom_label)
        
        # Custom Form Layout
        self.custom_frame = QFrame(self)
        self.custom_frame.setObjectName("custom_frame")
        self.custom_frame.setStyleSheet("QFrame#custom_frame { border: none; }")
        
        custom_form = QFormLayout(self.custom_frame)
        custom_form.setSpacing(8)
        
        self.font_family_combo = QComboBox(self.custom_frame)
        self.font_family_combo.addItems(["sans-serif", "serif"])
        custom_form.addRow(QLabel("Font Type:"), self.font_family_combo)
        
        self.font_name_combo = QComboBox(self.custom_frame)
        self.font_name_combo.addItems(["Arial", "Times New Roman", "DejaVu Sans", "DejaVu Serif"])
        custom_form.addRow(QLabel("Font Family:"), self.font_name_combo)
        
        self.font_size_spin = QDoubleSpinBox(self.custom_frame)
        self.font_size_spin.setRange(4.0, 24.0)
        self.font_size_spin.setValue(8.0)
        custom_form.addRow(QLabel("Font Size:"), self.font_size_spin)
        
        self.line_weight_spin = QDoubleSpinBox(self.custom_frame)
        self.line_weight_spin.setRange(0.1, 5.0)
        self.line_weight_spin.setValue(1.0)
        custom_form.addRow(QLabel("Line Weight:"), self.line_weight_spin)
        
        self.grid_check = QCheckBox("Show Grid Lines", self.custom_frame)
        self.grid_check.setStyleSheet("color: #e0e0e0;")
        custom_form.addRow(self.grid_check)
        
        layout.addWidget(self.custom_frame)
        
        # Bottom Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        
        self.btn_cancel = QPushButton("Cancel", self)
        self.btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_cancel)
        
        self.btn_export = QPushButton("Export...", self)
        self.btn_export.setObjectName("btn_export")
        self.btn_export.clicked.connect(self._on_export_clicked)
        btn_layout.addWidget(self.btn_export)
        
        layout.addLayout(btn_layout)
        
        # Connect preset combo to slot
        self.preset_combo.currentTextChanged.connect(self._on_preset_changed)
        self._on_preset_changed(self.preset_combo.currentText())

    @Slot(str)
    def _on_preset_changed(self, preset: str):
        is_custom = (preset == "Custom")
        self.custom_frame.setEnabled(is_custom)
        if not is_custom:
            self.custom_frame.setStyleSheet("QFrame#custom_frame { border: none; opacity: 0.5; }")
        else:
            self.custom_frame.setStyleSheet("QFrame#custom_frame { border: none; }")

    @Slot()
    def _on_export_clicked(self):
        # 1. Determine target file extension based on combo box
        fmt_text = self.format_combo.currentText()
        if "pdf" in fmt_text:
            ext = ".pdf"
            filter_str = "PDF Figures (*.pdf)"
        elif "svg" in fmt_text:
            ext = ".svg"
            filter_str = "SVG Figures (*.svg)"
        else:
            ext = ".png"
            filter_str = "PNG Figures (*.png)"
            
        # 2. Get save file name
        filepath, _ = QFileDialog.getSaveFileName(
            self, "Save Journal Figure", f"figure{ext}", filter_str
        )
        
        if not filepath:
            return
            
        # Make sure file extension matches
        if not filepath.lower().endswith(ext):
            filepath += ext
            
        # 3. Gather styling parameters
        custom_params = {
            "font_size": self.font_size_spin.value(),
            "label_size": self.font_size_spin.value() + 1.0,
            "line_width": self.line_weight_spin.value(),
            "font_family": self.font_family_combo.currentText(),
            "font_name": self.font_name_combo.currentText(),
            "show_grid": self.grid_check.isChecked(),
            "dpi": self.dpi_spin.value()
        }
        
        # 4. Trigger plotting and export
        try:
            msg = export_publication_figure(
                img_filepath=filepath,
                x_raw=self.x_raw,
                y_raw=self.y_raw,
                x_proc=self.x_proc,
                y_proc=self.y_proc,
                x_fit=self.x_fit,
                y_fit=self.y_fit,
                xlabel=self.xlabel,
                ylabel=self.ylabel,
                fit_label=self.fit_label,
                style_preset=self.preset_combo.currentText(),
                width_mode=self.width_combo.currentText(),
                custom_params=custom_params,
                metadata=self.metadata
            )
            QMessageBox.information(self, "Export Success", msg)
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Export Failed", f"An error occurred during export:\n{str(e)}")
