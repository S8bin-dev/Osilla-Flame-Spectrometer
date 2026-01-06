import numpy as np
import time
import sys

# Try to import seabreeze, but handle the case where it's not installed/connected
try:
    from seabreeze.spectrometers import Spectrometer as SeaBreezeSpectrometer
    SEABREEZE_AVAILABLE = True
except ImportError:
    SEABREEZE_AVAILABLE = False

from .materials import Silicon, SiO2, Air
from .physics import calculate_reflectance

class SpectrometerInterface:
    def connect(self): raise NotImplementedError
    def close(self): raise NotImplementedError
    def set_integration_time(self, micros): raise NotImplementedError
    def get_wavelengths(self): raise NotImplementedError
    def get_intensities(self): raise NotImplementedError
    def get_model(self): return "Generic"

class RealSpectrometer(SpectrometerInterface):
    def __init__(self):
        if not SEABREEZE_AVAILABLE:
            raise RuntimeError("Seabreeze library not installed.")
        self.spec = None

    def connect(self):
        try:
            self.spec = SeaBreezeSpectrometer.from_first_available()
            print(f"Connected to {self.spec.model} ({self.spec.serial_number})")
        except Exception as e:
            raise RuntimeError(f"Could not connect to spectrometer: {e}")

    def close(self):
        if self.spec:
            self.spec.close()

    def set_integration_time(self, micros):
        self.spec.integration_time_micros(micros)

    def get_wavelengths(self):
        return self.spec.wavelengths()

    def get_intensities(self):
        return self.spec.intensities()
    
    def get_model(self):
        return self.spec.model

class MockSpectrometer(SpectrometerInterface):
    """
    Simulates a spectrometer observing a 500nm SiO2 film on Si.
    Used for testing when hardware is not available.
    """
    def __init__(self):
        self.wavelengths = np.linspace(400, 1000, 1024) # Standard range
        self.integration_time = 1000
        
        # Simulation Parameters
        self.sim_film_thickness = 650.0 # nm (Secret target value)
        self.sim_noise_level = 0.005
        
        self.si = Silicon()
        self.sio2 = SiO2()
        self.air = Air()

    def connect(self):
        print("[MOCK] Connected to Virtual Spectrometer v1.0")

    def close(self):
        print("[MOCK] Connection closed.")

    def set_integration_time(self, micros):
        self.integration_time = micros
        # In a real spec, signal scales with time.
        # We'll simulate this by scaling our "max counts"
        
    def get_wavelengths(self):
        return self.wavelengths

    def get_intensities(self):
        # 1. Calculate theoretical reflectance
        R = calculate_reflectance(self.wavelengths, self.sim_film_thickness, self.sio2, self.si)
        
        # 2. Simulate a light source spectrum (e.g., Tungsten Halogen - Blackbody-ish)
        # Peak around 600-700nm
        source_spectrum = 60000 * np.exp(-((self.wavelengths - 700)**2) / (2 * 150**2))
        
        # 3. Simulate Dark Noise
        dark_noise = np.random.normal(1000, 50, size=len(self.wavelengths))
        
        # 4. Calculate signal
        # Signal = (Source * Reflectance) + Dark
        # Scale by integration time (normalized to 10000us)
        time_factor = self.integration_time / 10000.0
        
        signal = (source_spectrum * R * time_factor) + dark_noise
        
        # Add random shot noise
        shot_noise = np.random.normal(0, self.sim_noise_level * np.max(signal), size=len(self.wavelengths))
        
        final_signal = np.clip(signal + shot_noise, 0, 65535)
        return final_signal

    def get_model(self):
        return "MOCK-SPEC-2000"
