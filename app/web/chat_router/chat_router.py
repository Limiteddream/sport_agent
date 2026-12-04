from fastapi import APIRouter   #路由分组工具，用来创建子路由
from fastapi import Request
import json
from fastapi.responses import StreamingResponse

# 创建一个子路由应用程序
chat_router = APIRouter()


# 定义一个聊天接口（SSE 流式）
@chat_router.get("/chat")
async def chat(question: str, user_id: str, req: Request):
    # 第一步：路由智能体识别意图
    router_agent = req.app.state.router_agent
    rs = router_agent.chat_invoke(question)

    # 第二步：根据路由结果分发到对应智能体
    if rs.get("agent") == "plan":
        agent = req.app.state.plan_agent
    else:
        agent = req.app.state.chat_agent

    # 流式生成器
    async def generate():
        try:
            if agent is None:
                data = {"data": "系统异常，智能体获取失败", "done": True, "error": True}
                yield f"data:{json.dumps(data, ensure_ascii=False)}\n\n"
                return
            async for c in agent.chat(question, user_id):
                # 流式正在传输，设置 done=False 表示正在输出
                data = {"data": c, "done": False}
                yield f"data:{json.dumps(data, ensure_ascii=False)}\n\n"
            # 流式输出结束，设置 done=True 表示关闭
            data = {"data": "", "done": True}
            yield f"data:{json.dumps(data, ensure_ascii=False)}\n\n"
        except Exception as e:
            print(f"聊天流式异常：{e}")
            data = {"data": "聊天流式异常", "done": True, "error": True}
            yield f"data:{json.dumps(data, ensure_ascii=False)}\n\n"

    return StreamingResponse(generate(), media_type="text/event-stream")
