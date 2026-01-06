from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
import sys

from src.controller import SpectrometerController

app = FastAPI()

# Initialize Controller
# Check for mock flag in args (simplified for this context)
use_mock = "--mock" in sys.argv
controller = SpectrometerController(use_mock=use_mock)

# Serve Static Files
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
async def read_index():
    return FileResponse('static/index.html')

@app.get("/api/status")
async def get_status():
    return {
        "connected": controller.connected,
        "calibrated": controller.is_calibrated(),
        "integration_time": controller.integration_time_us,
        "mock": controller.use_mock
    }

@app.post("/api/connect")
async def connect():
    success, msg = controller.connect()
    if not success:
        raise HTTPException(status_code=500, detail=msg)
    return {"message": msg}

@app.post("/api/optimize")
async def optimize():
    success, msg = controller.optimize_exposure()
    if not success:
        raise HTTPException(status_code=500, detail=msg)
    return {"message": msg, "integration_time": controller.integration_time_us}

class BaselineRequest(BaseModel):
    step: str # 'base', 'standard', 'dark'

@app.post("/api/baseline")
async def capture_baseline(req: BaselineRequest):
    success, msg = controller.capture_baseline(req.step)
    if not success:
        raise HTTPException(status_code=500, detail=msg)
    return {"message": msg}

@app.get("/api/measure")
async def measure():
    result, error = controller.measure_thickness()
    if error:
        raise HTTPException(status_code=400, detail=error)
    return result

@app.get("/api/spectrum")
async def get_spectrum():
    wl, counts = controller.get_spectrum()
    if wl is None:
        raise HTTPException(status_code=400, detail="Not connected")
    return {
        "wavelengths": wl.tolist(),
        "counts": counts.tolist()
    }
