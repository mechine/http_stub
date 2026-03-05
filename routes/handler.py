from flask import Blueprint, jsonify, request

from core import executor, registry
from core.query import parse_query

handler_bp = Blueprint("handler", __name__)

_HTTP_METHODS = ["GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"]


@handler_bp.route("/<path:path>", methods=_HTTP_METHODS)
def handle(path: str):
    """
    捕获所有非 /admin/ 的请求。
    1. 解析请求 → QueryArgs
    2. 查找注册的执行器模块
    3. 调用执行器，返回响应
    """
    query_args = parse_query(request)
    module_name = registry.get_module_for_url(query_args.url)

    if module_name is None:
        return jsonify({"error": f"未注册的 URL: {query_args.url}"}), 404

    try:
        result = executor.execute(module_name, query_args)
    except Exception as e:
        return jsonify({"error": f"执行器异常: {str(e)}"}), 500

    response = jsonify(result["body"])
    response.status_code = result["status_code"]
    for key, value in result["headers"].items():
        response.headers[key] = value
    return response
