import os
from pathlib import Path

from scapy.utils import PcapReader

from feature_extraction.cicflowmeter.src.cicflowmeter.flow_session import FlowSession


def create_commands(source_path, target_path):
    input_paths, output_paths = [], []
    files = sorted(os.listdir(source_path))
    for file in files:
        if Path(file).suffix.lower() not in {".pcap", ".pcapng"}:
            continue
        file_path = os.path.join(source_path, file)
        input_paths.append(file_path)
        file_name = file[: file.rfind(".")]

        output_path = os.path.join(target_path, file_name) + ".csv"
        output_paths.append(output_path)

    return input_paths, output_paths


def generate_features(input_paths, output_paths):
    for input_path, output_path in zip(input_paths, output_paths):
        extract_pcap_to_csv(input_path, output_path)


def extract_pcap_to_csv(input_path, output_path):
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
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
