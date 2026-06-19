import numpy as np
import scipy.signal as signal
from scipy.optimize import curve_fit
from typing import Dict, Tuple, Any

# Physical Constants
Q_E = 1.602176634e-19   # Elementary charge (C)
K_B = 1.380649e-23     # Boltzmann constant (J/K)

def fit_schottky(
    v: np.ndarray,
    i: np.ndarray,
    temp: float = 300.0,
    area_cm2: float = 1e-8,
    richardson_a_cm2_k2: float = 120.0
) -> dict:
    """
    Fits an experimental I-V curve to the Thermionic Emission Model in logarithmic space
    to extract the Schottky Barrier Height (Phi_B) and the ideality factor (n).
    
    Thermionic Emission Model:
        I = I_0 * [exp(q*V / (n*k_B*T)) - 1]
        where I_0 = A * A* * T^2 * exp(-q*Phi_B / (k_B*T))
        
    Logarithmic Fitting Formulation:
        ln(|I|) = ln(I_0 * |exp(q*V / (n*k_B*T)) - 1|)
        This form spans multiple decades of current and stabilizes non-linear least squares.
        
    Args:
        v: Voltage array (V).
        i: Current array (A).
        temp: Device measurement temperature (K).
        area_cm2: Device contact junction area (cm^2).
        richardson_a_cm2_k2: Richardson constant (A/(cm^2*K^2)). Default 120 (free electrons).
        
    Returns:
        dict: Extracted parameters:
            - 'phi_b': Schottky Barrier Height (eV)
            - 'n': Ideality factor (dimensionless)
            - 'i0': Saturation current (A)
            - 'r_squared': R^2 fitting quality statistic
            - 'fitted_current': Model predicted current curve matching input V (A)
    """
    # 1. Pre-process and sanitize data
    v = np.asarray(v, dtype=np.float64)
    i = np.asarray(i, dtype=np.float64)
    vt = (K_B * temp) / Q_E  # Thermal voltage (~0.0259V at 300K)
    
    # Filter for forward bias data (V > 4*Vt and I > 0) to avoid selection bias and log-spikes
    fit_mask = (v > 4.0 * vt) & (i > 1e-35)
    v_fit = v[fit_mask]
    i_fit = i[fit_mask]
    
    if len(v_fit) < 4:
        raise ValueError("Insufficient forward-bias data points for Schottky fitting.")
        
    # 2. Compute Initial Guesses via Linear Fit on the forward bias region (V > 3*Vt)
    fw_mask = (v_fit > 3.0 * vt)
    
    phi_b_init = 0.5  # eV fallback
    n_init = 1.5      # fallback
    
    if np.sum(fw_mask) >= 3:
        v_fw = v_fit[fw_mask]
        ln_i_fw = np.log(i_fit[fw_mask])
        
        # Fit a line: ln(I) = slope * V + intercept
        slope, intercept = np.polyfit(v_fw, ln_i_fw, 1)
        
        # Calculate initial guesses
        if slope > 0:
            n_init = 1.0 / (slope * vt)
            # Clip n to a realistic initial range
            n_init = np.clip(n_init, 1.0, 10.0)
            
            i0_init = np.exp(intercept)
            richardson_term = area_cm2 * richardson_a_cm2_k2 * (temp ** 2)
            if richardson_term > 0 and i0_init > 0:
                phi_b_init = -vt * np.log(i0_init / richardson_term)
                phi_b_init = np.clip(phi_b_init, 0.05, 2.5)

    # 3. Define Stable Log-Space Model Function
    def log_schottky_model(V, phi_b, n):
        i0 = area_cm2 * richardson_a_cm2_k2 * (temp ** 2) * np.exp(-phi_b / vt)
        arg = V / (n * vt)
        
        # Element-wise evaluation to avoid overflow in exp
        val = np.zeros_like(V)
        for idx, x in enumerate(arg):
            if x > 80.0:
                val[idx] = np.log(i0) + x + np.log1p(-np.exp(-x))
            else:
                # V > 0, so x >= 0. exp(x) - 1 is positive and safe
                val[idx] = np.log(i0 * (np.exp(x) - 1.0) + 1e-35)
        return val

    # 4. Perform Non-linear Least Squares Fit on forward bias data
    y_data = np.log(i_fit)
    
    # Set bounds: phi_b in [0.01, 3.0] eV, n in [0.5, 100.0]
    bounds = ([0.01, 0.5], [3.0, 100.0])
    p0 = [phi_b_init, n_init]
    
    try:
        popt, pcov = curve_fit(log_schottky_model, v_fit, y_data, p0=p0, bounds=bounds, maxfev=5000)
        phi_b_fit, n_fit = popt
    except Exception:
        phi_b_fit, n_fit = phi_b_init, n_init
        
    # 5. Compute Fitted Current and Statistics
    # For full reconstruction, handle negative voltages as well
    def full_reconstruction_model(V, phi_b, n):
        i0 = area_cm2 * richardson_a_cm2_k2 * (temp ** 2) * np.exp(-phi_b / vt)
        arg = V / (n * vt)
        val = np.zeros_like(V)
        for idx, x in enumerate(arg):
            if x > 80.0:
                val[idx] = i0 * np.exp(x)
            elif x < -80.0:
                val[idx] = -i0
            else:
                val[idx] = i0 * (np.exp(x) - 1.0)
        return val

    fitted_i = full_reconstruction_model(v, phi_b_fit, n_fit)
    
    # Compute R-squared of the fit in log space on the fitted forward-bias data
    y_fit_valid = log_schottky_model(v_fit, phi_b_fit, n_fit)
    ss_res = np.sum((y_data - y_fit_valid) ** 2)
    ss_tot = np.sum((y_data - np.mean(y_data)) ** 2)
    r_squared = 1.0 - (ss_res / ss_tot) if ss_tot > 0 else 0.0
    
    i0_fit = area_cm2 * richardson_a_cm2_k2 * (temp ** 2) * np.exp(-phi_b_fit / vt)
    
    return {
        "phi_b": float(phi_b_fit),
        "n": float(n_fit),
        "i0": float(i0_fit),
        "r_squared": float(r_squared),
        "fitted_current": fitted_i
    }


def extract_mobility(
    vg: np.ndarray,
    id_a: np.ndarray,
    channel_L_um: float = 10.0,
    channel_W_um: float = 20.0,
    c_ox_f_cm2: float = 1.15e-7, # Gate oxide capacitance per unit area
    vd_v: float = 0.1
) -> dict:
    """
    Extracts the Field-Effect Mobility (mu_FE) from a 2D FET transfer curve (Id-Vg).
    
    Methodology:
        1. Resamples Vg and Id to a uniform grid if non-uniform.
        2. Calculates the transconductance curve (gm = dId / dVg) using a
           noise-tolerant Savitzky-Golay numerical derivative filter.
        3. Identifies max transconductance: gm_max = max(|dId / dVg|).
        4. Calculates mobility using:
           mu_FE = gm_max * (L / (W * C_ox * Vd))
           
    Units:
        If Id is in (A), Vg in (V), L & W in matching units (e.g. micrometers),
        C_ox in (F/cm^2), and Vd in (V), the resulting mobility is in (cm^2 / (V*s)).
        
    Args:
        vg: Gate voltage array (V).
        id_a: Drain current array (A).
        channel_L_um: Channel length (e.g., micrometers).
        channel_W_um: Channel width (e.g., micrometers).
        c_ox_f_cm2: Oxide capacitance per unit area (F/cm^2).
                   e.g., 300nm SiO2 capacitance is ~ 1.15e-7 F/cm^2.
        vd_v: Drain voltage (V).
        
    Returns:
        dict: Parameters:
            - 'gm_max': Peak transconductance (A/V)
            - 'vg_at_max_gm': Gate voltage at maximum transconductance (V)
            - 'mobility': Field-effect mobility (cm^2 / (V*s))
            - 'gm_curve': Full calculated transconductance array (A/V)
    """
    vg = np.asarray(vg, dtype=np.float64)
    id_a = np.asarray(id_a, dtype=np.float64)
    
    if len(vg) < 5:
        raise ValueError("Insufficient data points for mobility extraction.")
        
    # 1. Handle non-uniform spacing by interpolating to a uniform grid
    diffs = np.diff(vg)
    is_uniform = np.allclose(diffs, diffs[0], rtol=1e-3)
    
    if not is_uniform:
        # Interpolate to 500 uniformly spaced points
        vg_fit = np.linspace(vg.min(), vg.max(), 500)
        id_fit = np.interp(vg_fit, vg, id_a)
    else:
        vg_fit = vg
        id_fit = id_a
        
    delta_vg = vg_fit[1] - vg_fit[0]
    
    # 2. Savitzky-Golay filter for numerical derivative (dId/dVg)
    # Window length must be odd and less than array size. 
    # Use 15 as max to avoid excessive peak attenuation (smoothing bias).
    window_len = min(15, (len(vg_fit) // 10) * 2 + 1)
    if window_len < 5:
        window_len = 5
        
    # Fit quadratic polynomial to local window and compute derivative (deriv=1)
    gm_curve = signal.savgol_filter(
        id_fit,
        window_length=window_len,
        polyorder=2,
        deriv=1,
        delta=delta_vg
    )
    
    # 3. Find maximum gm
    abs_gm = np.abs(gm_curve)
    max_idx = np.argmax(abs_gm)
    gm_max = abs_gm[max_idx]
    vg_max_gm = vg_fit[max_idx]
    
    # 4. Calculate Field-Effect Mobility (cm^2 / (V*s))
    # mu_FE = gm_max * L / (W * C_ox * Vd)
    if channel_W_um <= 0 or c_ox_f_cm2 <= 0 or vd_v == 0:
        mobility = 0.0
    else:
        mobility = gm_max * (channel_L_um / (channel_W_um * c_ox_f_cm2 * abs(vd_v)))
        
    # If we interpolated, we should project gm_curve back or return uniform coordinates
    return {
        "gm_max": float(gm_max),
        "vg_at_max_gm": float(vg_max_gm),
        "mobility": float(mobility),
        "gm_curve": gm_curve,
        "vg_fit": vg_fit
    }
