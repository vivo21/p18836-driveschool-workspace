# driveschool 驾校约车台

这是 driveschool（虚构驾校）已经上线的 v1 约车系统：Django 5.1 + PostgreSQL，包含时段总览、学员约车、我的预约、教练发布时段与学员名单，以及一个确定性合成演示数据命令。

## 目录

```text
driveschool/          Django 工程（manage.py、driveschool/、common/、school/、templates/）
changes/              两份需求变更单（CR-01、CR-02）
docs/                 API 契约与页面说明
TASK.md               任务说明与验收边界
requirements.txt      运行依赖
wheelhouse/           Python 3.10/3.13 Windows 离线轮子
.env.example          环境变量名（不含真实凭证）
```

## 本地启动

先准备一个空的 PostgreSQL 数据库（例如 `driveschool`），再执行：

```powershell
$env:DRIVESCHOOL_DB_NAME = "driveschool"
$env:DRIVESCHOOL_DB_USER = "postgres"
$env:DRIVESCHOOL_DB_PASSWORD = "<本机 PostgreSQL 密码>"
$env:DRIVESCHOOL_DB_HOST = "127.0.0.1"
$env:DRIVESCHOOL_DB_PORT = "5433"
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --no-index --find-links wheelhouse -r requirements.txt
.\.venv\Scripts\python.exe driveschool\manage.py migrate
.\.venv\Scripts\python.exe driveschool\manage.py seed_school --reset --anchor 2026-12-28T09:00:00+08:00
.\.venv\Scripts\python.exe driveschool\manage.py runserver 127.0.0.1:8212
```

也可以进入 `driveschool/` 目录后以 `manage.py` 运行同样命令。时间规则通过 `common.clock.now()` 读取，设置 `DRIVESCHOOL_NOW` 可以固定测试时钟。

仓库自带 `wheelhouse/`，包含 Python 3.10 与 3.13（Windows x64）的 Django/psycopg 等轮子，可在无网络环境安装运行依赖。

## v1 冒烟测试

```powershell
.\.venv\Scripts\python.exe driveschool\manage.py test school
```

这 4 个测试只验证 v1 旧流程；最终验收由独立 verifier 覆盖 CR-01 与 CR-02。

## 合成数据

`seed_school --reset --anchor 2026-12-28T09:00:00+08:00` 使用固定种子 `20261227` 生成 300 名学员、40 名教练、800 个时段和 600 条预约；姓名、邮箱域 `example.test`、车牌、时段与金额全部为虚构。
