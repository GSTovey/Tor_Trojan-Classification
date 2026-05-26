import csv
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
INPUT_PATH = REPO_ROOT / "data" / "csv" / "i2p.txt"
OUTPUT_PATH = REPO_ROOT / "data" / "csv" / "i2p_features.csv"


def main(input_path=INPUT_PATH, output_path=OUTPUT_PATH):
    # 读取i2p.txt文件
    with open(input_path, 'r', encoding='utf-8') as file:
        lines = file.readlines()

    # 解析数据
    data = []
    for line in lines:
        if '特征:' in line:
            feature = line.split('特征: ')[1].split(',')[0].strip()
            importance = float(line.split('重要性: ')[1].strip())
            data.append((feature, importance))

    # 按重要性降序排序
    data.sort(key=lambda x: x[1], reverse=True)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    # 写入CSV文件
    with open(output_path, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(['特征', '重要性'])  # 写入表头
        writer.writerows(data)

    print(f"CSV文件已成功生成：{output_path}")


if __name__ == "__main__":
    main()
