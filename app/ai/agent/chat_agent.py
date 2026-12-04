from langchain.agents import create_agent
from app.ai.model.my_model import MyModel
from app.ai.tool.record_workout_tool import record_workout_tool
from app.ai.tool.query_workout_tool import query_workout_tool
from app.ai.tool.workout_chart_tool import workout_chart_tool
from app.ai.memory.save.conversation_manager import ConversationManager
from app.ai.memory.retrieval.memory_manager import MemoryManager
from langgraph.checkpoint.memory import InMemorySaver

"""
运动健康聊天智能体（已接入四层记忆 + Checkpointer 短期记忆）
负责：日常聊天、运动记录、查询统计、打卡图表
每轮对话流程：保存用户输入 → 组装记忆 Prompt → LLM 回答 → 保存 AI 回复 → 更新记忆
"""


class ChatAgent:

    def __init__(self):
        self.model = MyModel.get_line_model()
        self.tools = self.get_tools()
        # Checkpointer 短期记忆（保存 Agent 运行状态，同一 thread_id 共享历史）
        self.checkpointer = InMemorySaver()
        self.agent = self.get_agent()

    # 加载工具
    def get_tools(self):
        return [record_workout_tool, query_workout_tool, workout_chart_tool]

    # 加载智能体（不传 system_prompt，每轮从四层记忆动态组装）
    def get_agent(self):
        self.agent = create_agent(
            model=self.model,
            tools=self.tools,
            checkpointer=self.checkpointer  # 启用 Checkpointer 短期记忆
        )
        return self.agent

    # 同步聊天
    def chat_invoke(self, question, user_id="sport_default"):
        try:
            # 1. 创建对话管理器（session 就用 user_id 区分）
            manager = ConversationManager(user_id, user_id)
            memory_manager = MemoryManager(manager)  # ← 创建"记忆更新调度器"
            # 2. 保存用户消息到窗口记忆
            manager.save_user(question)              # ← 写记忆：用户消息进 L1
            # 3. 组装带四层记忆的 Prompt
            messages = manager.build_prompt(question)
            # 指定对话线程（同一 user_id 共享 Checkpointer 历史）
            config = {"configurable": {"thread_id": user_id}}
            # 4. 调用大模型
            rs = self.agent.invoke({"messages": messages}, config)
            answer = rs["messages"][-1].content
            # 5. 保存 AI 回复 + 更新记忆
            manager.save_ai(answer)
            memory_manager.update(question)
            return answer
        except Exception as e:
            print(f"同步聊天出现异常:{e}")
            return "同步聊天出现异常"

    # 异步流式聊天
    async def chat(self, question, user_id):
        try:
            manager = ConversationManager(user_id, user_id)
            memory_manager = MemoryManager(manager)
            manager.save_user(question)
            messages = manager.build_prompt(question)   #进到 `PromptBuilder.build(question)`，**按固定顺序读四层记忆**
            # 指定对话线程（同一 user_id 共享 Checkpointer 历史）
            config = {"configurable": {"thread_id": user_id}}
            full_answer = ""
            rs = self.agent.astream_events({"messages": messages}, config, version="v2")
            async for event in rs:
                # astream_events 会监听 Agent 执行的每个阶段，event["event"] 是当前事件类型
                event_type = event["event"]
                # 工具开始执行时触发（提示"正在调用工具"，给用户反馈）
                if event_type == "on_tool_start":
                    yield f"\n 开始执行工具:{event['name']}\n"
                # 工具执行完毕时触发
                if event_type == "on_tool_end":
                    yield f"\n 工具:{event['name']} 执行完毕\n"
                # 模型流式生成一个 token 时触发（打字机效果的核心，逐字返回给前端）
                if event_type == "on_chat_model_stream":
                    if event["data"]["chunk"].content:
                        full_answer += event["data"]["chunk"].content
                        yield f"{event['data']['chunk'].content}"
            # 保存 AI 回复 + 更新记忆
            manager.save_ai(full_answer)
            memory_manager.update(question)
        except Exception as e:
            print(f"异步聊天出现异常:{e}")
            yield "异步聊天出现异常"


# 测试流式输出
if __name__ == "__main__":
    import asyncio

    async def test_stream():
        agent = ChatAgent()
        async for data in agent.chat("我今天跑了5公里", "sport_001"):
            print(data, end="")

    asyncio.run(test_stream())
