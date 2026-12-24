"""Rebuild V1 synthetic demand, then apply V2 scientific calibration."""
from pathlib import Path
import subprocess, sys
root=Path(__file__).resolve().parent
subprocess.run([sys.executable,str(root/'generate_v1.py')],check=True)
subprocess.run([sys.executable,str(root/'calibrate.py')],check=True)
