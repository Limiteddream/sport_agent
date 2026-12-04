import os
# 当前文件所在目录（app/）
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
#__file__ 是 Python 内置特殊变量，代表当前这个.py 脚本文件的路径
#os.path.abspath(路径)：把路径转为绝对完整路径
#dirname()：传入文件完整路径，返回这个文件所在的文件夹目录
# 静态资源目录（app/html/）
HTML_DIR = os.path.join(BASE_DIR, "html")
#路径拼接函数，自动处理斜杠 `/` 和反斜杠 `\` 的系统差异
#Windows：`D:/project/app` + `html` → `D:/project/app/html`



