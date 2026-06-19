import os
import json
import csv
import numpy as np
from typing import Dict, Any, Optional

# Ensure Matplotlib uses headless 'Agg' backend BEFORE importing pyplot
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def apply_preset_style(preset: str, custom_params: Optional[Dict[str, Any]] = None):
    """
    Configures Matplotlib global rcParams to match journal publication standards.
    """
    # Reset styles to defaults
    plt.rcdefaults()
    
    # Base configuration for publication quality
    plt.rcParams['svg.fonttype'] = 'none'  # Keep text as text paths in SVG
    plt.rcParams['pdf.fonttype'] = 42      # Use TrueType fonts in PDF (Nature requirement)
    
    # Tick marks pointing inward
    plt.rcParams['xtick.direction'] = 'in'
    plt.rcParams['ytick.direction'] = 'in'
    plt.rcParams['xtick.top'] = True
    plt.rcParams['ytick.right'] = True
    
    # Custom parameter overrides
    font_size = 8.0
    label_size = 9.0
    line_width = 1.0
    font_family = 'sans-serif'
    font_name = 'Arial'
    
    if preset == "Nature Style":
        # Nature: Helvetica/Arial, thin lines, clean look, no grids
        font_family = 'sans-serif'
        font_name = 'Arial' # Arial is standard fallback for Helvetica on Windows/Mac
        font_size = 7.0
        label_size = 8.0
        line_width = 0.75
        plt.rcParams['axes.grid'] = False
        plt.rcParams['axes.spines.top'] = True
        plt.rcParams['axes.spines.right'] = True
        
    elif preset == "APS Style":
        # American Physical Society: Times New Roman, inward ticks, slightly thicker lines
        font_family = 'serif'
        font_name = 'Times New Roman'
        font_size = 8.0
        label_size = 9.0
        line_width = 1.0
        plt.rcParams['axes.grid'] = False
        
    elif preset == "Custom" and custom_params:
        font_size = float(custom_params.get("font_size", 8.0))
        label_size = float(custom_params.get("label_size", 9.0))
        line_width = float(custom_params.get("line_width", 1.0))
        font_family = custom_params.get("font_family", "sans-serif")
        font_name = custom_params.get("font_name", "Arial")
        plt.rcParams['axes.grid'] = custom_params.get("show_grid", False)
        
    # Apply resolved fonts and sizes
    plt.rcParams['font.family'] = font_family
    if font_family == 'sans-serif':
        plt.rcParams['font.sans-serif'] = [font_name, 'Arial', 'Helvetica']
    else:
        plt.rcParams['font.serif'] = [font_name, 'Times New Roman', 'DejaVu Serif']
        
    plt.rcParams['font.size'] = font_size
    plt.rcParams['axes.labelsize'] = label_size
    plt.rcParams['xtick.labelsize'] = font_size
    plt.rcParams['ytick.labelsize'] = font_size
    plt.rcParams['axes.linewidth'] = line_width
    plt.rcParams['lines.linewidth'] = line_width

def export_publication_figure(
    img_filepath: str,
    x_raw: np.ndarray,
    y_raw: np.ndarray,
    x_proc: np.ndarray,
    y_proc: np.ndarray,
    x_fit: Optional[np.ndarray] = None,
    y_fit: Optional[np.ndarray] = None,
    xlabel: str = "Time (s)",
    ylabel: str = "Amplitude (V)",
    fit_label: str = "Fitting Curve",
    style_preset: str = "Nature Style",
    width_mode: str = "Single Column (89mm)",
    custom_params: Optional[Dict[str, Any]] = None,
    metadata: Optional[Dict[str, Any]] = None
) -> str:
    """
    Generates and saves a publication-ready vector/raster figure matching journal specifications,
    accompanied by raw data and model fitting metadata.
    
    Args:
        img_filepath: Destination image file path (.pdf, .svg, .png).
        x_raw: Raw signal X coordinates.
        y_raw: Raw signal Y coordinates.
        x_proc: Processed signal X coordinates.
        y_proc: Processed signal Y coordinates.
        x_fit: Fitting model X coordinates (optional).
        y_fit: Fitting model Y coordinates (optional).
        xlabel: Label for X axes.
        ylabel: Label for Y axes.
        fit_label: Legend entry for fitting curves.
        style_preset: "Nature Style", "APS Style", or "Custom".
        width_mode: "Single Column (89mm)" or "Double Column (183mm)".
        custom_params: Styling options dictionary (used for Custom style).
        metadata: Extraction parameter metadata dictionary.
        
    Returns:
        str: Success message.
    """
    # 1. Calculate Dimensions (mm to inches)
    if width_mode == "Single Column (89mm)":
        width_inch = 89.0 / 25.4 # 3.50 inches
    elif width_mode == "Double Column (183mm)":
        width_inch = 183.0 / 25.4 # 7.20 inches
    else:
        width_inch = 89.0 / 25.4
        
    # Standard Golden Ratio height
    height_inch = width_inch / 1.35
    
    # 2. Apply Styles
    apply_preset_style(style_preset, custom_params)
    
    # 3. Create Stacked Subplots (Raw top, Processed bottom)
    fig, (ax_top, ax_bottom) = plt.subplots(
        2, 1, 
        figsize=(width_inch, height_inch), 
        sharex=True,
        gridspec_kw={'hspace': 0.15}
    )
    
    # Define color palette based on preset
    raw_color = '#bbbbbb' # Light grey for background raw data
    proc_color = '#1f77b4' # Publication blue
    fit_color = '#d62728'  # Publication red
    
    if style_preset == "Nature Style":
        proc_color = '#006699'
        fit_color = '#cc3333'
    elif style_preset == "APS Style":
        proc_color = 'black'
        fit_color = 'red'
    elif style_preset == "Custom" and custom_params:
        proc_color = custom_params.get("proc_color", '#1f77b4')
        fit_color = custom_params.get("fit_color", '#d62728')
        raw_color = custom_params.get("raw_color", '#bbbbbb')
        
    # Plot Subplot A: Raw Data
    ax_top.plot(x_raw, y_raw, color=raw_color, label='Raw Signal', alpha=0.8, linewidth=0.5)
    ax_top.set_ylabel(ylabel)
    ax_top.legend(loc='upper right', frameon=False)
    ax_top.text(0.02, 0.9, 'a', transform=ax_top.transAxes, fontweight='bold', fontsize=10, va='top')
    
    # Plot Subplot B: Processed Data + Optional Fit
    ax_bottom.plot(x_proc, y_proc, color=proc_color, label='Processed', linewidth=0.8)
    
    if x_fit is not None and y_fit is not None:
        ax_bottom.plot(x_fit, y_fit, color=fit_color, linestyle='--', label=fit_label, linewidth=1.0)
        
    ax_bottom.set_xlabel(xlabel)
    ax_bottom.set_ylabel(ylabel)
    ax_bottom.legend(loc='upper right', frameon=False)
    ax_bottom.text(0.02, 0.9, 'b', transform=ax_bottom.transAxes, fontweight='bold', fontsize=10, va='top')
    
    # Save the figure
    dpi = 300
    if custom_params:
        try:
            dpi = int(custom_params.get("dpi", 300))
        except ValueError:
            pass
            
    fig.savefig(img_filepath, dpi=dpi, bbox_inches='tight')
    plt.close(fig)
    
    # 4. Save Metadata as JSON alongside the image
    base_path, _ = os.path.splitext(img_filepath)
    json_path = base_path + "_metadata.json"
    csv_path = base_path + "_data.csv"
    
    meta_payload = {
        "style_preset": style_preset,
        "width_mode": width_mode,
        "dpi": dpi,
        "fitting_results": metadata if metadata else {}
    }
    
    with open(json_path, 'w') as jf:
        json.dump(meta_payload, jf, indent=4)
        
    # 5. Save Data columns as CSV alongside the image
    # Align lengths by interpolation if needed
    with open(csv_path, 'w', newline='') as cf:
        writer = csv.writer(cf)
        
        # Write metadata comments at the top of the CSV
        writer.writerow(["# NanoSignal Pro Exported Measurement Data"])
        writer.writerow([f"# Style: {style_preset}, Width Mode: {width_mode}"])
        if metadata:
            for k, v in metadata.items():
                if not isinstance(v, (np.ndarray, list)):
                    writer.writerow([f"# {k}: {v}"])
                    
        # Write columns
        writer.writerow(["Voltage_Time", "Raw_Signal", "Processed_Signal", "Fitted_Signal"])
        
        # Determine output length
        length = len(x_proc)
        for idx in range(length):
            x_val = x_proc[idx]
            raw_val = np.interp(x_val, x_raw, y_raw)
            proc_val = y_proc[idx]
            
            fit_val = "N/A"
            if x_fit is not None and y_fit is not None:
                # Interpolate fit curve if it has different length
                fit_val = np.interp(x_val, x_fit, y_fit)
                
            writer.writerow([x_val, raw_val, proc_val, fit_val])
            
    return f"Export completed successfully:\n- Image: {img_filepath}\n- JSON Meta: {json_path}\n- CSV Data: {csv_path}"
