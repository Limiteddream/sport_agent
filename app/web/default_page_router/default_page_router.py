from fastapi import APIRouter
from fastapi.responses import RedirectResponse  # 重定向响应，浏览器访问接口之后，服务器告诉浏览器：你去访问另外一个地址

# 创建一个子路由应用程序
default_router = APIRouter()


# 定义一个默认访问接口
@default_router.get("/")
async def default_page():
    return RedirectResponse(url="/static/chat.html")
    #接口返回重定向对象