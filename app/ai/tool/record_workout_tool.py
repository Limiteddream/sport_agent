from dotenv import load_dotenv
import os
from typing import Optional     #类型注解
from pydantic import BaseModel, Field
from langchain.tools import tool    #装饰器，把普通函数包装成 Agent 可调用工具
import pymysql  #mysql 数据库连接操作
from datetime import datetime

load_dotenv()


# 用 Pydantic 封装运动记录工具需要的参数
class RecordWorkoutParams(BaseModel):
    user_id: str = Field(..., description="用户ID，从用户消息里「当前用户ID」后面取")
    sport_type: str = Field(..., description="运动类型，如：跑步、游泳、骑行、健身、篮球、瑜伽等")
    duration: int = Field(..., description="运动时长，单位：分钟")
    distance: Optional[float] = Field(None, description="运动距离，单位：公里，仅跑步/骑行/游泳等有距离的运动填写")
    workout_date: Optional[str] = Field(None, description="运动日期，格式 YYYY-MM-DD，用户没说就留空，工具默认今天")
    note: Optional[str] = Field(None, description="备注，可选，没有就留空")


@tool(args_schema=RecordWorkoutParams)
def record_workout_tool(user_id: str, sport_type: str, duration: int, distance: Optional[float] = None, workout_date: Optional[str] = None, note: Optional[str] = None) -> str:
    """
    记录用户的运动数据。
    当用户表达"记录了运动"的意思时调用，例如："我今天跑了5公里"、"记录一下我游泳30分钟"、"刚健完身1小时"。
    """
    con = None
    cursor = None
    try:
        # 读取数据库配置
        db_host = os.getenv("DB_HOST")
        db_port = os.getenv("DB_PORT")
        db_user = os.getenv("DB_USER")
        db_password = os.getenv("DB_PASSWORD")
        db_name = os.getenv("DB_NAME")

        if not all([db_host, db_port, db_user, db_password, db_name]):
            return "请检查数据库配置"

        # 用户没填日期，默认今天
        if not workout_date:
            workout_date = datetime.now().strftime("%Y-%m-%d")

        # 连接数据库
        con = pymysql.connect(
            host=db_host,
            port=int(db_port),
            user=db_user,
            password=db_password,
            db=db_name,
            charset="utf8mb4"
        )
        cursor = con.cursor()

        # 确保表存在（首次调用自动建表）
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS workouts (
                id BIGINT AUTO_INCREMENT PRIMARY KEY,
                user_id VARCHAR(64) NOT NULL,
                sport_type VARCHAR(32) NOT NULL,
                duration INT NOT NULL,
                distance DOUBLE DEFAULT NULL,
                workout_date DATE NOT NULL,
                note TEXT DEFAULT NULL,
                create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)

        # 插入运动记录
        sql = """
            INSERT INTO workouts (user_id, sport_type, duration, distance, workout_date, note)
            VALUES (%s, %s, %s, %s, %s, %s)
        """
        cursor.execute(sql, (user_id, sport_type, duration, distance, workout_date, note))
        con.commit()

        # 拼一条结果反馈给模型
        result = f"运动记录成功：{workout_date} {sport_type} {duration}分钟"
        if distance:
            result += f" {distance}公里"
        return result

    except Exception as e:
        print(f"记录运动出现异常:{e}")
        return "记录运动出现异常了"
    finally:
        # 资源释放
        if cursor:
            cursor.close()
        if con:
            con.close()


if __name__ == "__main__":
    rs = record_workout_tool.invoke({
        "user_id": "sport_001",
        "sport_type": "跑步",
        "duration": 30,
        "distance": 5.0
    })
    print(rs)
