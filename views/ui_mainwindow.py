from PySide6.QtCore import Qt, QSize, Signal
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QComboBox, 
    QDoubleSpinBox, QSpinBox, QFormLayout, QFrame, QSplitter,
    QPushButton, QFileDialog, QSizePolicy, QLineEdit
)
import pyqtgraph as pg

# Configure pyqtgraph global options for dark mode
pg.setConfigOption('background', '#181818')
pg.setConfigOption('foreground', '#e0e0e0')
pg.setConfigOption('antialias', True)

class DropZone(QFrame):
    """Custom widget implementing a drag-and-drop zone for files."""
    fileDropped = Signal(str)
    clicked = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setFrameStyle(QFrame.StyledPanel | QFrame.Sunken)
        self.setObjectName("DropZone")
        self.setMinimumHeight(110)
        
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)
        
        self.label = QLabel("Drag & Drop CSV / TXT Here\n\nor Click to Browse", self)
        self.label.setAlignment(Qt.AlignCenter)
        self.label.setStyleSheet("color: #888888; font-weight: bold; font-size: 12px;")
        layout.addWidget(self.label)
        
        self.setStyleSheet("""
            QFrame#DropZone {
                border: 2px dashed #444444;
                border-radius: 8px;
                background-color: #222222;
            }
            QFrame#DropZone:hover {
                border-color: #00adb5;
                background-color: #2a2a2a;
            }
        """)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            self.setStyleSheet("""
                QFrame#DropZone {
                    border: 2px dashed #00adb5;
                    border-radius: 8px;
                    background-color: #2a2a2a;
                }
            """)
        else:
            event.ignore()

    def dragLeaveEvent(self, event):
        self.setStyleSheet("""
            QFrame#DropZone {
                border: 2px dashed #444444;
                border-radius: 8px;
                background-color: #222222;
            }
        """)

    def dropEvent(self, event):
        urls = event.mimeData().urls()
        if urls:
            filepath = urls[0].toLocalFile()
            if filepath.endswith(('.csv', '.txt')):
                self.fileDropped.emit(filepath)
            self.setStyleSheet("""
                QFrame#DropZone {
                    border: 2px dashed #444444;
                    border-radius: 8px;
                    background-color: #222222;
                }
            """)
            event.acceptProposedAction()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.clicked.emit()
            event.accept()

class Ui_MainWindow(object):
    def setupUi(self, MainWindow):
        MainWindow.setObjectName("MainWindow")
        MainWindow.resize(1300, 900)
        
        # Central widget
        self.centralwidget = QWidget(MainWindow)
        self.centralwidget.setObjectName("centralwidget")
        MainWindow.setCentralWidget(self.centralwidget)
        
        # Main layout
        self.main_layout = QHBoxLayout(self.centralwidget)
        self.main_layout.setContentsMargins(10, 10, 10, 10)
        self.main_layout.setSpacing(10)
        
        # Left Sidebar (Controls)
        self.sidebar = QFrame(self.centralwidget)
        self.sidebar.setObjectName("sidebar")
        self.sidebar.setMinimumWidth(340)
        self.sidebar.setMaximumWidth(380)
        self.sidebar.setFrameShape(QFrame.StyledPanel)
        self.sidebar.setStyleSheet("""
            QFrame#sidebar {
                background-color: #202020;
                border-right: 1px solid #2d2d2d;
                border-radius: 8px;
            }
            QLabel {
                color: #e0e0e0;
            }
            QPushButton {
                background-color: #00adb5;
                color: #ffffff;
                border: none;
                border-radius: 4px;
                padding: 8px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #00c4cc;
            }
            QComboBox, QDoubleSpinBox, QSpinBox, QLineEdit {
                background-color: #2d2d2d;
                color: #e0e0e0;
                border: 1px solid #444444;
                border-radius: 4px;
                padding: 4px 8px;
            }
            QComboBox:hover, QDoubleSpinBox:hover, QSpinBox:hover, QLineEdit:hover {
                border-color: #00adb5;
            }
            QComboBox::drop-down {
                border: none;
            }
        """)
        
        # Scrollable container for sidebar content to handle all parameters neatly
        self.sidebar_scroll_layout = QVBoxLayout(self.sidebar)
        self.sidebar_scroll_layout.setContentsMargins(10, 10, 10, 10)
        
        self.sidebar_container = QWidget(self.sidebar)
        self.sidebar_layout = QVBoxLayout(self.sidebar_container)
        self.sidebar_layout.setContentsMargins(5, 5, 5, 5)
        self.sidebar_layout.setSpacing(10)
        self.sidebar_scroll_layout.addWidget(self.sidebar_container)
        
        # App Title
        self.title_label = QLabel("NANOSIGNAL PRO", self.sidebar_container)
        self.title_label.setStyleSheet("font-size: 20px; font-weight: bold; color: #00adb5; letter-spacing: 1px;")
        self.sidebar_layout.addWidget(self.title_label)
        
        # Divider Line
        self.divider = QFrame(self.sidebar_container)
        self.divider.setFrameShape(QFrame.HLine)
        self.divider.setStyleSheet("background-color: #2d2d2d;")
        self.sidebar_layout.addWidget(self.divider)
        
        # File section
        self.file_header = QLabel("File Management", self.sidebar_container)
        self.file_header.setStyleSheet("font-weight: bold; font-size: 13px; color: #ffffff;")
        self.sidebar_layout.addWidget(self.file_header)
        
        self.drop_zone = DropZone(self.sidebar_container)
        self.sidebar_layout.addWidget(self.drop_zone)
        
        self.file_info_label = QLabel("No file loaded", self.sidebar_container)
        self.file_info_label.setWordWrap(True)
        self.file_info_label.setStyleSheet("color: #888888; font-size: 11px;")
        self.sidebar_layout.addWidget(self.file_info_label)
        
        self.divider2 = QFrame(self.sidebar_container)
        self.divider2.setFrameShape(QFrame.HLine)
        self.divider2.setStyleSheet("background-color: #2d2d2d;")
        self.sidebar_layout.addWidget(self.divider2)
        
        # Form for parameters
        self.form_layout = QFormLayout()
        self.form_layout.setSpacing(6)
        self.form_layout.setLabelAlignment(Qt.AlignLeft)
        
        # Basic Setup
        self.sample_rate_spin = QDoubleSpinBox(self.sidebar_container)
        self.sample_rate_spin.setRange(0.1, 10000000.0)
        self.sample_rate_spin.setValue(1000.0)
        self.sample_rate_spin.setSuffix(" Hz")
        self.form_layout.addRow(QLabel("Sample Rate:"), self.sample_rate_spin)
        
        # ------------------ Baseline Correction Section ------------------
        self.baseline_combo = QComboBox(self.sidebar_container)
        self.baseline_combo.addItems(["None", "Polynomial", "Moving Median"])
        self.form_layout.addRow(QLabel("Baseline Corr:"), self.baseline_combo)
        
        self.baseline_poly_spin = QSpinBox(self.sidebar_container)
        self.baseline_poly_spin.setRange(1, 10)
        self.baseline_poly_spin.setValue(3)
        self.form_layout.addRow(QLabel("  Poly Degree:"), self.baseline_poly_spin)
        
        self.baseline_median_spin = QSpinBox(self.sidebar_container)
        self.baseline_median_spin.setRange(3, 99999)
        self.baseline_median_spin.setValue(201)
        self.baseline_median_spin.setSingleStep(2)
        self.form_layout.addRow(QLabel("  Median Win:"), self.baseline_median_spin)
        
        # ------------------ Main Filter Section ------------------
        self.filter_combo = QComboBox(self.sidebar_container)
        self.filter_combo.addItems([
            "None", "Moving Average", "Lowpass", "Highpass", "Wavelet Denoising", "EMD Filter"
        ])
        self.form_layout.addRow(QLabel("Denoise Filter:"), self.filter_combo)
        
        self.cutoff_spin = QDoubleSpinBox(self.sidebar_container)
        self.cutoff_spin.setRange(0.1, 5000000.0)
        self.cutoff_spin.setValue(50.0)
        self.cutoff_spin.setSuffix(" Hz")
        self.form_layout.addRow(QLabel("  Cutoff Freq:"), self.cutoff_spin)
        
        self.order_spin = QSpinBox(self.sidebar_container)
        self.order_spin.setRange(1, 10)
        self.order_spin.setValue(2)
        self.form_layout.addRow(QLabel("  Filter Order:"), self.order_spin)
        
        self.ma_window_spin = QSpinBox(self.sidebar_container)
        self.ma_window_spin.setRange(2, 100000)
        self.ma_window_spin.setValue(10)
        self.form_layout.addRow(QLabel("  MA Window:"), self.ma_window_spin)
        
        # Wavelet Denoising Section
        self.wavelet_type_combo = QComboBox(self.sidebar_container)
        self.wavelet_type_combo.addItems(["db4", "db8", "sym8", "coif3", "haar"])
        self.form_layout.addRow(QLabel("  Wavelet Type:"), self.wavelet_type_combo)
        
        self.wavelet_thresh_combo = QComboBox(self.sidebar_container)
        self.wavelet_thresh_combo.addItems(["universal", "minimax"])
        self.form_layout.addRow(QLabel("  Thresh Rule:"), self.wavelet_thresh_combo)
        
        self.wavelet_mode_combo = QComboBox(self.sidebar_container)
        self.wavelet_mode_combo.addItems(["soft", "hard"])
        self.form_layout.addRow(QLabel("  Thresh Mode:"), self.wavelet_mode_combo)
        
        # EMD Section
        self.emd_imfs_spin = QSpinBox(self.sidebar_container)
        self.emd_imfs_spin.setRange(1, 12)
        self.emd_imfs_spin.setValue(6)
        self.form_layout.addRow(QLabel("  Max IMFs:"), self.emd_imfs_spin)
        
        self.emd_exclude_input = QLineEdit(self.sidebar_container)
        self.emd_exclude_input.setText("0,1")
        self.form_layout.addRow(QLabel("  Exclude IMFs:"), self.emd_exclude_input)
        
        # ------------------ Device Physics Section ------------------
        self.analysis_combo = QComboBox(self.sidebar_container)
        self.analysis_combo.addItems(["None", "Schottky Fit", "FET Mobility"])
        self.form_layout.addRow(QLabel("Physics Model:"), self.analysis_combo)
        
        # Schottky Barrier height parameters
        self.schottky_temp_spin = QDoubleSpinBox(self.sidebar_container)
        self.schottky_temp_spin.setRange(0.1, 1000.0)
        self.schottky_temp_spin.setValue(300.0)
        self.schottky_temp_spin.setSuffix(" K")
        self.form_layout.addRow(QLabel("  Temperature:"), self.schottky_temp_spin)
        
        self.schottky_area_input = QLineEdit(self.sidebar_container)
        self.schottky_area_input.setText("1e-8")
        self.form_layout.addRow(QLabel("  Area (cm2):"), self.schottky_area_input)
        
        self.schottky_richardson_spin = QDoubleSpinBox(self.sidebar_container)
        self.schottky_richardson_spin.setRange(0.1, 1000.0)
        self.schottky_richardson_spin.setValue(120.0)
        self.form_layout.addRow(QLabel("  Richardson A*:"), self.schottky_richardson_spin)
        
        # FET Mobility parameters
        self.fet_channel_l_spin = QDoubleSpinBox(self.sidebar_container)
        self.fet_channel_l_spin.setRange(0.01, 100000.0)
        self.fet_channel_l_spin.setValue(10.0)
        self.fet_channel_l_spin.setSuffix(" um")
        self.form_layout.addRow(QLabel("  Length (L):"), self.fet_channel_l_spin)
        
        self.fet_channel_w_spin = QDoubleSpinBox(self.sidebar_container)
        self.fet_channel_w_spin.setRange(0.01, 100000.0)
        self.fet_channel_w_spin.setValue(20.0)
        self.fet_channel_w_spin.setSuffix(" um")
        self.form_layout.addRow(QLabel("  Width (W):"), self.fet_channel_w_spin)
        
        self.fet_c_ox_input = QLineEdit(self.sidebar_container)
        self.fet_c_ox_input.setText("1.15e-7")
        self.form_layout.addRow(QLabel("  Cox (F/cm2):"), self.fet_c_ox_input)
        
        self.fet_vd_spin = QDoubleSpinBox(self.sidebar_container)
        self.fet_vd_spin.setRange(-100.0, 100.0)
        self.fet_vd_spin.setValue(0.1)
        self.fet_vd_spin.setSuffix(" V")
        self.form_layout.addRow(QLabel("  Drain Vd:"), self.fet_vd_spin)
        
        self.sidebar_layout.addLayout(self.form_layout)
        
        # Physics Extraction Outputs
        self.results_header = QLabel("Physical Properties Extracted", self.sidebar_container)
        self.results_header.setStyleSheet("font-weight: bold; font-size: 13px; color: #00adb5; margin-top: 10px;")
        self.sidebar_layout.addWidget(self.results_header)
        
        self.results_panel = QFrame(self.sidebar_container)
        self.results_panel.setObjectName("results_panel")
        self.results_panel.setFrameShape(QFrame.StyledPanel)
        self.results_panel.setStyleSheet("""
            QFrame#results_panel {
                background-color: #1a1a1a;
                border: 1px solid #2d2d2d;
                border-radius: 6px;
            }
            QLabel {
                font-family: 'Courier New', monospace;
                font-size: 12px;
                color: #00e676;
            }
        """)
        self.results_layout = QVBoxLayout(self.results_panel)
        self.results_label = QLabel("No analysis run yet.\nSelect a Physics Model.", self.results_panel)
        self.results_label.setWordWrap(True)
        self.results_layout.addWidget(self.results_label)
        self.sidebar_layout.addWidget(self.results_panel)
        
        # Export Publication Figure Button
        self.export_button = QPushButton("Export Publication Figure...", self.sidebar_container)
        self.export_button.setObjectName("export_button")
        self.export_button.setStyleSheet("""
            QPushButton#export_button {
                background-color: #b00020;
                color: #ffffff;
                font-weight: bold;
                margin-top: 12px;
                padding: 10px;
                border-radius: 6px;
                font-size: 13px;
                border: 1px solid #c51162;
            }
            QPushButton#export_button:hover {
                background-color: #d32f2f;
                border-color: #ff1744;
            }
        """)
        self.sidebar_layout.addWidget(self.export_button)
        
        # Spacer
        self.sidebar_layout.addStretch()
        
        # Add Sidebar to main layout
        self.main_layout.addWidget(self.sidebar)
        
        # Central Area (Plots)
        self.plot_container = QFrame(self.centralwidget)
        self.plot_container.setObjectName("plot_container")
        self.plot_container.setStyleSheet("""
            QFrame#plot_container {
                background-color: #121212;
                border-radius: 8px;
            }
        """)
        
        self.plot_layout = QVBoxLayout(self.plot_container)
        self.plot_layout.setContentsMargins(5, 5, 5, 5)
        
        # Splitter to allow resizing of stacked plots
        self.splitter = QSplitter(Qt.Vertical, self.plot_container)
        self.plot_layout.addWidget(self.splitter)
        
        # Top Plot: Raw Signal
        self.raw_plot = pg.PlotWidget(title="Raw Measurement Signal")
        self.raw_plot.showGrid(x=True, y=True, alpha=0.3)
        self.raw_plot.getAxis('left').setLabel('Amplitude', units='V')
        self.raw_plot.getAxis('bottom').setLabel('Time', units='s')
        self.splitter.addWidget(self.raw_plot)
        
        # Bottom Plot: Processed Signal
        self.processed_plot = pg.PlotWidget(title="Processed / Denoised Signal")
        self.processed_plot.showGrid(x=True, y=True, alpha=0.3)
        self.processed_plot.getAxis('left').setLabel('Amplitude', units='V')
        self.processed_plot.getAxis('bottom').setLabel('Time', units='s')
        self.splitter.addWidget(self.processed_plot)
        
        # Link X-axes of both plots so they zoom and pan together
        self.processed_plot.setXLink(self.raw_plot)
        
        # Add Plot Container to main layout
        self.main_layout.addWidget(self.plot_container)
        
        # Enable styling features
        self.splitter.setSizes([400, 400])
        
        # Status Bar
        self.statusbar = MainWindow.statusBar()
        self.statusbar.setStyleSheet("""
            QStatusBar {
                background-color: #1a1a1a;
                color: #888888;
                border-top: 1px solid #2d2d2d;
            }
            QStatusBar::item {
                border: none;
            }
        """)
        
        # Custom Status Widgets
        self.status_left = QLabel("Status: Ready", self.statusbar)
        self.status_left.setStyleSheet("color: #888888;")
        self.statusbar.addWidget(self.status_left)
        
        self.status_right = QLabel("Processing: N/A", self.statusbar)
        self.status_right.setStyleSheet("color: #00adb5; font-weight: bold; margin-right: 10px;")
        self.statusbar.addPermanentWidget(self.status_right)
