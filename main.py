import sys
import time
import numpy as np
import matplotlib.pyplot as plt
from datetime import datetime
import os

from src.materials import Silicon, SiO2, Air
from src.physics import calculate_reflectance, fit_thickness
from src.spectrometer import RealSpectrometer, MockSpectrometer

def optimize_integration_time(spec):
    """
    Automatically finds the best integration time to get ~50,000 counts.
    """
    print("   [Auto-Exposure] Optimizing integration time...")
    current_time_us = 10000 # Start at 10ms (safe low value)
    spec.set_integration_time(current_time_us)
    time.sleep(0.1)
    
    for _ in range(10): # Max 10 iterations
        counts = spec.get_intensities()
        max_c = np.max(counts)
        
        print(f"   Testing {current_time_us/1000:.1f}ms -> Peak: {max_c:.0f}")
        
        if max_c > 60000:
            # Saturated, reduce significantly
            current_time_us = int(current_time_us * 0.5)
        elif max_c < 10000:
            # Very low, increase significantly
            current_time_us = int(current_time_us * 4.0)
        elif max_c < 45000:
            # Moderate, fine tune (linear scaling)
            scale = 50000 / (max_c + 1)
            current_time_us = int(current_time_us * scale)
        else:
            # Good range (45000 - 60000)
            break
            
        # Safety Clamps
        if current_time_us < 1000: current_time_us = 1000
        if current_time_us > 5000000: current_time_us = 5000000
        
        spec.set_integration_time(current_time_us)
        time.sleep(0.1)
        
    print(f"   ✓ Optimized Integration Time: {current_time_us} µs ({current_time_us/1000:.1f} ms)")
    return current_time_us

def main():
    print("="*60)
    print("THIN FILM THICKNESS MEASUREMENT SYSTEM")
    print("Filmetrics-style Workflow")
    print("="*60)

    # ---------------------------------------------------------
    # 0. INITIALIZATION
    # ---------------------------------------------------------
    use_mock = "--mock" in sys.argv
    if use_mock:
        spec = MockSpectrometer()
        print("[INFO] Running in MOCK MODE (Simulation)")
    else:
        try:
            spec = RealSpectrometer()
        except Exception as e:
            print(f"Error: {e}")
            return

    try:
        spec.connect()
        
        # Materials
        si = Silicon()
        sio2 = SiO2()
        
        # ---------------------------------------------------------
        # 1. SETUP (Auto-Exposure)
        # ---------------------------------------------------------
        print("\n" + "="*40)
        print("PHASE 1: CONFIGURATION & AUTO-EXPOSURE")
        print("="*40)
        
        print("We need to find the correct exposure time to avoid saturation.")
        print("   Action: Place your STANDARD SILICON WAFER (Brightest Reference).")
        input("   Press Enter to start Auto-Exposure...")
        
        if use_mock:
            int_time_us = 10000
            print(f"   [Mock] Using default: {int_time_us}us")
        else:
            int_time_us = optimize_integration_time(spec)
            
        spec.set_integration_time(int_time_us)

        # ---------------------------------------------------------
        # 2. BASELINE ACQUISITION (The 3-Step Process)
        # ---------------------------------------------------------
        print("\n" + "="*40)
        print("PHASE 2: BASELINE ACQUISITION")
        print("We will measure: Uncoated Wafer -> Standard Si -> Background")
        print("="*40)

        # Step A: Uncoated Wafer (Sample Base)
        # User calls this "Sample Standard" - the specific substrate type being used.
        print("\n[Step 1/3] SAMPLE STANDARD (UNCOATED WAFER)")
        print("   Action: Place the UNCOATED version of your sample wafer.")
        input("   Press Enter to measure...")
        base_counts = spec.get_intensities()
        print(f"   ✓ Sample Base stored (Max: {np.max(base_counts):.0f})")

        # Step B: Standard Silicon (Pure Si)
        # This is the "Golden" reference for calibration.
        print("\n[Step 2/3] STANDARD SILICON (PURE SI)")
        print("   Action: Place the STANDARD PURE SILICON wafer.")
        input("   Press Enter to measure...")
        std_counts = spec.get_intensities()
        print(f"   ✓ Standard Si stored (Max: {np.max(std_counts):.0f})")

        # Step C: Background (Dark)
        print("\n[Step 3/3] BACKGROUND (DARK)")
        print("   Action: Remove all wafers (Empty) / Block probe.")
        input("   Press Enter to measure...")
        dark_counts = spec.get_intensities()
        max_dark = np.max(dark_counts)
        print(f"   ✓ Background stored (Max: {max_dark:.0f})")
        
        # Ambient Light Check
        if max_dark > 4000:
            print("\n   ⚠️  WARNING: HIGH AMBIENT LIGHT DETECTED!")
            print(f"   The background signal is high (Max: {max_dark:.0f}).")
            print("   This reduces your measurement range and accuracy.")
            print("   >>> Please turn off room lights or cover the setup with a box/cloth.")

        # ---------------------------------------------------------
        # 3. CALIBRATION CALCULATION
        # ---------------------------------------------------------
        print("\n[Processing Baseline...]")
        
        wavelengths = spec.get_wavelengths()
        
        # Theoretical Reflectance of the Standard (Pure Si)
        # We assume the Standard is Bare Si (0nm film)
        r_std_theoretical = calculate_reflectance(wavelengths, 0, sio2, si)
        
        # Denominator: (Standard - Dark)
        # This represents the "System Response" to a known reflectance.
        denom = std_counts - dark_counts
        denom[denom == 0] = 1.0 # Safety
        
        # Optional: Check Sample Base vs Standard
        # If the user's "Uncoated Wafer" is also Si, it should match the Standard.
        base_diff = np.mean(np.abs(base_counts - std_counts))
        print(f"   Info: Sample Base deviates from Standard by avg {base_diff:.1f} counts")
        
        print("   ✓ System Calibrated.")

        # ---------------------------------------------------------
        # 4. MEASUREMENT LOOP
        # ---------------------------------------------------------
        print("\n" + "="*40)
        print("PHASE 3: MEASUREMENT LOOP")
        print("Ready to measure coated films.")
        print("="*40)
        
        sample_idx = 1
        while True:
            print(f"\n--- Sample #{sample_idx} ---")
            print("   Action: Place your COATED SAMPLE.")
            # Ask for optional name
            sample_name = input("   [Optional] Enter sample name (or press Enter to skip): ").strip()
            
            cmd = input("   Press Enter to measure (or type 'exit' to quit): ").strip().lower()
            
            if cmd == 'exit':
                break
            
            # Measure
            sample_counts = spec.get_intensities()
            max_counts = np.max(sample_counts)
            print(f"   ✓ Captured Sample (Max: {max_counts:.0f})")
            
            # Saturation Check
            if max_counts > 64000:
                print("\n   ⚠️  WARNING: NEAR SATURATION!")
                print("   The signal is very high (Max > 64000). Data might be clipped.")
                
                if max_dark > 4000:
                    print(f"   [DIAGNOSIS] High Ambient Light Detected ({max_dark:.0f} counts).")
                    print("   The room light is filling up the sensor, causing it to clip early.")
                    print("   Subtracting the background CANNOT fix this because the data is lost.")
                    print("   >>> SOLUTION: You MUST cover the setup to block room light.")
                else:
                    print("   If the thickness result looks wrong, please RESTART and lower the Integration Time.")
                
            # Calculate Reflectance
            # R_meas = (Sample - Dark) / (Standard - Dark) * R_std_theoretical
            
            numerator = sample_counts - dark_counts
            raw_ratio = numerator / denom
            measured_reflectance = raw_ratio * r_std_theoretical
            
            # Filter Valid Range (400-2000nm as requested)
            valid_mask = (wavelengths >= 400) & (wavelengths <= 2000)
            wl_roi = wavelengths[valid_mask]
            meas_roi = measured_reflectance[valid_mask]
            
            # Fit Thickness
            print("   Fitting model...")
            thickness, mse = fit_thickness(meas_roi, wl_roi, sio2, si, initial_guess_nm=500)
            
            print(f"\n   >>> RESULT: {thickness:.2f} nm (MSE: {mse:.1e})")
            
            # Plot
            best_fit_curve = calculate_reflectance(wl_roi, thickness, sio2, si)
            
            plt.figure(figsize=(10, 6))
            plt.plot(wl_roi, meas_roi * 100, 'b.', label='Measured Data', markersize=2, alpha=0.5)
            plt.plot(wl_roi, best_fit_curve * 100, 'r-', label=f'Best Fit ({thickness:.1f} nm)', linewidth=2)
            
            # Dynamic Title
            title_text = f"Sample #{sample_idx}: {thickness:.1f} nm (MSE: {mse:.1e})"
            if sample_name:
                title_text = f"{sample_name} | {title_text}"
            
            plt.title(title_text)
            plt.xlabel("Wavelength (nm)")
            plt.ylabel("Reflectance (%)")
            plt.legend()
            plt.grid(True, alpha=0.3)
            plt.ylim(0, 100)
            
            os.makedirs("results", exist_ok=True)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            # Dynamic Filename
            safe_name = ""
            if sample_name:
                safe_name = "_" + "".join([c for c in sample_name if c.isalnum() or c in (' ', '-', '_')]).strip().replace(' ', '_')
                
            filename = f"results/sample_{sample_idx:03d}{safe_name}_{timestamp}.png"
            plt.savefig(filename)
            plt.close()
            print(f"   ✓ Plot saved to {filename}")
            
            # Loop
            cont = input("\n   Measure another film? (Y/n): ").strip().lower()
            if cont == 'n':
                break
            sample_idx += 1

    finally:
        spec.close()
        print("\nSpectrometer disconnected. Goodbye!")

if __name__ == "__main__":
    main()
