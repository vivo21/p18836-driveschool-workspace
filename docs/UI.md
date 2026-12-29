# driveschool 页面说明

本包以 API 行为和数据库正确性为主要验收面，页面保持轻量、中文可见文案，不引入前端构建链。

## 页面

| 路径 | 内容 |
|---|---|
| `/` | 时段总览：时段、教练、已满/可约状态 |
| `/me/` | 我的预约入口，调用 `/api/me/bookings/` |
| `/waitlist/` | 候补与 15 分钟确认窗入口，调用 `/api/waitlist/me/` |
| `/ledger/` | 课时流水入口，调用 `/api/me/ledger/` 与 `/api/me/balance/` |
| `/coach/slots/` | 教练时段管理入口，调用 `/api/slots/` |
| `/coach/slots/<slot_id>/` | 时段学员名单，调用 `/api/coach/slots/<slot_id>/roster/` |

页面只展示中文标签；`waiting`、`offered`、`confirmed`、`cancelled`、`no_show` 等接口枚举不得直接作为可见文案输出。页面的身份与接口身份一致，使用会话或 `X-Actor-*` 请求头。
