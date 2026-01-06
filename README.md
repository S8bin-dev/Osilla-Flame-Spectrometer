├── app.py              # FastAPI web server and API endpoints
├── main.py             # CLI-based measurement workflow & calibration logic
├── start_app.py        # One-click launcher script (Server + Browser)
├── src/
│   ├── spectrometer.py # Hardware drivers (Real and Mock modes)
│   ├── physics.py      # Optical modeling & thickness fitting algorithms
│   ├── materials.py    # Refractive index database (Si, SiO2, Air)
│   └── controller.py   # Business logic connecting hardware to the API
├── static/             # Frontend web dashboard files
└── results/            # Automated export directory for measurement plots