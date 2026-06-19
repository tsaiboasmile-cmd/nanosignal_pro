import numpy as np

def generate():
    # 100,000 points (substantial but fits in memory and processes quickly)
    fs = 1000.0  # Sample rate 1000 Hz
    duration = 100.0 # seconds
    t = np.arange(0, duration, 1/fs)
    
    # 5 Hz primary physical signal + 120 Hz high frequency power line interference + random Gaussian noise
    clean = 2.0 * np.sin(2 * np.pi * 5 * t)
    noise_hf = 0.5 * np.sin(2 * np.pi * 120 * t)
    noise_rand = np.random.normal(0, 0.3, len(t))
    signal = clean + noise_hf + noise_rand
    
    # Save as 2-column CSV (Time, Signal)
    filepath = '/Users/wuxiaoxun/.gemini/antigravity/scratch/nanosignal_pro/sample_data.csv'
    data = np.column_stack((t, signal))
    np.savetxt(filepath, data, delimiter=',', header='Time,Signal', comments='')
    print(f"Sample data generated at: {filepath}")

if __name__ == '__main__':
    generate()
