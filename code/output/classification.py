"""This Assemblyline service is amazing and does amazing things."""

import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from assemblyline.common import forge
from assemblyline_v4_service.common.base import ServiceBase
from assemblyline_v4_service.common.request import ServiceRequest
from assemblyline_v4_service.common.result import Result, ResultSection

CODE_ROOT = Path(__file__).resolve().parents[1]
if str(CODE_ROOT) not in sys.path:
    sys.path.insert(0, str(CODE_ROOT))

from output.predict import predict


class Classification(ServiceBase):
    """This Assemblyline service is amazing and does amazing things."""

    def __init__(self, config=None):
        super(Classification, self).__init__(config)
        # 创建 data 目录

    def start(self):
        self.log.info(f"start() from {self.service_attributes.name} service called")

    def execute(self, request: ServiceRequest):
        """Run the service."""
        result = Result()

        # 获取上传pcap文件和pcap文件目录，file_path是pcap文件路径，file_dir是pcap文件目录
        file_path = os.path.join(self.working_directory, f"{request.sha256}.pcap")
        subprocess.run(
            ["editcap", "-F", "pcap", request.file_path, file_path], capture_output=True
        )
        file_dir = os.path.dirname(file_path)

        # 获取分类结果
        pcap_result = predict(file_dir)
        self.log.info(len(pcap_result))

        # 计算流量统计
        total_flows = len(pcap_result)
        normal_flows = sum(1 for x in pcap_result if x == 0)  # 0表示正常流量
        abnormal_flows = sum(1 for x in pcap_result if x == 1)  # 1表示Tor_Trojan流量

        normal_ratio = (normal_flows / total_flows * 100) if total_flows > 0 else 0
        abnormal_ratio = (abnormal_flows / total_flows * 100) if total_flows > 0 else 0

        # 添加流量统计结果部分
        stats_section = ResultSection("流量统计结果")
        stats_section.add_line(f"总流量数: {total_flows}")
        stats_section.add_line(f"正常流量数: {normal_flows} ({normal_ratio:.2f}%)")
        stats_section.add_line(f"异常流量数: {abnormal_flows} ({abnormal_ratio:.2f}%)")
        result.add_section(stats_section)

        # 添加文件信息部分
        file_section = ResultSection("文件信息")
        file_section.add_line(f"文件保存路径: {file_path}")
        file_section.add_line(f"原始文件名: {request.file_name}")
        file_section.add_line(f"SHA256: {request.sha256}")
        result.add_section(file_section)

        request.result = result
