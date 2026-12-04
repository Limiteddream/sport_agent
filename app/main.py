import os
from fastapi import FastAPI
from app.web.chat_router.chat_router import chat_router
from app.web.default_page_router.default_page_router import default_router
import uvicorn
from fastapi.staticfiles import StaticFiles
from app.ai.agent.chat_agent import ChatAgent
from app.ai.agent.plan_agent import PlanAgent
from app.ai.agent.router_agent import RouterAgent
from contextlib import asynccontextmanager

# 当前文件所在目录（app/）
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
#__file__ 是 Python 内置特殊变量，代表当前这个.py 脚本文件的路径
#os.path.abspath(路径)：把路径转为绝对完整路径
#dirname()：传入文件完整路径，返回这个文件所在的文件夹目录
# 静态资源目录（app/html/）
HTML_DIR = os.path.join(BASE_DIR, "html")
#路径拼接函数，自动处理斜杠 `/` 和反斜杠 `\` 的系统差异
#Windows：`D:/project/app` + `html` → `D:/project/app/html`

# 配置异步的上下文管理器
@asynccontextmanager
async def contenttextManger(app: FastAPI):
    # 创建智能体（启动时初始化，运行时复用），- Agent 不需要每次请求，Redis、数据库连接池也不需要每次创建。
    app.state.chat_agent = ChatAgent()
    app.state.plan_agent = PlanAgent()
    app.state.router_agent = RouterAgent()
    print("创建聊天智能体")
    print("创建训练计划智能体")
    print("创建路由智能体")
    yield
    print("销毁智能体")
    app.state.chat_agent = None
    app.state.plan_agent = None
    app.state.router_agent = None


# 创建一个 fastApi 应用程序
app = FastAPI(lifespan=contenttextManger)

# 注册子路由，将子路由挂载到主应用
app.include_router(chat_router)
app.include_router(default_router)

# 配置FastAPI静态资源文件
app.mount("/static", StaticFiles(directory=HTML_DIR), name="static")
#浏览器地址栏：http://127.0.0.1:8010/static/chat.html，前缀
#本地磁盘真实文件夹路径，由/static代替

if __name__ == "__main__":
    uvicorn.run(app, host="localhost", port=8010)

