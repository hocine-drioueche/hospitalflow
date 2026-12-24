"""Reproduce the synthetic reference V1, V2, then V3 public aggregate calibration."""
from pathlib import Path
import subprocess,sys
root=Path(__file__).resolve().parent
for script in ('generate_v2.py','calibrate_v3.py'):
    subprocess.run([sys.executable,str(root/script)],check=True)
