import sys
import os

# 确保项目根目录在模块搜索路径中
sys.path.insert(0, os.path.dirname(__file__))

from flask import Flask

from config import PORT
from core import registry
from routes.admin import admin_bp
from routes.handler import handler_bp

app = Flask(__name__)
app.register_blueprint(admin_bp)
app.register_blueprint(handler_bp)


if __name__ == "__main__":
    registry.load_from_csv()
    print(f"[CommonStub] 服务启动，监听端口 {PORT}")
    app.run(host="0.0.0.0", port=PORT, debug=False)
