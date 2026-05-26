import argparse
import os
import sys
from uuid import uuid4
from pathlib import Path

os.environ.setdefault("LOKY_MAX_CPU_COUNT", "1")

import joblib
import pandas as pd

CODE_ROOT = Path(__file__).resolve().parents[1]
if str(CODE_ROOT) not in sys.path:
    sys.path.insert(0, str(CODE_ROOT))

from feature_extraction.data import clean_features, read_data
from feature_extraction.feature import create_commands, generate_features
from output.settings import SETTINGS


LABEL_NAMES = {
    0: "normal",
    1: "Tor_Trojan",
}


def load_model(path):
    model_obj = joblib.load(path)
    if isinstance(model_obj, dict) and "model" in model_obj:
        return (
            model_obj["model"],
            model_obj.get("features"),
            model_obj.get("label_names", LABEL_NAMES),
        )
    return model_obj, None, LABEL_NAMES


def build_feature_paths(source_path, target_dir):
    source_path = Path(source_path)
    target_dir = Path(target_dir)
    target_dir.mkdir(parents=True, exist_ok=True)
    if source_path.is_file():
        return [source_path], [target_dir / f"{source_path.stem}.csv"]
    input_paths, output_paths = create_commands(source_path, target_dir)
    return [Path(path) for path in input_paths], [Path(path) for path in output_paths]


def feature_process(source_path, target_dir):
    source_path = Path(source_path)
    run_target_dir = Path(target_dir) / f"{source_path.stem}_{uuid4().hex[:8]}"
    input_paths, output_paths = build_feature_paths(source_path, run_target_dir)
    generate_features([str(path) for path in input_paths], [str(path) for path in output_paths])
    return output_paths


def data_processs(path_or_paths):
    if isinstance(path_or_paths, (list, tuple)):
        frames = [pd.read_csv(path) for path in path_or_paths if Path(path).exists()]
        if not frames:
            raise ValueError(f"no feature csv found: {path_or_paths}")
        datas = pd.concat(frames, ignore_index=True)
    else:
        datas = read_data(path_or_paths)
    datas = clean_features(datas)
    return datas


def select_model_features(datas, feature_names):
    if feature_names is None:
        return datas
    missing = [name for name in feature_names if name not in datas.columns]
    if missing:
        raise ValueError(f"missing model features: {missing}")
    return datas[feature_names]


def normalize_pcap_path(file_path):
    raw_path = str(file_path)
    candidates = [Path(raw_path), Path(raw_path.replace("\\", "/"))]

    # In bash, an unquoted Windows-style path such as ..\data\trojan_pcap\x.pcap
    # reaches Python as ..datatrojan_pcapx.pcap. Recover the common project paths.
    for prefix in ("..data", "data"):
        for pcap_dir in ("normal_pcap", "trojan_pcap"):
            marker = f"{prefix}{pcap_dir}"
            if raw_path.startswith(marker):
                base = "../data" if prefix == "..data" else "data"
                candidates.append(Path(base) / pcap_dir / raw_path[len(marker):])

    for candidate in candidates:
        if candidate.exists():
            return candidate
    return candidates[1]


def predict(source_path=None):
    source_path = source_path if source_path is not None else SETTINGS.SOURCE_PATH
    model, feature_names, _ = load_model(SETTINGS.MODEL_PATH)
    output_paths = feature_process(source_path, SETTINGS.TARGET_PATH)
    datas = data_processs(output_paths)
    datas = select_model_features(datas, feature_names)
    result = model.predict(datas).tolist()
    return result


def predict_summary(file_path, model_path=SETTINGS.MODEL_PATH):
    file_path = normalize_pcap_path(file_path)
    model, feature_names, label_names = load_model(model_path)
    output_paths = feature_process(file_path, SETTINGS.TARGET_PATH)
    datas = data_processs(output_paths)
    datas = select_model_features(datas, feature_names)

    predictions = model.predict(datas)
    counts = pd.Series(predictions).value_counts().to_dict()
    if hasattr(model, "predict_proba"):
        probabilities = model.predict_proba(datas)
        mean_probabilities = probabilities.mean(axis=0)
        class_probabilities = {
            label_names.get(int(label), str(label)): float(mean_probabilities[index])
            for index, label in enumerate(model.classes_)
        }
        predicted_label = int(model.classes_[mean_probabilities.argmax()])
        confidence = float(mean_probabilities.max())
    else:
        predicted_label = int(pd.Series(predictions).mode().iloc[0])
        confidence = counts[predicted_label] / len(predictions)
        class_probabilities = {
            label_names.get(int(label), str(label)): count / len(predictions)
            for label, count in counts.items()
        }

    return {
        "file": str(Path(file_path).resolve()),
        "predicted_type": label_names.get(predicted_label, str(predicted_label)),
        "confidence": confidence,
        "total_flows": int(len(predictions)),
        "flow_counts": {
            label_names.get(int(label), str(label)): int(counts.get(int(label), 0))
            for label in model.classes_
        },
        "class_probabilities": class_probabilities,
    }


def main():
    parser = argparse.ArgumentParser(description="Predict traffic type for a pcap file.")
    parser.add_argument("--file", type=Path, required=True, help="pcap file to predict")
    parser.add_argument("--model-path", type=Path, default=SETTINGS.MODEL_PATH)
    args = parser.parse_args()

    summary = predict_summary(args.file, args.model_path)
    print(f"文件: {summary['file']}")
    print(f"预测类型: {summary['predicted_type']}")
    print(f"置信度: {summary['confidence']:.2%}")
    print(f"流数量: {summary['total_flows']}")
    print("类别平均概率:")
    for label, probability in summary["class_probabilities"].items():
        print(f"  {label}: {probability:.2%}")
    print("流级别预测数量:")
    for label, count in summary["flow_counts"].items():
        print(f"  {label}: {count}")


if __name__ == "__main__":
    main()
