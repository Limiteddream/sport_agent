from dotenv import load_dotenv
import os
import time
from typing import Optional
from pydantic import BaseModel, Field
from langchain.tools import tool
import pymysql
from pyecharts.charts import Bar
from pyecharts import options as opts
from app.ai.tool.query_workout_tool import get_date_range

load_dotenv()


# 用 Pydantic 封装图表工具需要的参数
class WorkoutChartParams(BaseModel):
    user_id: str = Field(..., description="用户ID，从用户消息里「当前用户ID」后面取")
    period: Optional[str] = Field("本月", description="统计时间范围：今天/昨天/本周/上周/本月/上月/全部，用户没明确说就填本月")


# 当前文件目录 app/ai/tool/
CUR_DIR = os.path.dirname(os.path.abspath(__file__))
# app 目录
APP_DIR = os.path.dirname(os.path.dirname(CUR_DIR))
# 图表保存目录 app/html/chart/
CHART_DIR = os.path.join(APP_DIR, "html", "chart")


@tool(args_schema=WorkoutChartParams)
def workout_chart_tool(user_id: str, period: Optional[str] = "本月") -> str:
    """
    生成用户运动数据的统计图表（柱状图）。
    当用户说"看看我的运动情况"、"出个运动打卡图"、"生成统计图表"等想要图表时调用此工具。
    注意：如果用户只是问数据（如"我跑了几天"），用 query_workout_tool 而不是这个工具。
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

        # 计算日期范围
        start_date, end_date = get_date_range(period or "本月")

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

        # 按运动类型统计时长
        if start_date and end_date:
            sql = """
                SELECT sport_type, SUM(duration) as total_duration
                FROM workouts
                WHERE user_id = %s AND workout_date BETWEEN %s AND %s
                GROUP BY sport_type
            """
            cursor.execute(sql, (user_id, start_date, end_date))
        else:
            sql = """
                SELECT sport_type, SUM(duration) as total_duration
                FROM workouts
                WHERE user_id = %s
                GROUP BY sport_type
            """
            cursor.execute(sql, (user_id,))

        rows = cursor.fetchall()
        if not rows:
            return "没有运动数据，无法生成图表"

        # 提取数据
        x_data = [r[0] for r in rows]
        y_data = [int(r[1]) for r in rows]

        # 用 pyecharts 生成柱状图（链式调用：每个方法都返回图表对象本身，所以能一行接一行）
        # Bar()                      → 创建柱状图对象
        # add_xaxis(x_data)          → 设置横轴数据（运动类型）
        # add_yaxis(名称, y_data)    → 添加一组纵轴数据（时长），color 指定柱子颜色
        # set_global_opts(...)       → 设置全局配置（标题、纵轴名称）
        bar = (
            Bar()
            .add_xaxis(x_data)
            .add_yaxis("运动时长(分钟)", y_data, color="#07c160")
            .set_global_opts(
                title_opts=opts.TitleOpts(title=f"运动时长统计（{period or '全部'}）"),
                yaxis_opts=opts.AxisOpts(name="分钟"),
            )
        )

        # 确保保存目录存在
        os.makedirs(CHART_DIR, exist_ok=True)

        # 生成文件名（用时间戳，避免中文文件名问题）
        file_name = f"chart_{user_id}_{int(time.time())}.html"
        file_path = os.path.join(CHART_DIR, file_name)
        bar.render(file_path)

        # 返回访问链接
        url = f"http://localhost:8010/static/chart/{file_name}"
        return f"图表生成成功，访问链接：{url}"

    except Exception as e:
        print(f"生成图表出现异常:{e}")
        return "生成图表出现异常了"
    finally:
        # 资源释放
        if cursor:
            cursor.close()
        if con:
            con.close()


if __name__ == "__main__":
    rs = workout_chart_tool.invoke({
        "user_id": "sport_001",
        "period": "本月"
    })
    print(rs)
