import numpy as np
import sys
from models.signal_processor import wavelet_denoise, empirical_mode_decomposition, reconstruct_emd, baseline_correct_poly, baseline_correct_median

def test_wavelet_denoising():
    print("Testing Wavelet Denoising...")
    t = np.linspace(0, 1, 1000)
    clean = np.sin(2 * np.pi * 5 * t)
    noise = np.random.normal(0, 0.5, len(t))
    noisy = clean + noise
    
    denoised_universal = wavelet_denoise(noisy, wavelet='db4', threshold_type='universal', mode='soft')
    denoised_minimax = wavelet_denoise(noisy, wavelet='db4', threshold_type='minimax', mode='soft')
    
    # Calculate Mean Squared Errors
    mse_noisy = np.mean((noisy - clean) ** 2)
    mse_denoised_univ = np.mean((denoised_universal - clean) ** 2)
    mse_denoised_mini = np.mean((denoised_minimax - clean) ** 2)
    
    print(f"  Noisy MSE: {mse_noisy:.4f}")
    print(f"  Denoised (Universal) MSE: {mse_denoised_univ:.4f}")
    print(f"  Denoised (Minimax) MSE: {mse_denoised_mini:.4f}")
    
    assert mse_denoised_univ < mse_noisy, "Universal wavelet denoising should reduce noise power"
    assert mse_denoised_mini < mse_noisy, "Minimax wavelet denoising should reduce noise power"
    print("Wavelet Denoising passed!")

def test_emd():
    print("Testing Empirical Mode Decomposition (EMD)...")
    t = np.linspace(0, 1, 1000)
    # Signal with a fast sine, slow sine and a trend
    fast_sine = np.sin(2 * np.pi * 30 * t)
    slow_sine = np.sin(2 * np.pi * 3 * t)
    trend = 2.0 * t
    x = fast_sine + slow_sine + trend
    
    imfs, residual = empirical_mode_decomposition(x, max_imfs=4, max_sift_iterations=8)
    
    print(f"  Extracted {len(imfs)} IMFs and 1 Residual")
    
    # Check reconstruction property: sum(IMFs) + residual == original signal
    reconstructed = reconstruct_emd(imfs, residual, exclude_imf_indices=[])
    reconstruction_error = np.max(np.abs(reconstructed - x))
    print(f"  Reconstruction Max Abs Error: {reconstruction_error:.4e}")
    
    assert reconstruction_error < 1e-10, "EMD reconstruction should match the original signal"
    print("EMD passed!")

def test_baseline_correction():
    print("Testing Baseline Correction...")
    t = np.linspace(0, 1, 1000)
    # Peak transient (piezotronic style)
    peak = np.zeros_like(t)
    peak[450:550] = 5.0 * np.exp(-((t[450:550] - 0.5)/0.03)**2)
    
    # Slow drift
    drift = 1.5 * t**2 - 0.8 * t
    
    x = peak + drift
    
    # Robust Polynomial correction
    corrected_poly = baseline_correct_poly(x, deg=2, iterations=3)
    poly_error = np.max(np.abs(corrected_poly - peak))
    print(f"  Robust Polynomial correction max peak distortion: {poly_error:.4f}")
    
    # Median correction (using window size 301 to ensure it is wider than the transient peak)
    corrected_median = baseline_correct_median(x, window_size=301)
    median_error = np.max(np.abs(corrected_median - peak))
    print(f"  Median correction max peak distortion: {median_error:.4f}")
    
    assert poly_error < 0.15, f"Robust polynomial correction should remove quadratic drift with very low distortion, got {poly_error:.4f}"
    assert median_error < 0.25, f"Median correction should remove drift with low peak distortion, got {median_error:.4f}"
    print("Baseline Correction passed!")

if __name__ == '__main__':
    try:
        test_wavelet_denoising()
        print("-" * 40)
        test_emd()
        print("-" * 40)
        test_baseline_correction()
        print("-" * 40)
        print("ALL TESTS PASSED SUCCESSFULLY!")
    except AssertionError as e:
        print(f"TEST FAILED: {str(e)}")
        sys.exit(1)
