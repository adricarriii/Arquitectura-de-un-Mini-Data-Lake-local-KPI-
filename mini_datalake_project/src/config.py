from pathlib import Path

# Directorio base del proyecto (carpeta que contiene data/, src/, figs/)
BASE_DIR = Path(__file__).resolve().parents[1]

DATA_DIR = BASE_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
SERVING_DIR = DATA_DIR / "serving"

FIGS_DIR = BASE_DIR / "figs"