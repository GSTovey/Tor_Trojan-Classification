import os

import numpy as np
import pandas as pd


DROP_COLUMNS = {"src_ip", "dst_ip", "timestamp", "label", "source_file"}


def read_data(source_path):
    files = sorted(os.listdir(source_path))
    frames = []
    for file in files:
        if not file.lower().endswith(".csv"):
            continue
        path = os.path.join(source_path, file)
        data = pd.read_csv(path)
        frames.append(data)
    if not frames:
        raise ValueError(f"no csv files found in {source_path}")
    return pd.concat(frames, ignore_index=True)


def clean_features(datas):
    datas = datas.drop(columns=[c for c in DROP_COLUMNS if c in datas.columns])
    datas = datas.apply(pd.to_numeric, errors="coerce")
    return datas.replace([np.inf, -np.inf], np.nan)
