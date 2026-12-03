# MCP 工具接口（草稿）

负责人：LS、ZB。两人定稿后在群里通知；定稿后修改要两组都同意。

所有工具都返回 JSON 对象。出错时返回 `{"error": "<原因>"}`，不抛异常。

## 1. search_items（包 A）

按描述在 `data/items.json` 里找候选物品。

输入：

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `query` | str | 是 | 用户对物品的自由描述 |
| `category` | str | 否 | 例：`earphones`、`card`、`bottle` |
| `color` | str | 否 | |
| `location` | str | 否 | 丢失地点 |
| `date_lost` | str | 否 | `YYYY-MM-DD` |
| `top_k` | int | 否 | 默认 5 |

输出：

```json
{"items": [
  {"item_id": "IT001", "category": "earphones", "color": "white",
   "brand": "Apple", "location_found": "Library 2F", "date_found": "2026-11-20",
   "public_description": "White wireless earbuds in a charging case",
   "score": 0.82}
]}
```

隐私：只返回公开字段，**绝不返回 `hidden_details`**（那是认领核验用的）。

## 2. get_rules（包 A）

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `topic` | str | 否 | 例：`claim`、`privacy`、`pickup`；不填返回全部 |

输出：`{"rules": "<data/rules.md 中对应的文字>"}`

## 3. save_case（包 D）

保存一次寻物会话的状态，用于跨会话记忆。

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `user_id` | str | 是 | |
| `case` | object | 是 | 见下方 case 记录 |
| `case_id` | str | 否 | 不填则新建 |

case 记录：

```json
{"description": "white earbuds", "known_attributes": {"color": "white"},
 "candidate_ids": ["IT001", "IT007"], "questions_asked": ["color"],
 "status": "open"}
```

输出：`{"case_id": "C0001"}`

## 4. load_case（包 D）

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `user_id` | str | 是 | |
| `case_id` | str | 否 | 不填则返回该用户最近一个未关闭的 case |

输出：`{"case_id": "C0001", "case": {...}}`；没有则 `{"case_id": null}`

## 5. submit_claim（包 D）

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `request_id` | str | 是 | 幂等键，同一个 request_id 重复提交只算一次 |
| `user_id` | str | 是 | |
| `item_id` | str | 是 | |
| `verification` | object | 是 | 用户对核验问题的回答，例：`{"case_color": "black"}` |
| `confirmed` | bool | 是 | 用户是否已明确确认提交 |

输出：

```json
{"status": "submitted", "claim_id": "CL0001", "reason": null}
```

`status` 取值：

- `submitted`：已提交，等工作人员审核
- `needs_confirmation`：`confirmed` 为 false，不提交
- `duplicate`：同一个 `request_id` 已提交过，返回原来的 `claim_id`
- `rejected`：校验不通过（物品不存在、已被认领、参数缺失），`reason` 写原因

隐私：返回内容里不出现 `hidden_details`，也不告诉用户哪条核验答错了。
