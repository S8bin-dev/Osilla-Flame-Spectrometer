import numpy as np
import matplotlib.pyplot as plt
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import RBF, WhiteKernel, ConstantKernel as C
from scipy.optimize import minimize
import warnings

# Suppress warnings for cleaner output
warnings.filterwarnings("ignore")

def train_gp_model():
    """
    Trains a Gaussian Process Regressor on the provided spin coating data.
    """
    # Data from the user's experiment
    # X = [Concentration (mg/mL), Speed (rpm)]
    X = np.array([
        # --- Original Dataset (20, 40, 60 mg/mL) ---
        [20, 2000], [20, 4000], [20, 6000],
        [40, 2000], [40, 4000], [40, 6000],
        [60, 2000], [60, 4000], [60, 6000],
        [40, 4000], # Replicate
        # --- Feedback Round 1 ---
        [26.17, 4000], [26.17, 4000],
        [26.45, 3000], [26.45, 3000],
        [35.78, 4000], [35.78, 4000],
        [54.27, 5000], [54.27, 5000],
        [59.73, 4300], [59.73, 4300],
        # --- New High-Density Dataset (25, 30, 35, 45, 50 mg/mL) ---
        [25, 1500], # 25 mg/ml 1.5k rpm
        [25, 2500], # 25 mg/ml 2.5k rpm
        [25, 3000], # 25mg/ml 3k rpm
        [25, 3500], # 25mg/ml 3.5k rpm
        [25, 4500], # 25mg/ml 4.5k rpm
        [30, 1500], # 30 mg/ml 1.5k rpm
        [30, 2500], # 30mg/ml 2.5k rpm
        [30, 3000], # 30mg/ml 3k rpm
        [30, 3500], # 30mg/ml 3.5k rpm
        [30, 4500], # 30mg/ml 4.5k rpm
        [35, 1500], # 35mg/ml 1.5k rpm
        [35, 2500], # 35mg/ml 2.5k rpm
        [35, 3000], # 35mg/ml 3k rpm
        [35, 3500], # 35mg/ml 3.5k rpm
        [35, 4500], # 35mg/ml 4.5k rpm
        [45, 1500], # 45mg/ml 1.5k rpm
        [45, 2500], # 45mg/ml 2.5k rpm
        [50, 1500], # 50mg/ml 1.5k rpm
        [50, 2500], # 50mg/ml 2.5k rpm
        [50, 3000], # 50mg/ml 3k rpm
        [50, 3500], # 50mg/ml 3.5k rpm
        [50, 4500], # 50mg/ml 4.5k rpm
        # --- Feedback Round 2 (Gap Filling) ---
        [30, 2000], # 30 mg/ml 2k rpm
        [30, 4000], # 30 mg/ml 4k rpm
        [50, 2000], # 50 mg/ml 2k rpm
        [50, 4000], # 50 mg/ml 4k rpm
        [60, 3000], # 60 mg/ml 3k rpm
        [60, 5000], # 60 mg/ml 5k rpm
        [60, 5000], # 60 mg/ml 5k rpm (Replicate)
        [40, 5000], # 40 mg/ml 5k rpm
        [50, 5000], # 50 mg/ml 5k rpm
        [30, 6000], # 30 mg/ml 6k rpm
        [50, 6000], # 50 mg/ml 6k rpm
        # --- Blind Curve Data (55 mg/mL) ---
        [55, 2000], [55, 3000], [55, 4000], [55, 5000],
    ])

    # y = Thickness (nm)
    y = np.array([
        # --- Original Dataset ---
        166.20, 111.56, 110.94,
        355.87, 242.78, 241.67,
        581.80, 432.88, 191.59,
        190.11,
        # --- Feedback Round 1 ---
        169.91, 169.45,
        169.72, 169.68,
        216.40, 215.20,
        414.67, 425.34,
        437.31, 441.21,
        # --- New High-Density Dataset ---
        192.57,
        196.08,
        167.25,
        177.16,
        166.78,
        216.48,
        213.58,
        180.65,
        180.96,
        180.89,
        257.92,
        267.09,
        213.11,
        213.73,
        211.27,
        401.37,
        407.26,
        460.98,
        454.83,
        356.95,
        355.02,
        358.84,
        # --- Feedback Round 2 (Gap Filling) ---
        220.59, # 30 mg/ml 2k rpm
        180.78, # 30 mg/ml 4k rpm
        446.76, # 50 mg/ml 2k rpm
        344.71, # 50 mg/ml 4k rpm
        666.25, # 60 mg/ml 3k rpm (Potential Outlier)
        197.67, # 60 mg/ml 5k rpm
        197.35, # 60 mg/ml 5k rpm (Replicate)
        248.30, # 40 mg/ml 5k rpm
        343.86, # 50 mg/ml 5k rpm
        179.82, # 30 mg/ml 6k rpm
        347.77, # 50 mg/ml 6k rpm
        # --- Blind Curve Data ---
        532.40, 531.71, 409.91, 414.96,
    ])

    # Define the kernel
    # RBF kernel for the smooth trend + WhiteKernel for noise/measurement error
    # In Log-Log space, the function is likely linear (plane), so RBF with large length scale acts like linear
    # We keep RBF to allow for slight deviations from perfect power law
    kernel = C(1.0, (1e-3, 1e3)) * RBF(length_scale=[1, 1], length_scale_bounds=[(0.1, 100), (0.1, 100)]) + \
             WhiteKernel(noise_level=0.1, noise_level_bounds=(1e-4, 1e1))

    # Create and fit the model
    # We TRAIN on LOG(X) and LOG(y)
    # This transforms the power law h = A * C^a * w^b into log(h) = log(A) + a*log(C) + b*log(w)
    gp = GaussianProcessRegressor(kernel=kernel, n_restarts_optimizer=10, normalize_y=True, random_state=42)
    
    # Log-Transform Data
    X_log = np.log(X)
    y_log = np.log(y)
    
    gp.fit(X_log, y_log)

    print(f"Model trained (Log-Log Space). Kernel: {gp.kernel_}")
    print(f"Log-marginal-likelihood: {gp.log_marginal_likelihood(gp.kernel_.theta):.3f}")

    return gp

def visualize_model(gp, filename="spin_coating_model.png"):
    """
    Generates a heatmap of the predicted thickness over the parameter space.
    """
    # Create a grid for plotting
    c_range = np.linspace(15, 65, 100)
    s_range = np.linspace(1500, 6500, 100)
    C_grid, S_grid = np.meshgrid(c_range, s_range)
    
    X_grid = np.column_stack([C_grid.ravel(), S_grid.ravel()])
    
    # Predict in Log Space
    # 1. Transform input to log
    X_grid_log = np.log(X_grid)
    
    # 2. Predict log(y)
    log_y_pred, log_sigma = gp.predict(X_grid_log, return_std=True)
    
    # 3. Transform output back to real space
    # Median prediction is exp(mu)
    y_pred = np.exp(log_y_pred)
    
    # Uncertainty is multiplicative in real space. 
    # Approx: sigma_real approx y_pred * sigma_log
    sigma_real = y_pred * log_sigma
    
    Y_grid = y_pred.reshape(C_grid.shape)
    Sigma_grid = sigma_real.reshape(C_grid.shape)

    # Plotting
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6))

    # Thickness Heatmap
    im1 = ax1.contourf(C_grid, S_grid, Y_grid, levels=20, cmap='viridis')
    ax1.set_title("Predicted Film Thickness (nm) [Log-Log Model]")
    ax1.set_xlabel("Concentration (mg/mL)")
    ax1.set_ylabel("Speed (rpm)")
    fig.colorbar(im1, ax=ax1)
    
    # Plot original data points
    # We need to recover X_train from the GP (which is in log space) or just use the raw X if we had it.
    # gp.X_train_ is log(X). So exp(gp.X_train_) is X.
    X_train = np.exp(gp.X_train_)
    ax1.scatter(X_train[:, 0], X_train[:, 1], c='red', marker='x', label='Data Points')
    ax1.legend()

    # Uncertainty Heatmap
    im2 = ax2.contourf(C_grid, S_grid, Sigma_grid, levels=20, cmap='plasma')
    ax2.set_title("Prediction Uncertainty (Std Dev in nm)")
    ax2.set_xlabel("Concentration (mg/mL)")
    ax2.set_ylabel("Speed (rpm)")
    fig.colorbar(im2, ax=ax2)

    plt.tight_layout()
    plt.savefig(filename)
    print(f"Visualization saved to {filename}")

STANDARD_CONCENTRATIONS = list(range(20, 65, 5)) # 20, 25, ..., 60

def find_speed_for_concentration(gp, target_thickness, fixed_conc):
    """
    Finds the optimal speed for a fixed concentration to match target thickness.
    """
    def objective(speed):
        # speed is a scalar here
        # Predict in Log Space
        log_input = np.log([[fixed_conc, speed[0]]])
        log_pred = gp.predict(log_input)[0]
        pred = np.exp(log_pred)
        return (pred - target_thickness)**2

    # Constrain speed to hardware limits
    bounds = [(1500, 6500)]
    
    # Start search at middle speed
    result = minimize(objective, [4000], bounds=bounds, method='L-BFGS-B')
    
    opt_speed = result.x[0]
    
    # Get prediction and error
    log_input = np.log([[fixed_conc, opt_speed]])
    log_pred, log_sigma = gp.predict(log_input, return_std=True)
    
    pred = np.exp(log_pred)[0]
    sigma = pred * log_sigma[0] # Approx real sigma
    
    return opt_speed, pred, sigma, result.fun

def find_optimal_parameters(gp, target_thickness):
    """
    Finds optimal parameters, providing multiple options.
    """
    print(f"\n--- Optimization for Target Thickness: {target_thickness} nm ---")
    
    valid_recipes = []
    
    # 1. Search Grid of Concentrations
    for conc in STANDARD_CONCENTRATIONS:
        speed, pred, sigma, error = find_speed_for_concentration(gp, target_thickness, conc)
        
        # Filter: Must be within safe speed limits
        # We use strict limits here to ensure safety
        if 1500 <= speed <= 6000:
            # Check if prediction is reasonably close (within 5% or 10nm)
            if abs(pred - target_thickness) < max(10, target_thickness * 0.05):
                valid_recipes.append({
                    'conc': conc,
                    'speed': speed,
                    'pred': pred,
                    'sigma': sigma,
                    'type': 'Standard'
                })

    # 2. Global Optimization (Exact Match)
    def objective(x):
        # x is [conc, speed]
        log_input = np.log([x])
        log_pred = gp.predict(log_input)[0]
        pred = np.exp(log_pred)
        return (pred - target_thickness)**2

    bounds = [(20, 60), (2000, 6000)]
    starting_points = [[30, 3000], [50, 5000], [40, 4000]]

    best_result = None
    best_error = float('inf')

    for x0 in starting_points:
        result = minimize(objective, x0, bounds=bounds, method='L-BFGS-B')
        if result.fun < best_error:
            best_error = result.fun
            best_result = result

    opt_conc, opt_speed = best_result.x
    
    # Check if this exact recipe is significantly different from the standard ones
    # If it's very close to an existing one, skip it to avoid clutter
    is_unique = True
    for r in valid_recipes:
        if abs(r['conc'] - opt_conc) < 1.0 and abs(r['speed'] - opt_speed) < 100:
            is_unique = False
            break
            
    if is_unique:
        # Final Prediction for Exact
        log_input = np.log([[opt_conc, opt_speed]])
        log_pred, log_sigma = gp.predict(log_input, return_std=True)
        pred = np.exp(log_pred)[0]
        sigma = pred * log_sigma[0]
        
        valid_recipes.append({
            'conc': opt_conc,
            'speed': opt_speed,
            'pred': pred,
            'sigma': sigma,
            'type': 'Exact'
        })

    # Sort by Concentration (Ascending)
    valid_recipes.sort(key=lambda x: x['conc'])

    if not valid_recipes:
        print("  No valid recipes found within safe limits (1500-6000 rpm).")
        print("  Try a different target thickness.")
        return None, None

    # Print Table
    print(f"\n{'Type':<10} | {'Conc (mg/mL)':<12} | {'Speed (rpm)':<12} | {'Predicted':<12} | {'Uncertainty':<12}")
    print("-" * 70)
    
    for r in valid_recipes:
        print(f"{r['type']:<10} | {r['conc']:<12.2f} | {r['speed']:<12.0f} | {r['pred']:<12.2f} | ±{r['sigma']:<10.2f}")
        
    print("-" * 70)
    
    # Return the best match (lowest uncertainty or closest to middle speed?)
    # For now, just return the first one as a default
    return valid_recipes[0]['conc'], valid_recipes[0]['speed']

if __name__ == "__main__":
    # 1. Train Model
    gp_model = train_gp_model()

    # 2. Visualize
    visualize_model(gp_model)

    # 3. Interactive Optimization Loop
    print("\nModel is ready. You can enter a target thickness to find parameters.")
    print("Enter 'q' to quit.")
    
    while True:
        user_input = input("\nEnter target thickness (nm): ")
        if user_input.lower() == 'q':
            break
        
        try:
            target = float(user_input)
            find_optimal_parameters(gp_model, target)
        except ValueError:
            print("Invalid input. Please enter a number.")
