# PostgreSQL as Redis

使用 Python、FastAPI、SQLAlchemy (异步) 实现 PostgreSQL 替代 Redis 五大核心功能的示例项目。

## 功能特性

### 1. 缓存 (Cache)
- 使用 PostgreSQL 表实现高性能缓存
- 支持 TTL 过期自动清理
- JSONB 存储任意数据

### 2. 消息队列 (Queue)
- 使用 SKIP LOCKED 实现并发安全的队列
- 支持多消费者并发处理
- 任务状态管理

### 3. 排行榜 (Leaderboard)
- 实时分数更新
- 支持排名查询
- 支持 Top N 查询

### 4. Session 存储
- 用户会话管理
- 自动过期

### 5. Pub/Sub
- 使用 PostgreSQL LISTEN/NOTIFY 实现
- WebSocket 实时推送

## 项目结构

```
postgresql_study/
├── alembic/              # 数据库迁移
├── app/
│   ├── main.py           # FastAPI 应用
│   ├── config.py         # 配置
│   ├── database.py       # 数据库连接
│   ├── models.py         # SQLAlchemy 模型
│   ├── schemas.py        # Pydantic schemas
│   ├── routers/          # API 路由
│   └── services/         # 业务逻辑
├── init_db.py            # 数据库初始化脚本
├── pyproject.toml        # 项目配置与依赖
├── uv.lock               # 依赖锁定文件
└── .env                  # 环境配置
```

## 安装运行

### 使用 uv (推荐)

```bash
# 1. 安装 uv
curl -LsSf https://astral.sh/uv/install.sh | sh

# 2. 同步依赖
uv sync

# 3. 初始化数据库
uv run python init_db.py

# 4. 启动服务
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### 使用 pip

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 初始化数据库
python init_db.py

# 3. 启动服务
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## API 文档

启动后访问 http://localhost:8000/docs 查看 Swagger 文档。

## API 使用示例

### 缓存 API

```bash
# 设置缓存
curl -X POST http://localhost:8000/api/cache \
  -H "Content-Type: application/json" \
  -d '{"key": "user:123", "value": {"name": "Alice"}, "ttl_seconds": 3600}'

# 获取缓存
curl http://localhost:8000/api/cache/user:123

# 删除缓存
curl -X DELETE http://localhost:8000/api/cache/user:123
```

### 队列 API

```bash
# 入队
curl -X POST http://localhost:8000/api/queue/enqueue \
  -H "Content-Type: application/json" \
  -d '{"payload": {"task": "send_email", "to": "user@example.com"}}'

# 出队 (并发安全)
curl -X POST http://localhost:8000/api/queue/dequeue

# 获取队列大小
curl http://localhost:8000/api/queue/size
```

### 排行榜 API

```bash
# 更新分数
curl -X POST http://localhost:8000/api/leaderboard/score \
  -H "Content-Type: application/json" \
  -d '{"user_id": "player1", "score": 1000}'

# 获取 Top N
curl http://localhost:8000/api/leaderboard/top/10
```

### Session API

```bash
# 创建 Session
curl -X POST http://localhost:8000/api/session \
  -H "Content-Type: application/json" \
  -d '{"data": {"user_id": "alice"}, "ttl_seconds": 7200}'

# 获取 Session
curl http://localhost:8000/api/session/{session_id}
```

### Pub/Sub API

```bash
# 发布消息
curl -X POST http://localhost:8000/api/pubsub/publish \
  -H "Content-Type: application/json" \
  -d '{"channel": "events", "payload": {"type": "user_login", "user_id": 123}}'

# WebSocket 订阅
ws://localhost:8000/api/pubsub/events
```

## 技术要点

1. **异步**: 使用 AsyncSession + asyncpg 驱动
2. **SKIP LOCKED**: 队列并发安全出队
3. **JSONB**: 灵活存储任意数据
4. **LISTEN/NOTIFY**: PostgreSQL 原生 Pub/Sub
5. **索引**: 优化查询性能

## 数据库

- PostgreSQL 14+
- 需要 asyncpg 驱动支持
