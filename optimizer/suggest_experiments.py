import numpy as np
import sys
import os

# Ensure we can import from the same directory
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from spin_coating_optimizer import train_gp_model

def suggest_experiments():
    print("Training current model...")
    gp = train_gp_model()
    
    # Existing data for distance checking
    X_train = gp.X_train_

    print("\nEvaluating potential experiments...")
    
    # Define candidates
    # We focus on Standard Concentrations and some intermediates
    concentrations = [20, 30, 40, 50, 60]
    # We focus on 1000 rpm intervals
    speeds = [2000, 3000, 4000, 5000, 6000]
    
    candidates = []
    for c in concentrations:
        for s in speeds:
            candidates.append([c, s])
    
    candidates = np.array(candidates)
    
    # Predict uncertainty (sigma)
    # The model expects LOG inputs
    log_candidates = np.log(candidates)
    
    log_pred, log_sigma = gp.predict(log_candidates, return_std=True)
    
    # Transform back to real space
    # Sigma in real space approx = pred_real * sigma_log
    pred_real = np.exp(log_pred)
    sigma_real = pred_real * log_sigma
    
    # Combine into a list of (conc, speed, sigma)
    scored_candidates = []
    for i in range(len(candidates)):
        c, s = candidates[i]
        unc = sigma_real[i]
        
        # Check distance to existing data
        # We don't want to repeat experiments we've already done
        # Calculate min euclidean distance (normalized roughly)
        # Normalize: C/60, S/6000 to make them comparable
        dists = []
        
        # X_train is in LOG space now!
        # Convert back for distance check
        X_train_real = np.exp(X_train)
        
        for train_pt in X_train_real:
            dc = (c - train_pt[0]) / 60.0
            ds = (s - train_pt[1]) / 6000.0
            dist = np.sqrt(dc**2 + ds**2)
            dists.append(dist)
        
        min_dist = min(dists)
        
        # If point is very close to an existing one, ignore it
        # Threshold: roughly same point (e.g. 40, 4000 vs 40, 4000 is dist 0)
        if min_dist > 0.01: 
            scored_candidates.append((c, s, unc))

    # Sort by uncertainty (highest first)
    scored_candidates.sort(key=lambda x: x[2], reverse=True)
    
    print("\n" + "="*60)
    print("RECOMMENDED EXPERIMENTS (To Maximize Model Accuracy)")
    print("="*60)
    print(f"{'Concentration':<15} | {'Speed':<10} | {'Reason':<25}")
    print("-" * 60)
    
    final_recommendations = []
    
    # 1. Prioritize filling the 30 and 50 mg/mL gaps first
    gap_fillers = [x for x in scored_candidates if x[0] in [30, 50]]
    # Sort gap fillers by speed to give a spread
    gap_fillers.sort(key=lambda x: x[1]) 
    
    # Select a few distinct speeds for 30 and 50
    # e.g. Low, Med, High
    selected_gaps = []
    for c_target in [30, 50]:
        c_points = [x for x in gap_fillers if x[0] == c_target]
        # Pick 2000, 4000, 6000 if available
        for s_target in [2000, 4000, 6000]:
            match = next((x for x in c_points if x[1] == s_target), None)
            if match:
                selected_gaps.append(match)
    
    for item in selected_gaps:
        final_recommendations.append((*item, "New Concentration Gap"))
        
    # 2. Fill other high uncertainty spots (if any remain)
    # Filter out what we just picked
    picked_combos = [(x[0], x[1]) for x in selected_gaps]
    
    count = len(final_recommendations)
    for c, s, u in scored_candidates:
        if count >= 10: break
        if (c, s) not in picked_combos:
             final_recommendations.append((c, s, u, "High Uncertainty"))
             count += 1

    # SORT BY SPEED (Ascending)
    final_recommendations.sort(key=lambda x: x[1])

    for c, s, u, reason in final_recommendations:
        print(f"{c:<5} mg/mL      | {s:<5.0f} rpm  | {reason:<25}")

    print("="*60)
    print("Instructions:")
    print("1. Perform these spin coating runs.")
    print("2. Measure the thickness.")
    print("3. Provide the results in a list or table.")
    print("="*60)

if __name__ == "__main__":
    suggest_experiments()
