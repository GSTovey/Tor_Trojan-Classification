import os
import sys
from pathlib import Path

from flask import Flask, request, jsonify

CODE_ROOT = Path(__file__).resolve().parents[1]
if str(CODE_ROOT) not in sys.path:
    sys.path.insert(0, str(CODE_ROOT))

from output.predict import predict
from output.settings import SETTINGS

app = Flask(__name__)

UPLOAD_FOLDER = str(SETTINGS.SOURCE_PATH)
ALLOWED_EXTENSIONS = {'pcap'}

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/predict', methods=['POST'])
def detect():
    if 'file' not in request.files:
        return jsonify({'error': '没有文件'}), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': '没有选择文件'}), 400

    if file and allowed_file(file.filename):
        if not os.path.exists(UPLOAD_FOLDER):
            os.makedirs(UPLOAD_FOLDER)

        filepath = os.path.join(UPLOAD_FOLDER, file.filename)
        file.save(filepath)

        try:
            result = predict(UPLOAD_FOLDER)
            return jsonify({'result': result})
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    else:
        return jsonify({'error': '不支持的文件类型'}), 400

# 使用wsgi服务器运行
app = app.wsgi_app
