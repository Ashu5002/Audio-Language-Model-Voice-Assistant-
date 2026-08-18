"""
Cloud entrypoint for Streamlit Community Cloud.

The main app lives in src/main.py. This wrapper keeps the app path simple when
deploying from GitHub.
"""

import runpy
from pathlib import Path


APP_PATH = Path(__file__).parent / "src" / "main.py"
runpy.run_path(str(APP_PATH), run_name="__main__")
