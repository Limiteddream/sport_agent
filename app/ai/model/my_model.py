from langchain_openai import ChatOpenAI
from dotenv import load_dotenv
import os

# 读取配置文件
load_dotenv()

"""
模型封装：
目的：方便后期代码维护和更改，以及实例对象的资源复用
"""
class MyModel:
    # 在线大模型的私有属性
    _line_model = None
    # 本地大模型的私有属性
    _local_model = None

    # 单例模型或者懒加载：@staticmethod 表示不用创建对象，直接 MyModel.get_line_model() 就能调用
    # 核心逻辑：类变量 _line_model 初始为 None，第一次调用才创建，之后直接返回同一个实例（避免重复创建浪费资源）
    # 在线大模型封装
    @staticmethod
    def get_line_model():
        # 第一次创建
        if MyModel._line_model is None:
            MyModel._line_model = ChatOpenAI(
                model=os.getenv("MODEL_LINE_NAME"),
                # 地址会自动读（OPENAI_API_BASE）
                api_key=os.getenv("DASHSCOPE_API_KEY"),
                streaming=True,  # 是否流式返回
            )
        # 返回模型对象
        return MyModel._line_model

    # 本地大模型封装
    @staticmethod
    def get_local_model():
        # 第一次创建
        if MyModel._local_model is None:
            MyModel._local_model = ChatOpenAI(
                model=os.getenv("MODEL_LOCAL_NAME"),
                api_key=os.getenv("DASHSCOPE_API_KEY"),
                base_url=os.getenv("LOCAL_URL"),
                streaming=True,  # 是否流式返回
            )
        # 返回模型对象
        return MyModel._local_model


if __name__ == "__main__":
    model = MyModel.get_local_model()
    rs = model.invoke(input="你好")
    print(rs)
