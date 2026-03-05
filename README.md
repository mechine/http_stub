# 通用http桩

## 概要

本项目是一个基于 Python（Flask）的 HTTP 服务，为开发者提供桩（Stub）服务：当外部系统尚未就绪时，可先用本服务替代外部依赖，通过自定义执行器模块返回模拟响应，解耦开发依赖。

## 技术栈

- **框架**：Flask
- **持久化**：CSV 文件（`stubs.csv`）
- **执行器**：Python 模块（动态加载）
- **URL 匹配**：精确匹配
- **容器化**：Docker（CentOS Stream 9 minimal / x86_64）

## 项目结构

```
commonStub/
├── app.py                  # Flask 应用入口
├── config.py               # 配置（端口、数据目录、CSV路径、执行器目录、资源目录）
├── Dockerfile              # Docker 镜像构建文件
├── .dockerignore           # Docker 构建排除规则
├── stubs.csv               # URL注册表（运行时自动创建）
├── core/
│   ├── registry.py         # URL注册管理（CSV读写、内存缓存）
│   ├── query.py            # QueryArgs 数据结构与解析
│   └── executor.py         # 执行器动态加载与调用
├── routes/
│   ├── admin.py            # 管理接口路由（/admin/*）
│   └── handler.py          # 通用请求捕获路由（/*）
└── executors/
    └── example.py          # 示例执行器
└── resources/               # 资源文件目录（运行时按需创建）
```

## 子功能

0. **register**：注册桩 URL 与执行器模块名
1. **handle**：接受所有请求，`/admin/` 开头的本地处理，其他 URL 路由到执行器
2. **parseQuery**：提取请求信息（请求头、查询参数、表单、JSON body），封装为 `QueryArgs`
3. **executeQuery**：动态加载执行器模块，调用 `handle(query_args)` 并返回结果

## 管理接口（/admin/*）

### POST /admin/register

注册 URL 与已有执行器模块。

- 入参：`url`（桩路径）、`module`（可导入的模块名，如 `executors.example`）
- 执行：持久化到 `stubs.csv`，更新内存注册表
- 幂等：URL 与模块均相同时返回 200；URL 已存在但模块不同时返回 409

### POST /admin/register_dynamic

动态注册 URL，自动生成执行器文件。

- 入参：`url`、`module`（文件名，仅限字母/数字/下划线）、`response`（任意 JSON，作为响应 body）
- 执行：在 `executors/{module}.py` 生成直接返回 `response` 的执行器文件，并注册
- 幂等：与 `/admin/register` 相同的冲突检测逻辑

### GET /admin/refresh

从 `stubs.csv` 重新加载所有规则到内存。

### GET /admin/list

返回所有已注册的桩 URL 列表。

### POST /admin/add_executor

上传执行器文件，写入 `executors/` 目录。

- 入参（JSON 或 form）：`name`（文件名，不含扩展名）、`content`（文件内容）
- 执行：将 `content` 写入 `executors/{name}.py`，已存在则覆盖
- `name` 须匹配 `^[a-zA-Z_][a-zA-Z0-9_]*$`

### POST /admin/delete_executor

删除执行器文件。

- 入参（query string）：`name`
- 执行：删除 `executors/{name}.py`，文件不存在返回 404

### POST /admin/add_resource

上传资源文件，写入 `resources/` 目录。

- 入参（JSON 或 form）：`name`（文件名，不含扩展名）、`content`（文件内容）
- 执行：将 `content` 写入 `resources/{name}.py`，已存在则覆盖；目录不存在时自动创建
- `name` 须匹配 `^[a-zA-Z_][a-zA-Z0-9_]*$`

### POST /admin/delete_resource

删除资源文件。

- 入参（query string）：`name`
- 执行：删除 `resource/{name}.py`，文件不存在返回 404

## handle 功能

解析请求体的所有参数，封装为 `QueryArgs`，然后以 `url` 精确匹配注册表，找到对应执行器模块名后调用执行器。未注册的 URL 返回 404。

## QueryArgs 结构

```python
@dataclass
class QueryArgs:
    url: str            # 请求路径
    method: str         # HTTP 方法
    headers: dict       # 请求头
    query_params: dict  # URL 查询参数
    form_data: dict     # 表单数据
    json_body: any      # JSON 请求体
    raw_body: bytes     # 原始请求体
```

## 执行器接口约定

每个执行器模块须实现：

```python
def handle(query_args: QueryArgs) -> dict:
    return {
        "status_code": 200,       # HTTP 状态码
        "headers": {},            # 响应头（可选）
        "body": {...},            # 响应体（任意可序列化内容）
    }
```

## 示例执行器

`executors/example.py`：直接返回固定 JSON，并将请求信息原样 echo 回去，可用于快速验证桩是否生效。

## 快速开始

```bash
pip install flask
python app.py

# 注册一个桩（引用已有执行器）
curl -X POST http://localhost:8080/admin/register \
  -H "Content-Type: application/json" \
  -d '{"url": "/api/hello", "module": "executors.example"}'

# 动态注册一个桩（自动生成执行器）
curl -X POST http://localhost:8080/admin/register_dynamic \
  -H "Content-Type: application/json" \
  -d '{"url": "/api/foo", "module": "foo_stub", "response": {"code": 0, "data": "ok"}}'

# 调用桩
curl http://localhost:8080/api/hello
curl http://localhost:8080/api/foo

# 上传执行器文件
curl -X POST http://localhost:8080/admin/add_executor \
  -H "Content-Type: application/json" \
  -d '{"name": "my_exec", "content": "def handle(q):\n    return {\"status_code\":200,\"body\":\"hello\"}"}'

# 删除执行器文件
curl -X POST "http://localhost:8080/admin/delete_executor?name=my_exec"

# 上传资源文件
curl -X POST http://localhost:8080/admin/add_resource \
  -H "Content-Type: application/json" \
  -d '{"name": "my_data", "content": "DATA = {\"key\": \"value\"}"}'

# 删除资源文件
curl -X POST "http://localhost:8080/admin/delete_resource?name=my_data"
```

## 环境变量

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `STUB_PORT` | `8080` | 服务监听端口 |
| `STUB_DATA_DIR` | 项目根目录 | 数据根目录（executors、resources、stubs.csv 均位于此下） |
| `STUB_CSV` | `{DATA_DIR}/stubs.csv` | CSV 注册表路径（可单独覆盖） |

## Docker 部署

### 构建镜像

```bash
docker build -t common-stub .
```

### 运行容器

```bash
# 基本运行（默认 8080 端口，挂载宿主机目录持久化数据）
docker run -d -p 8080:8080 -v /host/stub-data:/data common-stub

# 指定端口（宿主机和容器端口需一致）
docker run -d -p 9090:9090 -e STUB_PORT=9090 -v /host/stub-data:/data common-stub
```

### 数据目录说明

挂载宿主机目录到容器 `/data` 后，运行时数据结构为：

```
/data/
├── executors/     # 执行器文件
├── resources/     # 资源文件
└── stubs.csv      # URL 注册表
```

容器首次启动时会自动创建 `executors/` 和 `resources/` 子目录。注册的桩和上传的文件均持久化在挂载目录中，容器重启后数据不丢失。
