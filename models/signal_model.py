import numpy as np
from PySide6.QtCore import QObject, Signal
from models.signal_processor import (
    wavelet_denoise,
    empirical_mode_decomposition,
    reconstruct_emd,
    baseline_correct_poly,
    baseline_correct_median
)
from models.physics_engine import fit_schottky, extract_mobility

class SignalModel(QObject):
    # Signals to notify other MVC components
    data_loaded = Signal(str)          # filepath
    data_processed = Signal(float)     # processing duration in seconds
    parameters_changed = Signal(dict)  # parameters dict
    error_occurred = Signal(str)       # error message string
    physics_extracted = Signal(dict)   # dictionary of extracted physics results

    def __init__(self):
        super().__init__()
        self.filepath = None
        self.raw_time = np.array([], dtype=np.float64)
        self.raw_signal = np.array([], dtype=np.float64)
        self.processed_signal = np.array([], dtype=np.float64)
        
        # Default Parameters
        self.parameters = {
            "sample_rate": 1000.0,       # Hz
            
            # Traditional Filters
            "filter_type": "None",       # "None", "Moving Average", "Lowpass", "Highpass", "Wavelet Denoising", "EMD Filter"
            "cutoff_freq": 50.0,         # Hz (for Lowpass/Highpass)
            "filter_order": 2,           # Butterworth order
            "ma_window": 10,             # Window size for Moving Average
            
            # Wavelet Denoising
            "wavelet_type": "db4",       # Wavelet family ('db4', 'sym8', etc.)
            "wavelet_threshold": "universal", # 'universal', 'minimax'
            "wavelet_mode": "soft",      # 'soft', 'hard'
            
            # EMD Denoising
            "emd_max_imfs": 6,
            "emd_exclude_imfs": "0,1",   # Comma-separated list of IMFs to exclude (e.g., "0,1" for noise, "-1" for residual)
            
            # Baseline Correction
            "baseline_correct": "None",  # "None", "Polynomial", "Moving Median"
            "baseline_poly_deg": 3,
            "baseline_median_window": 201,
            
            # Physics Parameter Extraction
            "analysis_type": "None",      # "None", "Schottky Fit", "FET Mobility"
            "schottky_temp": 300.0,       # Temperature (K)
            "schottky_area": 1e-8,        # Contact Area (cm^2)
            "schottky_richardson": 120.0, # Richardson constant (A/(cm^2*K^2))
            
            "fet_channel_l": 10.0,        # Channel length (um)
            "fet_channel_w": 20.0,        # Channel width (um)
            "fet_c_ox": 1.15e-7,          # Gate oxide capacitance (F/cm^2)
            "fet_vd": 0.1                 # Drain voltage (V)
        }
        
        self.metadata = {}

    def load_data(self, filepath: str):
        """Loads numeric signal data from a file supporting comma, tab, or space delimiters."""
        try:
            self.filepath = filepath
            data = []
            
            with open(filepath, 'r') as f:
                for line in f:
                    line = line.strip()
                    # Skip empty lines and comment lines
                    if not line or line.startswith('#') or line.startswith('//') or line.startswith('%'):
                        continue
                    
                    # Clean separator and split
                    parts = line.replace(',', ' ').replace(';', ' ').split()
                    if not parts:
                        continue
                    
                    try:
                        row = [float(p) for p in parts]
                        data.append(row)
                    except ValueError:
                        # Skip headers or lines that can't be converted to float
                        continue
            
            if not data:
                raise ValueError("No numeric data found in the file.")

            data = np.array(data, dtype=np.float64)
            
            if data.ndim == 1:
                # 1D array: assume raw signal data with constant sampling rate
                self.raw_signal = data
                fs = self.parameters["sample_rate"]
                self.raw_time = np.arange(len(data)) / fs
            elif data.ndim == 2 and data.shape[1] >= 2:
                # 2D array: column 0 is time/voltage, column 1 is signal amplitude
                self.raw_time = data[:, 0]
                self.raw_signal = data[:, 1]
            elif data.ndim == 2 and data.shape[1] == 1:
                # Single column array
                self.raw_signal = data[:, 0]
                fs = self.parameters["sample_rate"]
                self.raw_time = np.arange(len(self.raw_signal)) / fs
            else:
                raise ValueError(f"Invalid data shape: {data.shape}")

            self.processed_signal = self.raw_signal.copy()
            
            # Extract basic metadata
            self.metadata = {
                "Filename": filepath.split('/')[-1],
                "Data Points": len(self.raw_signal),
                "Sample Rate (Hz)": self.parameters["sample_rate"] if data.ndim == 1 or data.shape[1] == 1 else "Variable/Parsed",
                "Duration (s)": f"{self.raw_time[-1] - self.raw_time[0]:.6f}" if len(self.raw_time) > 1 else "0"
            }
            
            self.data_loaded.emit(filepath)
            self.process_data()
            
        except Exception as e:
            self.error_occurred.emit(f"Failed to load file: {str(e)}")

    def update_parameters(self, new_params: dict):
        """Updates parameters and runs data processing if data is present."""
        self.parameters.update(new_params)
        self.parameters_changed.emit(self.parameters)
        if len(self.raw_signal) > 0:
            self.process_data()

    def process_data(self):
        """Applies baseline correction, denoising, and physics parameter extraction."""
        if len(self.raw_signal) == 0:
            return
            
        import time
        start_time = time.perf_counter()
        
        try:
            # 1. Start with raw signal copy
            working_signal = self.raw_signal.copy()
            
            # 2. Apply Baseline Correction (Thermal Drift Removal)
            baseline_type = self.parameters.get("baseline_correct", "None")
            if baseline_type == "Polynomial":
                deg = int(self.parameters.get("baseline_poly_deg", 3))
                working_signal = baseline_correct_poly(working_signal, deg)
            elif baseline_type == "Moving Median":
                window = int(self.parameters.get("baseline_median_window", 201))
                working_signal = baseline_correct_median(working_signal, window)
                
            # 3. Apply Denoising Filter
            filter_type = self.parameters.get("filter_type", "None")
            
            if filter_type == "None":
                self.processed_signal = working_signal
                
            elif filter_type == "Moving Average":
                window = int(self.parameters.get("ma_window", 10))
                if window <= 1:
                    self.processed_signal = working_signal
                else:
                    self.processed_signal = np.convolve(
                        working_signal, np.ones(window)/window, mode='same'
                    )
                    
            elif filter_type in ["Lowpass", "Highpass"]:
                fs = self.parameters.get("sample_rate", 1000.0)
                cutoff = self.parameters.get("cutoff_freq", 50.0)
                order = int(self.parameters.get("filter_order", 2))
                
                try:
                    from scipy.signal import butter, filtfilt
                    
                    nyq = 0.5 * fs
                    if cutoff >= nyq:
                        cutoff = nyq - 0.001
                    if cutoff <= 0:
                        cutoff = 0.001
                        
                    normal_cutoff = cutoff / nyq
                    b, a = butter(order, normal_cutoff, btype=filter_type.lower(), analog=False)
                    self.processed_signal = filtfilt(b, a, working_signal)
                except ImportError:
                    window = max(2, int(fs / (cutoff + 1e-5)))
                    self.processed_signal = np.convolve(
                        working_signal, np.ones(window)/window, mode='same'
                    )
                    
            elif filter_type == "Wavelet Denoising":
                wavelet = self.parameters.get("wavelet_type", "db4")
                mode = self.parameters.get("wavelet_mode", "soft")
                th_type = self.parameters.get("wavelet_threshold", "universal")
                
                self.processed_signal = wavelet_denoise(
                    working_signal,
                    wavelet=wavelet,
                    mode=mode,
                    threshold_type=th_type
                )
                
            elif filter_type == "EMD Filter":
                max_imfs = int(self.parameters.get("emd_max_imfs", 6))
                exclude_str = self.parameters.get("emd_exclude_imfs", "")
                
                exclude_indices = []
                if exclude_str:
                    try:
                        exclude_indices = [int(i.strip()) for i in exclude_str.split(',') if i.strip() != '']
                    except ValueError:
                        pass
                
                imfs, r = empirical_mode_decomposition(working_signal, max_imfs=max_imfs)
                self.processed_signal = reconstruct_emd(imfs, r, exclude_indices)
                
            else:
                self.processed_signal = working_signal
                
            processing_duration = time.perf_counter() - start_time
            self.data_processed.emit(processing_duration)
            
            # 4. Perform Physics Parameter Extraction
            analysis_type = self.parameters.get("analysis_type", "None")
            if analysis_type == "Schottky Fit":
                temp = float(self.parameters.get("schottky_temp", 300.0))
                area = float(self.parameters.get("schottky_area", 1e-8))
                rich = float(self.parameters.get("schottky_richardson", 120.0))
                
                fit_res = fit_schottky(
                    self.raw_time,
                    self.processed_signal,
                    temp=temp,
                    area_cm2=area,
                    richardson_a_cm2_k2=rich
                )
                
                physics_results = {
                    "type": "Schottky Fit",
                    "phi_b": fit_res["phi_b"],
                    "n": fit_res["n"],
                    "i0": fit_res["i0"],
                    "r_squared": fit_res["r_squared"],
                    "fitted_x": self.raw_time,
                    "fitted_y": fit_res["fitted_current"]
                }
                self.physics_extracted.emit(physics_results)
                
            elif analysis_type == "FET Mobility":
                L = float(self.parameters.get("fet_channel_l", 10.0))
                W = float(self.parameters.get("fet_channel_w", 20.0))
                c_ox = float(self.parameters.get("fet_c_ox", 1.15e-7))
                vd = float(self.parameters.get("fet_vd", 0.1))
                
                mob_res = extract_mobility(
                    self.raw_time,
                    self.processed_signal,
                    channel_L_um=L,
                    channel_W_um=W,
                    c_ox_f_cm2=c_ox,
                    vd_v=vd
                )
                
                physics_results = {
                    "type": "FET Mobility",
                    "gm_max": mob_res["gm_max"],
                    "vg_at_max_gm": mob_res["vg_at_max_gm"],
                    "mobility": mob_res["mobility"],
                    "gm_curve": mob_res["gm_curve"],
                    "vg_fit": mob_res["vg_fit"]
                }
                self.physics_extracted.emit(physics_results)
                
            else:
                self.physics_extracted.emit({"type": "None"})
                
        except Exception as e:
            self.processed_signal = self.raw_signal.copy()
            processing_duration = time.perf_counter() - start_time
            self.data_processed.emit(processing_duration)
            self.error_occurred.emit(f"Denoising/Fitting error: {str(e)}")
