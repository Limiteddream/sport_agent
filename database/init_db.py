"""
初始化数据库：创建 sport_agent 库和 workouts 表
运行方式（在项目根目录下）：python database/init_db.py
"""
import pymysql
import os
from dotenv import load_dotenv

load_dotenv()


def init_db():
    con = None
    cur = None
    try:
        # 先不指定库，连接后建库
        con = pymysql.connect(
            host=os.getenv("DB_HOST"),
            port=int(os.getenv("DB_PORT")),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD"),
            charset="utf8mb4"
        )
        cur = con.cursor()

        # 建库
        db_name = os.getenv("DB_NAME")
        cur.execute(f"CREATE DATABASE IF NOT EXISTS {db_name} DEFAULT CHARACTER SET utf8mb4")
        cur.execute(f"USE {db_name}")

        # 建表
        cur.execute("""
            CREATE TABLE IF NOT EXISTS workouts (
                id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '主键',
                user_id VARCHAR(64) NOT NULL COMMENT '用户ID',
                sport_type VARCHAR(32) NOT NULL COMMENT '运动类型',
                duration INT NOT NULL COMMENT '运动时长（分钟）',
                distance DOUBLE DEFAULT NULL COMMENT '运动距离（公里）',
                workout_date DATE NOT NULL COMMENT '运动日期',
                note TEXT DEFAULT NULL COMMENT '备注',
                create_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '记录创建时间'
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='运动记录表'
        """)
        con.commit()
        print("数据库初始化成功：库 sport_agent + 表 workouts 已就绪")
    except Exception as e:
        print(f"初始化失败：{e}")
    finally:
        if cur:
            cur.close()
        if con:
            con.close()


if __name__ == "__main__":
    init_db()
