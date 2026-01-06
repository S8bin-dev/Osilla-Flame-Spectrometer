import numpy as np
import matplotlib.pyplot as plt
from optimizer.spin_coating_optimizer import train_gp_model

def plot_sensitivity():
    # Load the trained model
    gp = train_gp_model()

    # Define ranges
    speeds = np.linspace(2000, 6000, 100)
    concentrations = [20, 40, 60]
    
    plt.figure(figsize=(10, 6))

    for C in concentrations:
        # Create input array: Fixed C, varying Speed
        X_test = np.column_stack([np.full_like(speeds, C), speeds])
        
        # Predict
        y_pred, sigma = gp.predict(X_test, return_std=True)
        
        # Plot
        plt.plot(speeds, y_pred, label=f'Concentration {C} mg/mL', linewidth=2)
        plt.fill_between(speeds, y_pred - sigma, y_pred + sigma, alpha=0.2)

    plt.title("Sensitivity Analysis: Thickness vs Speed")
    plt.xlabel("Speed (rpm)")
    plt.ylabel("Thickness (nm)")
    plt.legend()
    plt.grid(True, alpha=0.3)
    
    # Add the specific feedback points to show the "flatness"
    # Point 1: 26.45 mg/mL, 3000 rpm -> 169.70 nm
    # Point 2: 26.17 mg/mL, 4000 rpm -> 169.68 nm
    plt.annotate('Feedback Data:\n3000 vs 4000 rpm\nSame Thickness!', 
                 xy=(3500, 170), xytext=(3500, 250),
                 arrowprops=dict(facecolor='black', shrink=0.05),
                 ha='center')

    output_file = "optimizer/sensitivity_plot.png"
    plt.savefig(output_file)
    print(f"Sensitivity plot saved to {output_file}")

if __name__ == "__main__":
    plot_sensitivity()
