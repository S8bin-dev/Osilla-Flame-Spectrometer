import subprocess
import webbrowser
import time
import sys
import os

def main():
    print("="*40)
    print("Starting Spectrometer Pro...")
    print("="*40)

    # 1. Start the Server
    # We use sys.executable to ensure we use the same python (venv)
    cmd = [sys.executable, "-m", "uvicorn", "app:app", "--port", "8000", "--host", "127.0.0.1"]
    
    # Pass through arguments (like --mock)
    if "--mock" in sys.argv:
        cmd.append("--mock")
        print("[INFO] Launching in MOCK MODE")

    print("   > Launching Server...")
    # Start as a subprocess
    process = subprocess.Popen(cmd)

    # 2. Wait for server to spin up
    print("   > Waiting for startup...")
    time.sleep(2)

    # 3. Open Browser
    url = "http://localhost:8000"
    print(f"   > Opening {url}")
    webbrowser.open(url)

    print("\n   ✓ App is running! Press Ctrl+C to stop.")
    
    try:
        process.wait()
    except KeyboardInterrupt:
        print("\n   > Stopping Server...")
        process.terminate()
        print("   > Goodbye!")

if __name__ == "__main__":
    main()
