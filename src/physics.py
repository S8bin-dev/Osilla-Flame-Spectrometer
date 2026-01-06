import numpy as np
from scipy.optimize import minimize
from .materials import Air, Silicon, SiO2

def calculate_reflectance(wavelengths_nm, thickness_nm, film_material, substrate_material, medium=None):
    """
    Calculates the theoretical reflectance of a single thin film on a substrate
    using the Transfer Matrix Method (TMM) for normal incidence.
    
    Args:
        wavelengths_nm (array): Wavelengths in nanometers.
        thickness_nm (float): Thickness of the film in nanometers.
        film_material (Material): The film material object.
        substrate_material (Material): The substrate material object.
        medium (Material, optional): The ambient medium. Defaults to Air.
        
    Returns:
        array: Reflectance (0.0 to 1.0) for each wavelength.
    """
    if medium is None:
        medium = Air()

    # Convert to meters for internal calc (optional, but good for consistency)
    # Actually, keeping everything in nm is fine as long as units cancel out.
    # Phase shift delta = 2 * pi * n * d / lambda
    
    n0 = medium.complex_refractive_index(wavelengths_nm)
    n1 = film_material.complex_refractive_index(wavelengths_nm)
    n2 = substrate_material.complex_refractive_index(wavelengths_nm)
    
    # Fresnel coefficients for interface 0-1 (Air-Film)
    r01 = (n0 - n1) / (n0 + n1)
    t01 = 2 * n0 / (n0 + n1)
    
    # Fresnel coefficients for interface 1-2 (Film-Substrate)
    r12 = (n1 - n2) / (n1 + n2)
    t12 = 2 * n1 / (n1 + n2)
    
    # Phase shift in the film
    # delta = 2 * pi * n1 * d / lambda
    delta = 2 * np.pi * n1 * thickness_nm / wavelengths_nm
    
    # Total reflection coefficient (Airy formula for single layer)
    # r_total = (r01 + r12 * exp(-2j * delta)) / (1 + r01 * r12 * exp(-2j * delta))
    numerator = r01 + r12 * np.exp(-2j * delta)
    denominator = 1 + r01 * r12 * np.exp(-2j * delta)
    
    r_total = numerator / denominator
    
    # Reflectance is the square of the magnitude
    R = np.abs(r_total)**2
    
    return R

def fit_thickness(measured_reflectance, wavelengths_nm, film_material, substrate_material, initial_guess_nm=500.0):
    """
    Fits the theoretical model to the measured reflectance data to find the film thickness.
    Uses a robust 2-stage approach: Coarse Grid Search -> Fine Optimization.
    """
    
    def error_function(thickness_array):
        d = thickness_array[0]
        if d < 0: return 1e9
        R_theory = calculate_reflectance(wavelengths_nm, d, film_material, substrate_material)
        return np.mean((R_theory - measured_reflectance)**2)

    # Stage 1: Coarse Grid Search (Global Search)
    # Search from 50nm to 5000nm (covering the user's ~1200nm case)
    print("   [Physics] Running global search (50-5000nm)...")
    test_thicknesses = np.linspace(50, 5000, 100) # 100 points
    best_coarse_mse = float('inf')
    best_coarse_d = initial_guess_nm
    
    for d in test_thicknesses:
        mse = error_function([d])
        if mse < best_coarse_mse:
            best_coarse_mse = mse
            best_coarse_d = d
            
    # Stage 2: Fine Optimization
    # Start from the best coarse result
    result = minimize(error_function, [best_coarse_d], method='Nelder-Mead', tol=1e-5)
    
    return result.x[0], result.fun
