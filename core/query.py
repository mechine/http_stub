from dataclasses import dataclass, field
from typing import Any

from flask import Request


@dataclass
class QueryArgs:
    url: str
    method: str
    headers: dict = field(default_factory=dict)
    query_params: dict = field(default_factory=dict)
    form_data: dict = field(default_factory=dict)
    json_body: Any = None
    raw_body: bytes = b""


def parse_query(request: Request) -> QueryArgs:
    """从 Flask request 对象提取所有参数，封装为 QueryArgs。"""
    return QueryArgs(
        url=request.path,
        method=request.method,
        headers=dict(request.headers),
        query_params=request.args.to_dict(),
        form_data=request.form.to_dict(),
        json_body=request.get_json(silent=True, force=True),
        raw_body=request.get_data(),
    )
