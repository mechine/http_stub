"""
示例执行器 —— 直接返回固定的 JSON 响应。

执行器接口约定：
    def handle(query_args: QueryArgs) -> dict:
        return {
            "status_code": int,          # HTTP 状态码
            "headers":     dict,         # 响应头（可选）
            "body":        any,          # 响应体（可序列化为 JSON）
        }
"""
from core.query import QueryArgs


def handle(query_args: QueryArgs) -> dict:
    return {
        "status_code": 200,
        "headers": {"X-Stub": "example"},
        "body": {
            "message": "Hello from example executor!",
            "echo": {
                "url": query_args.url,
                "method": query_args.method,
                "query_params": query_args.query_params,
                "json_body": query_args.json_body,
            },
        },
    }
