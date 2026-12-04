# Sport Agent 运动健康智能助手

## 项目简介

基于 FastAPI、LangChain 和 LangGraph 构建的运动健康 Agent 系统，支持运动记录、运动数据查询、图表生成、训练计划生成、流式对话和多层记忆管理。

## 技术栈

| 模块 | 技术 |
|---|---|
| 后端 | Python、FastAPI、Uvicorn、SSE |
| AI 与 Agent | LangChain、LangGraph、OpenAI 兼容接口、DashScope |
| Agent | Router Agent、Chat Agent、Plan Agent |
| 记忆 | Redis、ChromaDB、LangGraph Checkpointer |
| 数据与可视化 | MySQL、PyECharts |

## 系统架构

```text
浏览器聊天页面
      │
      │ SSE
      ▼
   FastAPI
      │
 Router Agent
   ┌───┴────┐
   ▼        ▼
ChatAgent  PlanAgent
   │
   ├── 运动记录
   ├── 数据查询
   ├── 图表生成
   └── 多层记忆
```

## 本地启动

1. 使用 PyCharm 打开项目，创建 Python 虚拟环境并安装 `requirements.txt` 中的依赖。
2. 启动 MySQL 和 Redis。
3. 在项目根目录创建 `.env`，配置数据库、Redis、ChromaDB、模型和 API Key。
4. 运行 `database/init_db.py`。
5. 运行 `app/main.py`，服务默认端口为 `8010`。
6. 打开 `http://localhost:8010/static/chat.html`。
