# #09823 B5 需求变更 · Django + Postgres · 中等

## driveschool 驾校约车系统：两轮需求变更

driveschool（虚构驾校）用一套 Django + PostgreSQL 小系统管理学员约车、教练时段和课时包。你拿到的初始 workspace 是已经上线的 v1：学员可以浏览时段、选择教练和时段、查看自己的预约；教练可以发布时段并查看学员名单；v1 的取消随时可做且不扣回已消耗课时，没有每周频次限制、没有爽约冻结、没有候补，课时余额由教练手工维护。

v1 上线后，运营提出了两轮连续变更。你的任务是在保留现有模块关系、已有业务数据和旧流程的前提下完成两轮变更，并保证数据库迁移可以原地升级已有数据。

## 本轮变更

| 变更单 | 主题 | 关键能力 |
|---|---|---|
| [CR-01](changes/CR-01-weekly-no-show.md) | 每周上限、爽约冻结与并发 | 同一学员每周最多 3 个时段；提前 12 小时取消免费，12 小时内取消计爽约且不返还课时；累计 2 次爽约冻结 7 天；同一时段并发或重复预约只能成功一个；数据库内原子判断 |
| [CR-02](changes/CR-02-waitlist-lessons.md) | 候补递补与课时包 | 满员按先后进入候补；取消后最早候补者获得 15 分钟确认窗；确认得名额、超时自动顺延下一位；候补可退出；预约扣 1 学时、免费取消返还、爽约不返还、余额不足拒绝；余额与流水对平 |

完整接口字段、错误码和边界规则见 [API 契约](docs/API.md)，页面入口见 [页面说明](docs/UI.md)。

## 工作区说明

- Django 5.1.15、Python 3.10+、PostgreSQL 17.6（端口 5433）、psycopg 3.3.11。
- `driveschool/` 是唯一的 Django 工程目录，`driveschool/school/` 是业务应用，`driveschool/common/` 放时钟与身份上下文辅助。
- `driveschool/school/models.py` 的 v1 模型为 `Student`、`Coach`、`Slot`、`Booking`；`Student.lesson_balance` 是 v1 手工维护的课时余额。
- `driveschool/school/management/commands/seed_school.py` 生成全部虚构演示数据；`--anchor` 固定时间基点，`--reset` 清空演示数据并重置序列。
- `driveschool/school/tests.py` 是 v1 自带冒烟测试，验证旧流程保持可用；它们不是最终验收测试。
- 验收由独立的 24 例测试套件与工程师复核完成；请在公开接口与页面契约内完成实现，不要依赖特定内部实现细节。

## 环境与运行

数据库名、用户、密码分别由 `DRIVESCHOOL_DB_NAME`、`DRIVESCHOOL_DB_USER`、`DRIVESCHOOL_DB_PASSWORD` 传入；`.env.example` 列出全部变量名，工作区不包含任何真实凭证。时间规则统一通过 `common.clock.now()` 读取，`DRIVESCHOOL_NOW` 可在测试或本地演示中固定时间基点。

```powershell
$env:DRIVESCHOOL_DB_PASSWORD = "<本机数据库密码>"
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --no-index --find-links wheelhouse -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_school --reset --anchor 2026-12-28T09:00:00+08:00
.\.venv\Scripts\python.exe manage.py runserver 0.0.0.0:8212
```

`seed_school --reset --anchor 2026-12-28T09:00:00+08:00` 在 PostgreSQL 上可重复得到相同的 ID、创建时间、预约与课时余额；重复执行不会因为序列或实际时钟而漂移。初始 v1 种子为 300 名学员、40 名教练、800 个时段、600 条预约；参考解在引入课时流水后另有 400 条合成课时流水。

`wheelhouse/` 提供 Python 3.10 与 3.13（Windows x64）的离线轮子；运行依赖可用 `pip install --no-index --find-links wheelhouse -r requirements.txt` 安装。

## 必须保持的约束

1. 所有新增规则都要在 PostgreSQL 事务与约束下成立，不能只靠页面判断或单进程内存计数。
2. 迁移只做增量变化；对已经在 v1 数据库里存在的学员、教练、时段、预约和手工课时余额，升级后数量和金额必须保持不变。
3. 页面继续使用中文可见文案；状态、错误提示不得直接显示接口枚举值。
4. 旧流程继续可用：能浏览时段、选学员预约、查看自己的预约、教练查看名单和发布时段。
5. 不引入外部支付、消息队列或定时任务服务；候补过期由接口惰性检查或管理命令 `expire_offers` 触发，便于离线复现。
6. 所有演示姓名、车牌、时段、预约和课时流水均为虚构。

## 范围说明

本任务聚焦约车频次、爽约冻结、候补递补和课时包扣减。真实登录鉴权、支付网关、短信或邮件通知、后台管理界面、教练排班优化、支付渠道对账、批量导入导出不在本次范围。API 用 `X-Actor-Role` 与 `X-Actor-Id` 请求头（或 `/api/login/` 写入的会话值）模拟学员/教练身份，权限边界仍按接口契约校验。
