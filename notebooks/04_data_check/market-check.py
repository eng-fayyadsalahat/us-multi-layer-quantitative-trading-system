from pathlib import Path
from dotenv import load_dotenv
import os

PROJECT_ROOT = Path(__file__).resolve().parent.parent

load_dotenv(PROJECT_ROOT / ".env")

api_key = os.getenv("FRED_API_KEY")

if api_key:
    print("SUCCESS: FRED API key loaded.")
    print(f"Key length: {len(api_key)}")
else:
    print("ERROR: FRED API key not found.")