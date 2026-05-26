import os
import subprocess
from pathlib import Path

files = os.listdir('../mawi_pcap')
commands = []
for file in files[1:]:
    file_path = '../mawi_pcap/' + file

    # break
    file_name = file[:file.rfind('.')]    
    command = [
        'cicflowmeter', 
        '-f', file_path, 
        '-c', f'../mawi/{file_name}.csv'
    ]
    commands.append(command)


processes = []

# 启动所有子进程
for command in commands:
    process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    processes.append(process)

# 等待所有子进程完成并获取输出
for process in processes:
    stdout, stderr = process.communicate()
    print("标准输出:")
    print(stdout.decode())
    print("返回码:", process.returncode)
