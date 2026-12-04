import json
from langchain.agents import create_agent
from app.ai.model.my_model import MyModel

"""
路由智能体
负责：识别用户意图，把请求分发到 聊天智能体 或 训练计划智能体
"""

class RouterAgent:

    def __init__(self):
        self.model = MyModel.get_line_model()
        self.prompt = self.get_prompt()
        self.agent = self.get_agent()

    # 加载提示词
    def get_prompt(self):
        self.prompt = """
            一 角色：你是一个智能体路由助手
            二 任务：分析用户输入，判断应该交给哪个智能体处理，只做路由判断，不回答问题
            三 可选的智能体：
                1. chat（聊天智能体）：日常聊天、记录运动、查询运动统计、生成运动图表
                2. plan（训练计划智能体）：制定训练计划、健身方案、减脂增肌计划、提高配速、运动目标规划
            四 路由规则：
                - 用户想"制定计划、安排训练、减脂/增肌方案、提高成绩、运动目标"等 → plan
                - 其他（聊天、记录、查询、出图等）→ chat
            五 输出（只输出 JSON，不要其他内容）：
                {"agent": "chat", "reason": "路由原因"}
                或
                {"agent": "plan", "reason": "路由原因"}
            只输出 JSON，不要 Markdown，不要 ```json，不要解释说明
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

    # 同步路由判断
    def chat_invoke(self, question):
        try:
            msg = {"messages": [{"role": "user", "content": question}]}
            rs = self.agent.invoke(msg)
            data = self.parse_json(rs["messages"][-1].content)
            return json.loads(data)
        except Exception as e:
            print(f"路由智能体异常:{e}")
            return {"agent": "chat", "reason": "路由异常，默认聊天"}

    # 解析带 ```json 的字符串，兜底处理
    def parse_json(self, text):
        if text.startswith("```json"):
            return text.replace("```json", "").replace("```", "")
        return text


if __name__ == "__main__":
    agent = RouterAgent()
    print(agent.chat_invoke("帮我制定一个减脂计划"))
    print(agent.chat_invoke("我今天跑了5公里"))
