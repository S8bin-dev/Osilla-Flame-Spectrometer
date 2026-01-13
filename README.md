# 🔬 Thin Film Thickness Measurement System

A Python-based optical metrology system for measuring thin film thickness using spectral reflectance. Inspired by commercial systems like Filmetrics, this project provides both a **CLI workflow** and a **web-based dashboard** for real-time measurements.

![Python](https://img.shields.io/badge/Python-3.8+-blue?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-009688?logo=fastapi&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)

---

## ✨ Features

- **Automated Calibration** — 3-step baseline acquisition (sample standard, reference, dark)
- **Auto-Exposure Optimization** — Dynamically adjusts integration time to prevent saturation
- **Transfer Matrix Method (TMM)** — Physics-based optical modeling for accurate thickness fitting
- **Real-Time Web Dashboard** — FastAPI backend with browser-based control
- **Spin Coating Optimizer** — Gaussian Process regression for predicting optimal coating parameters
- **Mock Mode** — Full simulation support for development without hardware

---

## 🧪 How It Works

### The Physics

The system measures the **spectral reflectance** of a thin film (e.g., SiO₂ on Si) and fits it to a theoretical model using the **Transfer Matrix Method (TMM)**:

1. **Calibration**: Capture baseline spectra for:
   - Uncoated sample substrate
   - Pure silicon reference (known reflectance)
   - Dark/background measurement

2. **Measurement**: For each coated sample:
   - Acquire raw spectrum
   - Calculate reflectance: `R = (Sample - Dark) / (Reference - Dark) × R_theoretical`
   - Fit thickness by minimizing MSE between measured and theoretical curves

3. **Fitting Algorithm**:
   - **Stage 1**: Global grid search (50–5000 nm)
   - **Stage 2**: Fine optimization with Nelder-Mead

---

## 📁 Project Structure

```
├── app.py              # FastAPI web server and API endpoints
├── main.py             # CLI-based measurement workflow & calibration logic
├── start_app.py        # One-click launcher script (Server + Browser)
├── src/
│   ├── spectrometer.py # Hardware drivers (Real and Mock modes)
│   ├── physics.py      # Optical modeling & thickness fitting algorithms
│   ├── materials.py    # Refractive index database (Si, SiO₂, Air)
│   └── controller.py   # Business logic connecting hardware to the API
├── optimizer/
│   ├── spin_coating_optimizer.py  # GP model for thickness prediction
│   ├── sensitivity_analysis.py    # Parameter sensitivity tools
│   └── suggest_experiments.py     # Experiment design suggestions
├── static/             # Frontend web dashboard files
└── results/            # Automated export directory for measurement plots
```

---

## 🛠️ Requirements

### Hardware
- **Ocean Optics Flame Spectrometer** (or compatible USB spectrometer)
- Fiber optic probe with collimating lens
- Reference silicon wafer (for calibration)

### Software
- Python 3.8+
- Dependencies:
  ```
  numpy
  scipy
  matplotlib
  seabreeze        # Ocean Optics driver
  fastapi
  uvicorn
  scikit-learn     # For optimizer module
  ```

---

## 🚀 Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/S8bin-dev/Osilla-Flame-Spectrometer.git
   cd Osilla-Flame-Spectrometer
   ```

2. **Create and activate virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # Linux/macOS
   # or: venv\Scripts\activate  # Windows
   ```

3. **Install dependencies**
   ```bash
   pip install numpy scipy matplotlib seabreeze fastapi uvicorn scikit-learn
   ```

4. **Configure spectrometer drivers** (Linux only)
   ```bash
   seabreeze_os_setup
   ```

---

## 📖 Usage

### CLI Mode (Recommended for First Use)

```bash
python main.py
```

Follow the interactive prompts to:
1. Optimize integration time (auto-exposure)
2. Capture baseline measurements
3. Measure coated samples

Results are automatically saved to the `results/` directory.

### Web Dashboard

```bash
python start_app.py
```

Opens a browser-based interface at `http://localhost:8000` for:
- Real-time spectrum visualization
- One-click calibration
- Continuous measurement mode

### Mock/Simulation Mode

For development without hardware:
```bash
python main.py --mock
# or
python app.py --mock
```

---

## 🎯 Spin Coating Optimizer

The `optimizer/` module includes a **Gaussian Process (GP) regression model** trained on experimental spin coating data. It predicts the optimal concentration and spin speed to achieve a target film thickness.

```bash
cd optimizer
python spin_coating_optimizer.py
```

**Features:**
- Predicts thickness from `[Concentration, Speed]` inputs
- Provides uncertainty estimates
- Suggests multiple valid recipes for any target thickness
- Generates heatmap visualizations of the parameter space

---

## 📊 Sample Output

```
>>> RESULT: 1247.32 nm (MSE: 2.3e-04)
✓ Plot saved to results/sample_001_oxide_wafer_20260112_143052.png
```

---

## 🤝 Contributing

Contributions are welcome! Feel free to open issues or submit pull requests.

---

##  Author

**Sabin Baral**  
GitHub: [@S8bin-dev](https://github.com/S8bin-dev)
