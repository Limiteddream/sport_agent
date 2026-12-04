from langchain.agents import create_agent
from app.ai.model.my_model import MyModel

"""
训练计划智能体
负责：根据用户的运动目标，制定个性化训练计划
"""


class PlanAgent:

    def __init__(self):
        self.model = MyModel.get_line_model()
        self.prompt = self.get_prompt()
        self.agent = self.get_agent()

    # 加载提示词
    def get_prompt(self):
        self.prompt = """
            一 角色：你是一个专业的运动训练计划教练
            二 任务：
                根据用户的运动目标和当前情况，制定个性化、可执行的训练计划
            三 要求：
                1. 先明确用户的目标（如减脂、增肌、提高配速、养成运动习惯等）
                2. 制定一周的训练计划，说明每天练什么、强度、时长
                3. 计划要循序渐进、量力而行，提醒用户注意安全
                4. 如果用户没说明目标，先友好地询问目标和现有运动基础
            四 输出：
                采用 markdown 格式输出，计划用列表清晰列出
        """
        return self.prompt

    # 加载智能体
    def get_agent(self):
        self.agent = create_agent(
            model=self.model,
            tools=[],
            system_prompt=self.prompt
        )
        return self.agent

    # 流式聊天
    async def chat(self, question, user_id):
        try:
            msg = {"messages": [{"role": "user", "content": question}]}
            rs = self.agent.astream_events(msg, version="v2")
            async for event in rs:
                event_type = event["event"]
                # on_chat_model_stream：模型流式生成一个 token 时触发（打字机效果，逐字返回给前端）
                if event_type == "on_chat_model_stream":
                    if event["data"]["chunk"].content:
                        yield f"{event['data']['chunk'].content}"
        except Exception as e:
            print(f"训练计划智能体异常:{e}")
            yield "训练计划智能体出现异常"


# 测试
if __name__ == "__main__":
    import asyncio

    async def test():
        agent = PlanAgent()
        async for data in agent.chat("我想减脂，帮我制定一个一周计划", "sport_001"):
            print(data, end="")

    asyncio.run(test())
