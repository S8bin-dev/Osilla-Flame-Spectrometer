import numpy as np
from scipy.interpolate import interp1d

class Material:
    def __init__(self, name):
        self.name = name

    def n(self, wavelength_nm):
        raise NotImplementedError

    def k(self, wavelength_nm):
        raise NotImplementedError

    def complex_refractive_index(self, wavelength_nm):
        return self.n(wavelength_nm) + 1j * self.k(wavelength_nm)

class Air(Material):
    def __init__(self):
        super().__init__("Air")

    def n(self, wavelength_nm):
        return np.ones_like(wavelength_nm, dtype=float)

    def k(self, wavelength_nm):
        return np.zeros_like(wavelength_nm, dtype=float)

class Silicon(Material):
    """
    Crystalline Silicon (c-Si) optical constants.
    Data approximated from Palik (Handbook of Optical Constants of Solids).
    Valid for 400-2000nm range.
    """
    def __init__(self):
        super().__init__("Silicon")
        # Simplified dispersion model for Si (Sellmeier-like or interpolation)
        # For this implementation, we will use a few key points and interpolate
        # to keep the file size manageable while maintaining reasonable accuracy.
        
        # Wavelengths in nm
        self._wl = np.array([400, 500, 600, 700, 800, 900, 1000, 1200, 1500, 2000])
        
        # Refractive Index (n)
        self._n_data = np.array([5.57, 4.29, 3.94, 3.78, 3.69, 3.63, 3.58, 3.52, 3.48, 3.45])
        
        # Extinction Coefficient (k)
        # Note: Si absorbs strongly in UV/Blue, becomes transparent in IR
        self._k_data = np.array([0.38, 0.045, 0.025, 0.012, 0.006, 0.0004, 0.0, 0.0, 0.0, 0.0])
        
        self._n_interp = interp1d(self._wl, self._n_data, kind='cubic', fill_value="extrapolate")
        self._k_interp = interp1d(self._wl, self._k_data, kind='linear', fill_value="extrapolate")

    def n(self, wavelength_nm):
        return self._n_interp(wavelength_nm)

    def k(self, wavelength_nm):
        return self._k_interp(wavelength_nm)

class SiO2(Material):
    """
    Silicon Dioxide (SiO2) optical constants.
    Transparent in Vis-NIR.
    """
    def __init__(self):
        super().__init__("SiO2")
        # SiO2 is much simpler, very low dispersion
        self._wl = np.array([400, 800, 1200, 1600, 2000])
        self._n_data = np.array([1.47, 1.45, 1.448, 1.444, 1.438])
        
        self._n_interp = interp1d(self._wl, self._n_data, kind='cubic', fill_value="extrapolate")

    def n(self, wavelength_nm):
        return self._n_interp(wavelength_nm)

    def k(self, wavelength_nm):
        # SiO2 is transparent (k=0) in this range
        return np.zeros_like(wavelength_nm, dtype=float)

# Factory/Helper
def get_material(name):
    if name.lower() == "si": return Silicon()
    if name.lower() == "sio2": return SiO2()
    if name.lower() == "air": return Air()
    raise ValueError(f"Unknown material: {name}")
