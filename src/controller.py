import numpy as np
import time
from .spectrometer import RealSpectrometer, MockSpectrometer
from .materials import Silicon, SiO2
from .physics import calculate_reflectance, fit_thickness

class SpectrometerController:
    def __init__(self, use_mock=False):
        self.use_mock = use_mock
        self.spec = None
        self.connected = False
        
        # Calibration Data
        self.base_counts = None
        self.std_counts = None
        self.dark_counts = None
        self.r_std_theoretical = None
        self.wavelengths = None
        
        # Materials
        self.si = Silicon()
        self.sio2 = SiO2()
        
        # State
        self.integration_time_us = 10000
        self.last_error = None

    def connect(self):
        try:
            if self.use_mock:
                self.spec = MockSpectrometer()
            else:
                # Check if any device is available first
                try:
                    from seabreeze.spectrometers import list_devices
                    devices = list_devices()
                    if not devices:
                        return False, "No spectrometer found via USB."
                except ImportError:
                    pass # Let RealSpectrometer handle the import error
                
                self.spec = RealSpectrometer()
            
            self.spec.connect()
            self.connected = True
            self.wavelengths = self.spec.get_wavelengths()
            # Pre-calculate theoretical R for standard (Bare Si)
            self.r_std_theoretical = calculate_reflectance(self.wavelengths, 0, self.sio2, self.si)
            return True, "Connected successfully"
        except Exception as e:
            self.connected = False
            self.last_error = str(e)
            return False, str(e)

    def set_integration_time(self, micros):
        if not self.connected: return
        self.integration_time_us = int(micros)
        self.spec.set_integration_time(self.integration_time_us)

    def get_spectrum(self):
        if not self.connected:
            return None, None
        
        intensities = self.spec.get_intensities()
        return self.wavelengths, intensities

    def optimize_exposure(self):
        if not self.connected: return False, "Not connected"
        
        # Simple optimization loop (simplified from main.py for web speed)
        # In a real app, we might want to run this in a background thread or 
        # just let the user adjust a slider. For now, we'll do a quick check.
        
        current = self.integration_time_us
        
        # Quick 3-step check
        for _ in range(5):
            counts = self.spec.get_intensities()
            max_c = np.max(counts)
            
            if max_c > 60000:
                current = int(current * 0.5)
            elif max_c < 10000:
                current = int(current * 2.0)
            elif max_c < 45000:
                scale = 50000 / (max_c + 1)
                current = int(current * scale)
            else:
                break
                
            # Clamps
            current = max(1000, min(current, 5000000))
            self.spec.set_integration_time(current)
            time.sleep(0.1)
            
        self.integration_time_us = current
        return True, f"Optimized to {current} µs"

    def capture_baseline(self, step_name):
        """
        step_name: 'base', 'standard', 'dark'
        """
        if not self.connected: return False, "Not connected"
        
        counts = self.spec.get_intensities()
        max_c = np.max(counts)
        
        if step_name == 'base':
            self.base_counts = counts
        elif step_name == 'standard':
            self.std_counts = counts
        elif step_name == 'dark':
            self.dark_counts = counts
            # Ambient check
            if max_c > 4000:
                return True, f"Captured (Max: {max_c}). WARNING: High Ambient Light!"
        
        return True, f"Captured {step_name} (Max: {max_c})"

    def is_calibrated(self):
        return (self.std_counts is not None and 
                self.dark_counts is not None)

    def measure_thickness(self):
        if not self.is_calibrated():
            return None, "Not calibrated"
            
        sample_counts = self.spec.get_intensities()
        max_c = np.max(sample_counts)
        
        # Saturation Check
        warning = None
        if max_c > 64000:
            warning = "Saturation Detected"
            if np.max(self.dark_counts) > 4000:
                warning += " (High Ambient Light)"
        
        # Calculate R
        denom = self.std_counts - self.dark_counts
        denom[denom == 0] = 1.0
        
        numerator = sample_counts - self.dark_counts
        raw_ratio = numerator / denom
        measured_reflectance = raw_ratio * self.r_std_theoretical
        
        # Fit
        valid_mask = (self.wavelengths >= 400) & (self.wavelengths <= 2000)
        wl_roi = self.wavelengths[valid_mask]
        meas_roi = measured_reflectance[valid_mask]
        
        thickness, mse = fit_thickness(meas_roi, wl_roi, self.sio2, self.si)
        
        return {
            "thickness": float(thickness),
            "mse": float(mse),
            "max_counts": float(max_c),
            "warning": warning,
            "wavelengths": wl_roi.tolist(),
            "reflectance": (meas_roi * 100).tolist(), # %
            "fit_curve": (calculate_reflectance(wl_roi, thickness, self.sio2, self.si) * 100).tolist()
        }, None
