# CR-02 候补递补与课时包

## R2.1 候补队列

- 时段已有 `confirmed` 预约，或该时段正有一个未过期的 `offered` 邀约时，学员调用预约接口不再得到确认名额，而是按调用顺序进入候补队列。
- 候补记录按 `created_at`、`id` 升序先进先出；同一学员在同一时段只能有一条活动候补记录（`waiting` 或 `offered`）。
- 学员可以退出 `waiting` 或 `offered` 状态的候补；退出 `offered` 时，该时段应立即顺延给下一位等待者。

## R2.2 15 分钟确认窗与顺延

- 原确认预约被取消或标记爽约后，若时段没有新的 `confirmed` 预约，最早的活动候补记录变为 `offered`，同时写入 `offered_at = now`、`offer_expires_at = now + 15 分钟`。
- 学员在 `now < offer_expires_at` 时确认成功：候补记录变为 `accepted`，创建 `confirmed` 预约并扣减 1 学时。
- 到 `offer_expires_at` 或之后仍未确认，邀约过期（`expired`），名额自动顺延给下一位 `waiting` 学员；顺延后的确认窗从顺延时刻重新计算 15 分钟。
- 过期由 `/api/waitlist/sweep/`、其他相关接口的惰性检查或管理命令 `expire_offers` 触发；不需要常驻定时任务。
- 确认时还要检查冻结、每周上限、重复预约和课时余额；任一不满足则本次确认失败，并把名额顺延给下一位。

## R2.3 课时包与流水

- 课时余额以只增不改的 `LessonLedger` 流水求和为准：`balance = sum(delta)`；`Student.lesson_balance` 作为兼容缓存必须与流水汇总一致。
- 新学员创建时带正数期初余额，应产生 1 条 `opening` 流水；v1 已有学员在迁移时由数据迁移回填 1 条 `opening` 流水，金额等于原来的手工余额。
- 预约成功（含候补确认）写入 `delta = -1`、`reason = booking` 的流水并同步缓存余额。
- 提前 12 小时以上取消写入 `delta = +1`、`reason = cancel_return` 的流水并同步缓存余额。
- 12 小时内取消（爽约）不返还课时、不写返还流水。
- 余额小于 1 时不能预约或确认候补，返回 409 `insufficient_lessons`。

## R2.4 校验接口

- `GET /api/me/balance/` 返回 `balance`（流水汇总）、`ledger_sum`、`cached_balance` 与 `balanced` 布尔值。
- `GET /api/me/ledger/` 返回该学员的全部流水（`delta`、`reason`、`booking_id`、`memo`、`created_at`）与当前余额。

## R2.5 错误码

| 场景 | HTTP | `error` |
|---|---|---|
| 课时余额不足 | 409 | `insufficient_lessons` |
| 已在候补中 | 409 | `already_waitlisted` |
| 候补邀约不可确认 | 409 | `offer_not_active` |
| 候补确认窗已过期 | 409 | `offer_expired` |
| 候补不可退出 | 409 | `not_withdrawable` |
