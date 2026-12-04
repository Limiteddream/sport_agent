from dotenv import load_dotenv
import os
from typing import Optional
from pydantic import BaseModel, Field
from langchain.tools import tool
import pymysql
from datetime import datetime, timedelta, date

load_dotenv()


# 用 Pydantic 封装查询统计工具需要的参数
class QueryWorkoutParams(BaseModel):
    user_id: str = Field(..., description="用户ID，从用户消息里「当前用户ID」后面取")
    period: Optional[str] = Field("全部", description="查询时间范围：今天/昨天/本周/上周/本月/上月/全部，用户没明确说就填全部")


def get_date_range(period: str):
    """根据时间范围关键词，算出开始日期和结束日期，返回 (start_date, end_date)

    为什么不让 LLM 直接算日期？因为 LLM 不知道"今天几号"，容易算错。
    所以让 LLM 只填"本周/上月"这种词，真正的日期计算交给 Python 的 datetime。
    """
    today = date.today()  # 今天的日期（date 对象）
    if period == "今天":
        return today, today
    elif period == "昨天":
        d = today - timedelta(days=1)   #`datetime`模块里的类，用来表示一段时间间隔，可以和date，datetime`对象做加减
        return d, d
    elif period == "本周":
        # weekday() 返回 0~6（周一=0，周日=6），今天减去它 = 本周一
        monday = today - timedelta(days=today.weekday())
        return monday, today
    elif period == "上周":
        # 上周 = 本周一往前推 7 天 到 本周一前一天
        monday = today - timedelta(days=today.weekday())
        return monday - timedelta(days=7), monday - timedelta(days=1)
    elif period == "本月":
        # date(年, 月, 1) 构造"本月 1 号"
        return date(today.year, today.month, 1), today
    elif period == "上月":
        # 本月 1 号往前 1 天 = 上个月最后一天，再取其年、月构造"上月 1 号"
        first_this = date(today.year, today.month, 1)
        last_month = first_this - timedelta(days=1)
        return date(last_month.year, last_month.month, 1), last_month
    else:
        # 全部（返回 None 表示不限定日期范围）
        return None, None


@tool(args_schema=QueryWorkoutParams)   #LangChain 读取这个 model 所有字段、类型、description → 生成工具描述 JSON，给到 LLM 大模型 → 大模型输出工具调用参数。
def query_workout_tool(user_id: str, period: Optional[str] = "全部") -> str:
    """
    查询用户的运动记录并做统计。
    当用户问"我上周跑了几天"、"本月运动了多少"、"总共跑了多少公里"等查询统计类问题时调用此工具。
    """
    con = None  #连接对象
    cursor = None   #游标对象，初始赋值None用于finally安全关闭资源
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
        start_date, end_date = get_date_range(period or "全部")

        # 连接数据库，创建数据库连接实例 con
        con = pymysql.connect(
            host=db_host,
            port=int(db_port),
            user=db_user,
            password=db_password,
            db=db_name,
            charset="utf8mb4"
        )
        #创建游标 cursor，数据库会话里的执行载体,所有 SQL 执行都靠游标对象。
        cursor = con.cursor()

        # 按运动类型分组统计
        if start_date and end_date:
            sql = """
                SELECT sport_type, COUNT(*) as cnt, SUM(duration) as total_duration, SUM(distance) as total_distance
               /*- `sport_type`：运动类型（跑步、骑行等）
                - `COUNT(*) as cnt`：该运动类型一共多少次记录
                - `SUM(duration)`：运动总时长
                - `SUM(distance)`：运动总公里数
                - `GROUP BY sport_type`：查询结果按照运动类型分组*/
                FROM workouts
                WHERE user_id = %s AND workout_date BETWEEN %s AND %s
                GROUP BY sport_type
            """
            cursor.execute(sql, (user_id, start_date, end_date))
            #只负责发送 SQL 给数据库执行，不会拿到查询结果，用后文的fetchone拿取
            #第二个参数 args存放要填充到sql语句中的参数
            #把参数以元组传入，pymysql 做参数化查询
        else:
            sql = """
                SELECT sport_type, COUNT(*) as cnt, SUM(duration) as total_duration, SUM(distance) as total_distance
                FROM workouts
                WHERE user_id = %s
                GROUP BY sport_type
            """
            cursor.execute(sql, (user_id,))

        rows = cursor.fetchall()#拿到全部查询结果，返回元组列表

        if not rows:
            return f"没有查询到运动记录（时间范围：{period or '全部'}）"

        # 组织统计结果
        total_count = 0
        total_duration = 0
        total_distance = 0.0
        lines = []
        for sport_type, cnt, dur, dist in rows:
            total_count += cnt
            total_duration += (dur or 0)
            total_distance += (float(dist) if dist else 0.0)
            line = f"- {sport_type}：{cnt} 次，共 {dur or 0} 分钟"
            if dist:
                line += f"，共 {dist} 公里"
            lines.append(line)

        result = f"查询到 {total_count} 条运动记录（时间范围：{period or '全部'}）：\n" + "\n".join(lines)
        result += f"\n总计：{total_count} 次，共 {total_duration} 分钟"
        if total_distance:
            result += f"，共 {total_distance} 公里"
        return result

    except Exception as e:
        print(f"查询运动出现异常:{e}")
        return "查询运动出现异常了"
    finally:
        # 资源释放
        if cursor:
            cursor.close()
        if con:
            con.close()


if __name__ == "__main__":
    rs = query_workout_tool.invoke({
        "user_id": "sport_001",
        "period": "全部"
    })
    #：被`@tool`装饰后的对象，**不能直接调用函数名**，要用`.invoke(字典参数)`方式执行，模拟 Agent 调用工具
    print(rs)
