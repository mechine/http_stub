import json
import os
import re

from flask import Blueprint, jsonify, request

from config import EXECUTORS_DIR, RESOURCE_DIR
from core import registry

_EXECUTOR_TEMPLATE = '''\
# 自动生成，请勿手动修改
_RESPONSE = {response_json}


def handle(query_args):
    return {{"status_code": 200, "headers": {{}}, "body": _RESPONSE}}
'''

_ADMIN_HTTP_METHODS = ["GET", "POST"]

_MODULE_NAME_RE = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_]*$")

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.post("/register")
def register():
    """
    POST /admin/register
    Body (JSON 或 form): url, module
    注册 URL 与执行器模块名，持久化到 CSV。
    """
    data = request.get_json(silent=True) or request.form
    url = (data.get("url") or "").strip()
    module_name = (data.get("module") or "").strip()

    if not url or not module_name:
        return jsonify({"error": "缺少参数 url 或 module"}), 400

    registry.load_from_csv()
    existing = registry.get_module_for_url(url)
    if existing is not None:
        if existing == module_name:
            return jsonify({"message": "已存在相同注册", "url": url, "module": existing}), 200
        return jsonify({"error": "URL 已被其他模块注册", "url": url, "existing_module": existing}), 409

    registry.save_to_csv(url, module_name)
    return jsonify({"message": "注册成功", "url": url, "module": module_name}), 201


@admin_bp.route("/refresh", methods=_ADMIN_HTTP_METHODS)
def refresh():
    """GET /admin/refresh - 从 CSV 重新加载所有规则到内存。"""
    registry.load_from_csv()
    return jsonify({"message": "刷新成功", "count": len(registry.list_all())})



@admin_bp.route("/list", methods=_ADMIN_HTTP_METHODS)
def list_stubs():
    """GET /admin/list - 返回所有已注册的桩 URL 列表。"""
    return jsonify(registry.list_all())


@admin_bp.post("/register_dynamic")
def register_dynamic():
    """
    POST /admin/register_dynamic
    Body (JSON): url, module, response
    自动生成 executors/{module}.py，内容为直接返回 response 的 handle()，并注册 URL。
    """
    data = request.get_json(silent=True) or request.form
    url = (data.get("url") or "").strip()
    module = (data.get("module") or "").strip()
    response_body = data.get("response")

    if not url or not module:
        return jsonify({"error": "缺少参数 url 或 module"}), 400
    if response_body is None:
        return jsonify({"error": "缺少参数 response"}), 400
    if not _MODULE_NAME_RE.match(module):
        return jsonify({"error": "module 只能包含字母、数字和下划线，且不能以数字开头"}), 400

    module_name = f"executors.{module}"
    registry.load_from_csv()
    existing = registry.get_module_for_url(url)
    if existing is not None:
        if existing == module_name:
            return jsonify({"message": "已存在相同注册", "url": url, "module": existing}), 200
        return jsonify({"error": "URL 已被其他模块注册", "url": url, "existing_module": existing}), 409

    file_path = os.path.join(EXECUTORS_DIR, f"{module}.py")
    content = _EXECUTOR_TEMPLATE.format(response_json=json.dumps(response_body, ensure_ascii=False, indent=4))
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content)

    registry.save_to_csv(url, module_name)
    return jsonify({"message": "动态注册成功", "url": url, "module": module_name, "file": file_path}), 201


@admin_bp.post("/add_executor")
def add_executor():
    """
    POST /admin/addExecutor
    Body (JSON 或 form): name, content
    将 content 写入 executors/{name}.py，已存在则覆盖。
    """
    data = request.get_json(silent=True) or request.form
    name = (data.get("name") or "").strip()
    content = data.get("content")

    if not name or content is None:
        return jsonify({"error": "缺少参数 name 或 content"}), 400
    if not _MODULE_NAME_RE.match(name):
        return jsonify({"error": "name 只能包含字母、数字和下划线，且不能以数字开头"}), 400

    file_path = os.path.join(EXECUTORS_DIR, f"{name}.py")
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content)

    return jsonify({"message": "写入成功", "file": file_path}), 201


@admin_bp.route("/delete_executor", methods=_ADMIN_HTTP_METHODS)
def delete_executor():
    """
    POST /admin/deleteExecutor?name=
    删除 executors/{name}.py。
    """
    name = (request.args.get("name") or "").strip()

    if not name:
        return jsonify({"error": "缺少参数 name"}), 400
    if not _MODULE_NAME_RE.match(name):
        return jsonify({"error": "name 只能包含字母、数字和下划线，且不能以数字开头"}), 400

    file_path = os.path.join(EXECUTORS_DIR, f"{name}.py")
    if not os.path.isfile(file_path):
        return jsonify({"error": "文件不存在", "file": file_path}), 404

    os.remove(file_path)
    return jsonify({"message": "删除成功", "file": file_path}), 200


@admin_bp.post("/add_resource")
def add_resource():
    """
    POST /admin/addResource
    Body (JSON 或 form): name, content
    将 content 写入 resources/{name}.py，已存在则覆盖。
    """
    data = request.get_json(silent=True) or request.form
    name = (data.get("name") or "").strip()
    content = data.get("content")

    if not name or content is None:
        return jsonify({"error": "缺少参数 name 或 content"}), 400
    if not _MODULE_NAME_RE.match(name):
        return jsonify({"error": "name 只能包含字母、数字和下划线，且不能以数字开头"}), 400

    os.makedirs(RESOURCE_DIR, exist_ok=True)
    file_path = os.path.join(RESOURCE_DIR, f"{name}")
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(content)

    return jsonify({"message": "写入成功", "file": file_path}), 201


@admin_bp.route("/delete_resource", methods=_ADMIN_HTTP_METHODS)
def delete_resource():
    """
    POST /admin/deleteResource?name=
    删除 resources/{name}。
    """
    name = (request.args.get("name") or "").strip()

    if not name:
        return jsonify({"error": "缺少参数 name"}), 400
    if not _MODULE_NAME_RE.match(name):
        return jsonify({"error": "name 只能包含字母、数字和下划线，且不能以数字开头"}), 400

    file_path = os.path.join(RESOURCE_DIR, f"{name}")
    if not os.path.isfile(file_path):
        return jsonify({"error": "文件不存在", "file": file_path}), 404

    os.remove(file_path)
    return jsonify({"message": "删除成功", "file": file_path}), 200
