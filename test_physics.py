import numpy as np
import sys
from models.physics_engine import fit_schottky, extract_mobility

# Constants used in physics
Q_E = 1.602176634e-19
K_B = 1.380649e-23

def test_schottky_barrier_extraction():
    print("Testing Schottky Barrier Height Fitting...")
    # Setup theoretical parameters
    temp = 300.0
    area = 1.0e-8  # cm^2
    richardson = 120.0  # A/(cm^2*K^2)
    
    true_phi_b = 0.65  # eV
    true_n = 1.30      # dimensionless
    
    vt = (K_B * temp) / Q_E
    i0 = area * richardson * (temp ** 2) * np.exp(-true_phi_b / vt)
    
    v = np.linspace(-0.2, 0.4, 100)
    # Generate clean current
    i_clean = i0 * (np.exp(v / (true_n * vt)) - 1.0)
    # Add small noise (1% of peak current or tiny offset)
    noise = np.random.normal(0, i0 * 0.05, len(v))
    i_noisy = i_clean + noise
    
    # Run fit
    results = fit_schottky(v, i_noisy, temp=temp, area_cm2=area, richardson_a_cm2_k2=richardson)
    
    print(f"  True Phi_B: {true_phi_b} eV, Fitted Phi_B: {results['phi_b']:.4f} eV")
    print(f"  True n: {true_n}, Fitted n: {results['n']:.4f}")
    print(f"  R-squared: {results['r_squared']:.4f}")
    
    # Assert errors are small
    assert abs(results['phi_b'] - true_phi_b) < 0.02, "Schottky Barrier Height extraction error too high"
    assert abs(results['n'] - true_n) < 0.05, "Ideality factor extraction error too high"
    assert results['r_squared'] > 0.95, "Schottky fit R-squared should be high"
    print("Schottky Fitting passed!")

def test_mobility_extraction():
    print("Testing FET Mobility Extraction...")
    # Parameters
    L = 10.0      # um
    W = 20.0      # um
    c_ox = 1.15e-7 # F/cm^2 (300nm SiO2)
    vd = 0.1      # V
    
    true_mu = 50.0 # cm^2/(V*s)
    
    # Generate transfer curve Id-Vg
    # Linear region approximation: Id = mu * C_ox * (W/L) * Vd * (Vg - Vth)
    # Let's model a smooth turn-on with a sigmoid function
    vg = np.linspace(-10, 10, 200)
    vth = 1.0 # threshold voltage
    
    # Id = Id_max * (1 / (1 + exp(-k*(Vg - Vth))))
    # Max slope (transconductance) of a sigmoid is k * Id_max / 4
    # Let's design k so that transconductance gm matches what we expect for true_mu:
    # gm_max = true_mu * (W/L) * C_ox * Vd = 50 * (20/10) * 1.15e-7 * 0.1 = 1.15e-6 A/V
    expected_gm_max = true_mu * (W / L) * c_ox * vd
    
    # sigmoid: id = gm_max * 4 * (1 / (1 + exp(-(Vg-vth))))  -> max slope is gm_max
    # Note that derivative of 1/(1+e^-x) is e^-x / (1+e^-x)^2, which is 1/4 at x=0.
    # Therefore, id = expected_gm_max * 4.0 * (1.0 / (1.0 + np.exp(-(vg - vth))))
    id_clean = expected_gm_max * 4.0 * (1.0 / (1.0 + np.exp(-(vg - vth))))
    
    # Add noise
    noise = np.random.normal(0, expected_gm_max * 0.02, len(vg))
    id_noisy = id_clean + noise
    
    results = extract_mobility(vg, id_noisy, channel_L_um=L, channel_W_um=W, c_ox_f_cm2=c_ox, vd_v=vd)
    
    print(f"  Expected gm_max: {expected_gm_max:.4e} A/V, Calculated gm_max: {results['gm_max']:.4e} A/V")
    print(f"  True Mobility: {true_mu} cm^2/(V*s), Extracted Mobility: {results['mobility']:.4f} cm^2/(V*s)")
    
    # Assert errors are small
    # Due to noise and Savitzky-Golay filtering smoothing, calculated gm_max might be slightly smaller
    assert abs(results['mobility'] - true_mu) / true_mu < 0.10, "Mobility extraction error too high"
    print("Mobility Extraction passed!")

if __name__ == '__main__':
    try:
        test_schottky_barrier_extraction()
        print("-" * 40)
        test_mobility_extraction()
        print("-" * 40)
        print("ALL PHYSICS TESTS PASSED SUCCESSFULLY!")
    except AssertionError as e:
        print(f"TEST FAILED: {str(e)}")
        sys.exit(1)
