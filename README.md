# NanoSignal Pro

[![Python Version](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/)
[![GUI Framework](https://img.shields.io/badge/GUI-PySide6%20%28Qt%20for%20Python%29-brightgreen.svg)](https://doc.qt.io/qtforpython-6/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

NanoSignal Pro is a local-first desktop application designed specifically for semiconductor and nanotechnology researchers. It provides high-performance real-time filtering for experimental time-series measurement curves (e.g., 2D material $I-V$ sweeps or piezotronic transient pulses), extracts key physical parameters (Schottky barrier heights and field-effect mobility) with a single click, and exports publication-ready figures conforming to Nature or APS formatting rules.

---

## Key Features

- **High-Performance Plotting**: Built on `pyqtgraph` to enable smooth zooming, panning, and interaction with datasets containing millions of points.
- **Advanced Denoising Suite**:
  - **Adaptive Wavelet Denoising**: Optimized for $1/f$ flicker noise and white noise reduction.
  - **Empirical Mode Decomposition (EMD)**: Decomposes non-linear and non-stationary signals into Intrinsic Mode Functions (IMFs).
  - **Robust Baseline Correction**: Iterative weighted least-squares polynomial fitting and moving median filters that correct thermal drift without distorting sharp transient physical peaks.
- **Device Physics Parameter Extraction**:
  - **Schottky Barrier Height (\(\Phi_B\))**: Fits the Thermionic Emission Model in stable logarithmic space to extract barrier height and the ideality factor \(n\).
  - **Field-Effect Mobility (\(\mu_{FE}\))**: Computes numerical transconductance (\(g_m\)) using noise-tolerant Savitzky-Golay differentiation to extract carrier mobility.
- **Headless Publication-Grade Export**:
  - Automatically exports figures using a headless Matplotlib backend.
  - Journal presets: **Nature Style** (Helvetica, thin lines, clean dual subplots) and **APS Style** (Times New Roman, inward ticks).
  - Multi-format support: Vector graphics (`.pdf`, `.svg`) and high-DPI raster images (`.png`).
  - Co-exports fit results as a clean `.json` metadata file and aligned `.csv` column data.

---

## Directory Structure

```text
nanosignal_pro/
├── main.py                     # App entry point
├── generate_sample_data.py     # Utility to create sample dataset
├── test_processor.py           # Offline unit tests for DSP modules
├── test_physics.py             # Offline unit tests for physics fitting
├── test_exporter.py             # Offline unit tests for Matplotlib export
├── models/
│   ├── signal_model.py         # App data state and execution coordination
│   ├── signal_processor.py     # DSP algorithms (Wavelets, EMD, Drift correction)
│   └── physics_engine.py       # Fit functions (Schottky barrier, FET mobility)
├── views/
│   ├── ui_mainwindow.py        # Sidebar, Plots & Status Bar layouts
│   ├── main_window.py          # View slot connections, curve updates & drag-drop
│   └── exporter.py             # ExportDialog dialog box UI
└── controllers/
    └── main_controller.py      # MVC Controller mediating view events & model data
```

---

## Installation & Setup

1. **Clone the Repository**:
   ```bash
   git clone https://github.com/YOUR_USERNAME/nanosignal_pro.git
   cd nanosignal_pro
   ```

2. **Set up a Virtual Environment**:
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install Dependencies**:
   ```bash
   pip install PySide6 pyqtgraph numpy scipy pywavelets matplotlib
   ```

---

## How to Use

1. **Run the App**:
   ```bash
   python main.py
   ```
2. **Load Data**: Drag and drop the generated `sample_data.csv` (run `python generate_sample_data.py` to create one) onto the dashed box in the sidebar, or click to browse.
3. **Denoise**: Under **Denoise Filter**, select `Wavelet Denoising` or `EMD Filter` to instantly process noise.
4. **Correct Drift**: Set **Baseline Corr** to `Polynomial` or `Moving Median` to eliminate slow thermal baselines.
5. **Physics Fit**: Change **Physics Model** to `Schottky Fit` or `FET Mobility` to view the fitted model overlay and extracted metrics in the sidebar.
6. **Export**: Click the red **Export Publication Figure...** button, choose the **Nature Style** preset and **PDF** format, and save.

---

## Running Verification Tests

Run regression tests to verify core math operations:
```bash
python test_processor.py
python test_physics.py
python test_exporter.py
```

---

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
