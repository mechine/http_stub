import csv
import os
from threading import Lock

from config import CSV_FILE

_registry: dict[str, str] = {}
_lock = Lock()


def load_from_csv() -> None:
    """从 CSV 文件加载所有 URL→模块名 映射到内存。"""
    global _registry
    if not os.path.exists(CSV_FILE):
        return
    new_registry: dict[str, str] = {}
    with open(CSV_FILE, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            url = row.get("url", "").strip()
            module = row.get("module", "").strip()
            if url and module:
                new_registry[url] = module
    with _lock:
        _registry = new_registry


def save_to_csv(url: str, module_name: str) -> None:
    """将新的 URL→模块名 写入 CSV，并更新内存缓存。"""
    file_exists = os.path.exists(CSV_FILE)
    with open(CSV_FILE, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["url", "module"])
        if not file_exists:
            writer.writeheader()
        writer.writerow({"url": url, "module": module_name})
    with _lock:
        _registry[url] = module_name


def get_module_for_url(url: str) -> str | None:
    """精确匹配 URL，返回对应的模块名，未找到返回 None。"""
    with _lock:
        return _registry.get(url)


def list_all() -> list[dict]:
    """返回所有注册项列表。"""
    with _lock:
        return [{"url": url, "module": module} for url, module in _registry.items()]
