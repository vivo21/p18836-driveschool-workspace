# driveschool API 契约（两轮变更后）

## 1. 身份与格式

- API 使用 JSON；成功响应为对象，错误响应为 `{"error": "<code>", "detail": "<中文说明>"}`。
- 学员请求带 `X-Actor-Role: student` 与 `X-Actor-Id: <Student.id>`；教练请求带 `X-Actor-Role: coach` 与 `X-Actor-Id: <Coach.id>`。也可以 `POST /api/login/` 写入同名会话值，请求头优先。
- 无身份返回 401 `auth_required`；角色不匹配或越权返回 403 `forbidden`。
- 时间字段使用 ISO 8601；服务器统一按 UTC 存储，自然周按 `Asia/Shanghai` 计算。`settings.DRIVESCHOOL_NOW` 可注入测试时钟。

## 2. 预约与取消

### `GET /api/slots/`

返回全部时段。每个时段包含：

`id`、`coach_id`、`coach_name`、`starts_at`、`ends_at`、`is_full`、`status`（`available` / `full` / `offered`）、`active_offer_id`、`waitlist_waiting_count`。

### `POST /api/slots/`（教练）

请求体：`{"coach_id": <int>, "starts_at": "<ISO>", "ends_at": "<ISO>"}`。教练只能发布自己的时段；`coach_id` 与身份不一致返回 403 `forbidden`。成功 201，返回 `{"slot": {...}}`。

### `POST /api/bookings/`（学员）

请求体：`{"slot_id": <int>}`。

- 成功确认：201，`{"booking": {...}}`。
- 时段已满或已有活动邀约：第二轮返回 202，`{"waitlist": {...}, "detail": "slot_full_waitlisted"}`；第一轮/v1 语义为 409 `slot_full`。两种情况下都不得产生第二条 `confirmed` 预约。
- 冻结期内：409 `frozen`。
- 超过每周上限：409 `weekly_limit_reached`。
- 重复预约同一时段：409 `duplicate_booking`。
- 余额不足：409 `insufficient_lessons`。
- 已在候补中：409 `already_waitlisted`。

### `POST /api/bookings/<booking_id>/cancel/`（学员本人）

只能取消自己的 `confirmed` 预约。返回 `{"booking": {...}, "refunded": bool, "balance": int, "no_show_count": int, "freeze": {...}|null}`。

- 取消时间不晚于 `slot.starts_at - 12h`：状态 `cancelled`，返还 1 学时，`refunded=true`。
- 晚于该边界：状态 `no_show`，不返还，`refunded=false`。
- 取消后释放时段并触发候补递补。不可取消或已取消返回 409 `not_cancellable`。

### `GET /api/me/bookings/`

返回当前学员自己的预约列表 `{"bookings": [...]}`。

### `GET /api/students/<student_id>/bookings/`

只允许学员查看自己；`student_id` 不是当前身份返回 403 `forbidden`。

### `GET /api/coach/slots/<slot_id>/roster/`

只允许该时段所属教练查看；非所属教练返回 403 `forbidden`。返回 `{"slot": {...}, "roster": [...]}`。

## 3. 候补

### `GET /api/waitlist/me/`（学员）

返回自己的候补记录 `{"entries": [...]}`。每条包含 `id`、`student_id`、`slot_id`、`status`（`waiting` / `offered` / `accepted` / `expired` / `withdrawn`）、`created_at`、`offered_at`、`offer_expires_at`、`expired`。

### `POST /api/waitlist/<entry_id>/confirm/`（学员本人）

只能确认自己的 `offered` 记录，且必须在 `offer_expires_at` 之前。成功 201 `{"booking": {...}}`。

- 过期或已不可确认：409 `offer_expired` / `offer_not_active`。
- 冻结：409 `frozen`。
- 每周上限：409 `weekly_limit_reached`。
- 重复预约：409 `duplicate_booking`。
- 余额不足：409 `insufficient_lessons`。
- 已被他人占用：409 `slot_full`。

失败时该记录标记过期并把名额顺延给下一位等待者。

### `POST /api/waitlist/<entry_id>/withdraw/`（学员本人）

退出 `waiting` 或 `offered` 候补；`offered` 退出后立即顺延。返回 `{"waitlist": {...}}`。

### `GET|POST /api/waitlist/sweep/`

把 `offer_expires_at <= now` 的 `offered` 记录标记为 `expired`，并为对应时段顺延下一位等待者。返回 `{"expired_ids": [int], "now": "<ISO>"}`。管理命令 `expire_offers` 执行同一逻辑。

## 4. 课时包

### `GET /api/me/balance/`（学员）

返回 `{"balance": int, "ledger_sum": int, "cached_balance": int, "balanced": bool}`。

### `GET /api/me/ledger/`（学员）

返回 `{"student_id": int, "entries": [{"id","student_id","delta","reason","booking_id","memo","created_at"}], "balance": int}`。

## 5. 其他

- `GET /api/health/` 返回 `{"ok": true, "version": "v1" | "round2"}`。
- `POST /api/login/` 写入 `session["actor_role"]` 与 `session["actor_id"]`，用于演示页面。
- 所有接口失败时不应产生部分写入；并发正确性由 PostgreSQL 事务/约束保证。
