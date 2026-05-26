import argparse
import os
import sys
from pathlib import Path

os.environ.setdefault("LOKY_MAX_CPU_COUNT", "1")

import joblib
import numpy as np
import pandas as pd
from scapy.utils import PcapReader
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import accuracy_score, classification_report
from sklearn.model_selection import train_test_split

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "code") not in sys.path:
    sys.path.insert(0, str(ROOT / "code"))

from feature_extraction.cicflowmeter.src.cicflowmeter.flow_session import FlowSession


DROP_COLUMNS = {"src_ip", "dst_ip", "timestamp", "label", "source_file"}
LABEL_NAMES = {
    0: "normal",
    1: "Tor_Trojan",
}
DEFAULT_MODEL_PATH = ROOT / "code" / "output" / "models" / "tor_trojan_histgb.joblib"
DEFAULT_FEATURE_ROOT = ROOT / "data" / "features"


def iter_pcaps(path: Path):
    if path.is_file():
        yield path
        return
    for pattern in ("*.pcap", "*.pcapng"):
        for pcap_path in sorted(path.glob(pattern)):
            yield pcap_path


def extract_pcap_to_csv(input_path: Path, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    setattr(FlowSession, "output_mode", "csv")
    setattr(FlowSession, "output", str(output_path))
    setattr(FlowSession, "fields", None)
    setattr(FlowSession, "verbose", False)

    session = FlowSession()
    with PcapReader(str(input_path)) as reader:
        for packet in reader:
            session.on_packet_received(packet)
    session.garbage_collect(None)
    del session.output_writer


def extract_dir(input_path: Path, output_dir: Path, overwrite: bool = False) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    pcap_paths = list(iter_pcaps(input_path))
    if not pcap_paths:
        raise ValueError(f"no pcap files found in {input_path}")
    for pcap_path in iter_pcaps(input_path):
        output_path = output_dir / f"{pcap_path.stem}.csv"
        if output_path.exists() and not overwrite and output_path.stat().st_size > 0:
            continue
        print(f"extract {pcap_path} -> {output_path}", flush=True)
        extract_pcap_to_csv(pcap_path, output_path)


def read_csvs(path: Path, label: int) -> pd.DataFrame:
    frames = []
    paths = [path] if path.is_file() else sorted(path.glob("*.csv"))
    for csv_path in paths:
        df = pd.read_csv(csv_path)
        if len(df) == 0:
            continue
        df["label"] = label
        df["source_file"] = csv_path.stem
        frames.append(df)
    if not frames:
        raise ValueError(f"no rows found in {path}")
    return pd.concat(frames, ignore_index=True)


def numeric_features(data: pd.DataFrame) -> list[str]:
    candidates = [c for c in data.columns if c not in DROP_COLUMNS]
    numeric = data[candidates].apply(pd.to_numeric, errors="coerce")
    usable = [c for c in numeric.columns if not numeric[c].isna().all()]
    return usable


def train_and_eval(
    normal_csv_dir: Path,
    trojan_csv_dir: Path,
    model_path: Path | None,
) -> None:
    normal = read_csvs(normal_csv_dir, 0)
    trojan = read_csvs(trojan_csv_dir, 1)
    common = [c for c in normal.columns if c in trojan.columns and c not in DROP_COLUMNS]
    data = pd.concat(
        [
            normal[common + ["label"]],
            trojan[common + ["label"]],
        ],
        ignore_index=True,
    )
    data = data.drop_duplicates(ignore_index=True)
    common = numeric_features(data[common + ["label"]])
    x = data[common].apply(pd.to_numeric, errors="coerce")
    x = x.replace([np.inf, -np.inf], np.nan)
    y = data["label"].astype(int)

    x_train, x_test, y_train, y_test = train_test_split(
        x, y, test_size=0.2, random_state=42, stratify=y
    )
    model = HistGradientBoostingClassifier(
        random_state=42,
        learning_rate=0.08,
        max_iter=160,
        early_stopping=False,
        class_weight="balanced",
    )
    model.fit(x_train, y_train)
    pred = model.predict(x_test)
    print("=" * 50)
    print("模型评估结果：\n", classification_report(y_test, pred, labels=[0, 1]))
    print("=" * 50)
    print("Test Acc: {0:>6.2%}".format(accuracy_score(y_test, pred)))
    if model_path is not None:
        model_path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(
            {
                "model": model,
                "features": common,
                "label_names": LABEL_NAMES,
                "feature_dirs": {
                    "normal": str(normal_csv_dir),
                    "Tor_Trojan": str(trojan_csv_dir),
                },
                "random_state": 42,
            },
            model_path,
        )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--normal-pcap-dir", type=Path, default=ROOT / "data" / "normal_pcap")
    parser.add_argument("--trojan-pcap-dir", type=Path, default=ROOT / "data" / "trojan_pcap")
    parser.add_argument("--normal-feature-dir", type=Path, default=DEFAULT_FEATURE_ROOT / "normal")
    parser.add_argument("--trojan-feature-dir", type=Path, default=DEFAULT_FEATURE_ROOT / "tor_trojan")
    parser.add_argument("--model-path", type=Path, default=DEFAULT_MODEL_PATH)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()

    extract_dir(args.normal_pcap_dir, args.normal_feature_dir, args.overwrite)
    extract_dir(args.trojan_pcap_dir, args.trojan_feature_dir, args.overwrite)
    train_and_eval(args.normal_feature_dir, args.trojan_feature_dir, args.model_path)


if __name__ == "__main__":
    main()
