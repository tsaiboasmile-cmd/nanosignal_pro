import os
import numpy as np
import sys
from models.plot_exporter import export_publication_figure

def test_export_routine():
    print("Testing plot export routine...")
    # Generate mock data
    x_raw = np.linspace(0, 10, 100)
    y_raw = np.sin(x_raw) + np.random.normal(0, 0.1, 100)
    
    x_proc = x_raw
    y_proc = np.sin(x_raw)
    
    x_fit = x_raw
    y_fit = np.sin(x_raw) * 0.95
    
    # Metadata
    metadata = {
        "phi_b": 0.65,
        "n": 1.3,
        "mobility": 50.0,
        "method": "Schottky Fit"
    }
    
    output_pdf = "test_export_figure.pdf"
    
    # Run exporter
    msg = export_publication_figure(
        img_filepath=output_pdf,
        x_raw=x_raw,
        y_raw=y_raw,
        x_proc=x_proc,
        y_proc=y_proc,
        x_fit=x_fit,
        y_fit=y_fit,
        xlabel="Bias Voltage (V)",
        ylabel="Current (A)",
        fit_label="Thermionic Fit",
        style_preset="Nature Style",
        width_mode="Single Column (89mm)",
        metadata=metadata
    )
    
    print(msg)
    
    # Verify outputs
    base_path, _ = os.path.splitext(output_pdf)
    json_path = base_path + "_metadata.json"
    csv_path = base_path + "_data.csv"
    
    assert os.path.exists(output_pdf), "PDF figure file was not created!"
    assert os.path.exists(json_path), "JSON metadata file was not created!"
    assert os.path.exists(csv_path), "CSV data file was not created!"
    
    # Cleanup files
    os.remove(output_pdf)
    os.remove(json_path)
    os.remove(csv_path)
    
    print("Export routine verified and passed!")

if __name__ == '__main__':
    try:
        test_export_routine()
        print("-" * 40)
        print("EXPORT TESTS PASSED SUCCESSFULLY!")
    except AssertionError as e:
        print(f"TEST FAILED: {str(e)}")
        sys.exit(1)
