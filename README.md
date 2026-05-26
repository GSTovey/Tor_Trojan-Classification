# Tor Trojan Classification

这个项目用于从网络抓包文件中提取流量特征，并训练一个二分类模型来区分正常流量和 Tor Trojan 流量。项目包含特征提取、模型训练、命令行预测、Flask 接口和 Assemblyline 服务封装。

## 项目用途

- 将 `.pcap` 或 `.pcapng` 抓包文件转换为按流统计的 CSV 特征。
- 使用正常流量和 Tor Trojan 流量特征训练 `HistGradientBoostingClassifier` 模型。
- 对新的抓包文件进行预测，输出预测类别、置信度、流数量和类别概率。
- 通过 Flask `/predict` 接口或 Assemblyline 服务集成分类能力。

## 目录结构

```text
.
├── code/
│   ├── run.py                         # 训练入口
│   ├── predict.py                     # 命令行预测入口
│   ├── training/stream_pcap_train.py  # 特征提取、训练和评估
│   ├── feature_extraction/            # 基于 cicflowmeter 的特征提取代码
│   └── output/                        # 预测、接口、模型和服务封装
├── data/
│   ├── normal_pcap/                   # 正常流量原始 pcap，默认不提交
│   ├── trojan_pcap/                   # Tor Trojan 原始 pcap，默认不提交
│   └── features/                      # 由 pcap 提取出的 CSV 特征，默认不提交
├── Dockerfile
├── docker-compose.yml
└── environment.yml
```

## 数据说明

原始抓包文件和由抓包生成的特征文件可能包含敏感网络信息，本仓库默认忽略以下文件，不应提交到 GitHub：

- `*.pcap`
- `*.pcapng`
- `data/pcap/`
- `data/normal_pcap/`
- `data/trojan_pcap/`
- `data/features/**/*.csv`

如果需要复现实验，请在本地自行准备数据，并放到对应目录：

```text
data/normal_pcap/
data/trojan_pcap/
```

## 本地环境

使用 Conda 创建运行环境：

```bash
conda env create -f environment.yml
conda activate tor-trojan-classification
```

主要依赖包括：

- Python 3.10
- pandas
- numpy
- scikit-learn
- joblib
- scapy
- flask

## 训练模型

默认训练入口会读取：

- 正常流量：`data/normal_pcap/`
- Tor Trojan 流量：`data/trojan_pcap/`

然后生成特征 CSV，并保存模型到 `code/output/models/tor_trojan_histgb.joblib`。

```bash
python code/run.py
```

如果需要覆盖已生成的特征文件：

```bash
python code/run.py --overwrite
```

也可以手动指定输入、输出和模型路径：

```bash
python code/run.py \
  --normal-pcap-dir data/normal_pcap \
  --trojan-pcap-dir data/trojan_pcap \
  --normal-feature-dir data/features/normal \
  --trojan-feature-dir data/features/tor_trojan \
  --model-path code/output/models/tor_trojan_histgb.joblib
```

## 命令行预测

训练完成或已有模型后，可以对单个 pcap 文件预测：

```bash
python code/predict.py --file path/to/sample.pcap
```

输出内容包括：

- 文件路径
- 预测类型
- 置信度
- 总流数量
- 类别平均概率
- 流级别预测数量

## Flask 接口

`code/output/server.py` 提供 `/predict` 上传接口，接收 `file` 字段中的 `.pcap` 文件。

示例请求：

```bash
curl -F "file=@path/to/sample.pcap" http://127.0.0.1:5000/predict
```

## Docker 使用

构建镜像：

```bash
docker compose build
```

启动容器：

```bash
docker compose up -d
```

进入容器后可执行训练或预测命令：

```bash
docker exec -it awyz-2-trojan bash
python code/run.py
python code/predict.py --file path/to/sample.pcap
```

注意：`.dockerignore` 已忽略原始 pcap 文件。需要在容器内训练时，可以通过挂载数据目录或在本地生成特征后再运行。

## GitHub 提交注意事项

提交前检查暂存内容：

```bash
git status --short
git diff --cached --name-only
```

确认输出中不包含 `.pcap`、`.pcapng` 或 `data/features/**/*.csv` 文件后再提交和推送。
