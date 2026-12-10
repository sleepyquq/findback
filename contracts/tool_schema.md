# MCP 工具接口

Team: Liang Shuang, Sheng Jing, Zhou Renhao, An Sichen, Zhou Bofan

负责人：Liang Shuang（包 A）、Zhou Bofan（包 D）。

包 A 的参数和返回字段与初稿一致，检索和规则的行为按下文定稿。
包 D 的字段没有改动，与 `mcp_server/claim_tools.py` 的实现一致。
以后修改任何一个字段，需要两组都同意。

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

行为（包 A 定稿，不改上面的字段）：

- 只在 `status == "unclaimed"` 的记录里检索。已认领的记录不出现。
- `category` 能对应到目录里的类别时是硬过滤。同义词先归一，例如 `earbuds`、`headphones`、`airpods` 都算 `earphones`，`flask` 算 `bottle`。对不上任何已知类别时，这次不按类别过滤，避免一个不存在的类别把结果滤空。
- `color`、`location`、`date_lost` 只改排序，不单独淘汰记录。地点按词包含匹配（`library` 对得上 `Library 2F`）。`date_lost` 必须是 `YYYY-MM-DD` 才参与打分：拾到日当天到之后 14 天内加分，拾到日早于丢失日则减分；写不出来的相对日期（例如 yesterday）忽略。
- 查询里没有类别词时，不能只靠颜色或地点命中。例如 “silver laptop” 不会因为有一条银色耳机就返回它。
- 没有任何记录得分大于 0 时返回 `{"items": []}`。`top_k` 默认 5，只接受 1 到 20；超出范围返回 `{"error": "..."}`，不抛异常。
- 同分按 `item_id` 升序。返回对象里没有 `hidden_details`。

## 2. get_rules（包 A）

| 参数 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `topic` | str | 否 | 例：`claim`、`privacy`、`pickup`；不填返回全部 |

输出：`{"rules": "<data/rules.md 中对应的文字>"}`

行为（包 A 定稿）：

- 章节是 `claim`、`privacy`、`pickup`。不区分大小写。
- 别名：`claims` → claim，`private` → privacy，`pick-up` / `collection` → pickup。
- `topic` 为空或 `all` 时返回全文。
- 没有这一节时返回 `{"error": "no rules for topic '<topic>'. Available topics: claim, privacy, pickup"}`，不抛异常。
- 规则正文和认领工具的默认行为一致：学生确认后提交，工作人员审核；助手不在对话里索要或复述隐藏特征。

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
