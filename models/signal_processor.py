import numpy as np
import scipy.signal as signal
from scipy.interpolate import CubicSpline
import scipy.ndimage as ndimage
import pywt
from typing import List, Tuple, Union, Optional

def estimate_noise_std(coefs: List[np.ndarray]) -> float:
    """
    Estimates the noise standard deviation (sigma) from the first-level 
    detail coefficients (high-frequency subband) using Median Absolute Deviation (MAD).
    
    Formula:
        sigma = median(|d_1|) / 0.6745
    
    Args:
        coefs: List of wavelet coefficients from pywt.wavedec, where the last 
               element (coefs[-1]) corresponds to the finest detail subband (d_1).
               
    Returns:
        float: Estimated noise standard deviation.
    """
    # The last element in the wavelet decomposition list contains the d1 detail coefficients
    d1 = coefs[-1]
    mad = np.median(np.abs(d1 - np.median(d1)))
    return mad / 0.6745

def wavelet_denoise(
    x: np.ndarray,
    wavelet: str = 'db4',
    level: Optional[int] = None,
    mode: str = 'soft',
    threshold_type: str = 'universal'
) -> np.ndarray:
    """
    Performs 1D discrete wavelet denoising on the input signal.
    Optimized for removing high-frequency noise and 1/f flicker noise.
    
    Mathematical Rationale:
        1/f noise is spread across multiple scales, but concentrated in lower 
        frequencies. Wavelet decomposition divides the signal into dyadic scales.
        Applying thresholding on detail coefficients effectively suppresses 
        noise while preserving transient signal peaks (sharp wave transitions).
        
    Args:
        x: Input 1D signal array.
        wavelet: Wavelet family name (e.g., 'db4', 'sym8', 'coif3').
        level: Number of decomposition levels. If None, it is calculated automatically.
        mode: Thresholding mode, either 'soft' or 'hard'.
              - 'hard': x if |x| > lambda else 0
              - 'soft': sign(x) * max(0, |x| - lambda)
        threshold_type: Method for computing threshold lambda.
              - 'universal': lambda = sigma * sqrt(2 * ln(N))
              - 'minimax': lambda = sigma * (0.3936 + 0.1829 * log2(N)) [minimax bound approximation]
              
    Returns:
        np.ndarray: Denoised 1D signal.
    """
    if len(x) == 0:
        return x
    
    # Perform Multi-level Discrete Wavelet Decomposition
    coefs = pywt.wavedec(x, wavelet, level=level)
    
    # Estimate noise standard deviation sigma from the finest scale (d1)
    sigma = estimate_noise_std(coefs)
    if sigma < 1e-12:
        return x # Signal has no measurable noise
        
    n = len(x)
    
    # Calculate threshold lambda
    if threshold_type == 'universal':
        threshold = sigma * np.sqrt(2 * np.log(n))
    elif threshold_type == 'minimax':
        # Standard minimax approximation for N > 32
        if n > 32:
            threshold = sigma * (0.3936 + 0.1829 * (np.log2(n)))
        else:
            threshold = sigma * np.sqrt(2 * np.log(n))
    else:
        raise ValueError(f"Unknown threshold_type: {threshold_type}")
        
    # Threshold all detail coefficients (leave approximation coefficients coefs[0] untouched)
    new_coefs = [coefs[0]]
    for detail in coefs[1:]:
        if mode == 'soft':
            # soft thresholding
            thresholded = np.sign(detail) * np.maximum(np.abs(detail) - threshold, 0)
        elif mode == 'hard':
            # hard thresholding
            thresholded = detail * (np.abs(detail) >= threshold)
        else:
            raise ValueError(f"Unknown thresholding mode: {mode}")
        new_coefs.append(thresholded)
        
    # Reconstruct the signal using inverse DWT
    return pywt.waverec(new_coefs, wavelet)[:n]


def empirical_mode_decomposition(
    x: np.ndarray,
    max_imfs: int = 6,
    max_sift_iterations: int = 8
) -> Tuple[List[np.ndarray], np.ndarray]:
    """
    Decomposes a non-linear and non-stationary signal into Intrinsic Mode Functions (IMFs)
    using the sifting algorithm.
    
    Mathematical Rationale:
        EMD decomposes a signal x(t) into a sum of oscillatory components:
            x(t) = sum(IMF_i(t)) + r(t)
        Each IMF satisfies two conditions:
          1. The number of extrema and zero-crossings differs by at most one.
          2. The local mean of the upper and lower envelopes is zero.
        High-frequency components (like noise) are captured in early IMFs (e.g. IMF 0, 1),
        while low-frequency structures (baseline drift) are in later IMFs and the residual r(t).
        
    Args:
        x: Input 1D signal.
        max_imfs: Maximum number of IMFs to extract.
        max_sift_iterations: Sifting iterations per IMF to ensure speed & stability.
        
    Returns:
        Tuple[List[np.ndarray], np.ndarray]: 
            - List of IMFs (from highest frequency to lowest frequency).
            - The final residual trend (r).
    """
    imfs = []
    r = x.copy().astype(np.float64)
    t = np.arange(len(x))
    
    for imf_idx in range(max_imfs):
        h = r.copy()
        
        for sift in range(max_sift_iterations):
            # Find local maxima and minima indices
            max_idx = signal.argrelextrema(h, np.greater)[0]
            min_idx = signal.argrelextrema(h, np.less)[0]
            
            # Stop sifting if there are not enough extrema to form envelopes
            if len(max_idx) < 3 or len(min_idx) < 3:
                break
                
            # Mirror boundary conditions to avoid end-effects (extrapolating envelopes)
            # Prepend/append boundaries for interpolation
            max_t = np.concatenate(([t[0]], t[max_idx], [t[-1]]))
            max_h = np.concatenate(([h[0]], h[max_idx], [h[-1]]))
            
            min_t = np.concatenate(([t[0]], t[min_idx], [t[-1]]))
            min_h = np.concatenate(([h[0]], h[min_idx], [h[-1]]))
            
            try:
                # Interpolate upper and lower envelopes with Cubic Splines
                upper_env = CubicSpline(max_t, max_h)(t)
                lower_env = CubicSpline(min_t, min_h)(t)
            except Exception:
                # Fallback to linear interpolation in case cubic spline fails/is unstable
                upper_env = np.interp(t, max_t, max_h)
                lower_env = np.interp(t, min_t, min_h)
                
            mean_env = (upper_env + lower_env) / 2.0
            h = h - mean_env
            
        imfs.append(h)
        r = r - h
        
        # Check termination condition: residual has too few extrema
        max_idx_r = signal.argrelextrema(r, np.greater)[0]
        min_idx_r = signal.argrelextrema(r, np.less)[0]
        if len(max_idx_r) < 3 or len(min_idx_r) < 3:
            break
            
    return imfs, r

def reconstruct_emd(
    imfs: List[np.ndarray],
    residual: np.ndarray,
    exclude_imf_indices: List[int]
) -> np.ndarray:
    """
    Reconstructs the signal from EMD decomposition while excluding selected IMFs.
    
    Args:
        imfs: List of Intrinsic Mode Functions.
        residual: Final residual trend.
        exclude_imf_indices: List of IMF indices to exclude. If -1 is present,
                             excludes the residual trend.
                             
    Returns:
        np.ndarray: Reconstructed filtered signal.
    """
    reconstructed = np.zeros_like(residual)
    
    # Add IMFs that are not excluded
    for idx, imf in enumerate(imfs):
        if idx not in exclude_imf_indices:
            reconstructed += imf
            
    # Add residual if not excluded
    if -1 not in exclude_imf_indices:
        reconstructed += residual
        
    return reconstructed


def baseline_correct_poly(x: np.ndarray, deg: int = 3, iterations: int = 3) -> np.ndarray:
    """
    Corrects baseline wander by fitting a polynomial of degree `deg` and subtracting it.
    Uses an iterative robust fitting procedure to prevent transient peaks from biasing the baseline estimate.
    
    Mathematical Rationale:
        A standard least-squares polynomial fit is heavily distorted by large transient 
        peaks. By iteratively identifying outliers (peaks) and downweighting them to zero, 
        we ensure that the polynomial is fit only to the true low-frequency baseline drift.
        
    Args:
        x: Input 1D signal.
        deg: Degree of the fitting polynomial.
        iterations: Number of robust refitting iterations.
        
    Returns:
        np.ndarray: Baseline corrected 1D signal.
    """
    if len(x) == 0:
        return x
    t = np.arange(len(x))
    
    # Normalize time axis to [-1, 1] to prevent numerical instability during polyfit
    t_norm = (t - t.mean()) / t.std()
    
    weights = np.ones_like(x)
    
    for _ in range(iterations):
        # Perform weighted polynomial fit
        poly_coeffs = np.polyfit(t_norm, x, deg, w=weights)
        baseline = np.polyval(poly_coeffs, t_norm)
        
        # Calculate residuals and estimate scale using Median Absolute Deviation (MAD)
        residuals = x - baseline
        mad = np.median(np.abs(residuals - np.median(residuals)))
        sigma = mad / 0.6745 if mad > 1e-12 else 1e-12
        
        # Identify outliers (points beyond 2.0 sigma) and set their weights to 0
        outliers = np.abs(residuals) > 2.0 * sigma
        weights = np.ones_like(x)
        weights[outliers] = 0.0
        
        # Keep at least some points to prevent fit failure
        if np.sum(weights) < len(x) * 0.1:
            weights = np.ones_like(x)
            break
            
    # Final fit with robust weights
    poly_coeffs = np.polyfit(t_norm, x, deg, w=weights)
    baseline = np.polyval(poly_coeffs, t_norm)
    return x - baseline


def baseline_correct_median(x: np.ndarray, window_size: int = 201) -> np.ndarray:
    """
    Corrects baseline wander by estimating the baseline using a moving median filter.
    Highly robust against transient spikes.
    
    Mathematical Rationale:
        A moving median filter estimates the local baseline trend while remaining 
        impervious to sharp transient peaks (like piezotronic pulsing). A moving 
        mean filter would smear these spikes, distorting the signal shape.
        
    Args:
        x: Input 1D signal.
        window_size: Window size for the median filter (must be an odd integer).
        
    Returns:
        np.ndarray: Baseline corrected 1D signal.
    """
    if len(x) == 0:
        return x
    # Ensure window size is odd
    if window_size % 2 == 0:
        window_size += 1
        
    # Compute median filter (using fast scipy 1D filter)
    baseline = ndimage.median_filter(x, size=window_size)
    return x - baseline
