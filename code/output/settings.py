from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]


class Settings:
    def __init__(self):
        self.SOURCE_PATH = REPO_ROOT / "data" / "pcap" / "uploads"
        self.TARGET_PATH = REPO_ROOT / "data" / "features" / "predict_temp"
        self.MODEL_PATH = REPO_ROOT / "code" / "output" / "models" / "tor_trojan_histgb.joblib"


SETTINGS = Settings()
