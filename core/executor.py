import importlib
import sys
from typing import Any

from core.query import QueryArgs


def execute(module_name: str, query_args: QueryArgs) -> dict:
    """
    动态加载执行器模块并调用其 handle(query_args) 函数。

    执行器模块须实现：
        def handle(query_args: QueryArgs) -> dict:
            return {"status_code": 200, "headers": {}, "body": ...}
    """
    # 重新加载模块以支持热更新
    if module_name in sys.modules:
        module = importlib.reload(sys.modules[module_name])
    else:
        module = importlib.import_module(module_name)

    if not hasattr(module, "handle"):
        raise AttributeError(f"执行器模块 '{module_name}' 缺少 handle(query_args) 函数")

    result = module.handle(query_args)
    return _normalize_result(result)


def _normalize_result(result: Any) -> dict:
    """确保执行器返回结果包含必要字段。"""
    if not isinstance(result, dict):
        result = {"body": result}
    result.setdefault("status_code", 200)
    result.setdefault("headers", {})
    result.setdefault("body", None)
    return result
