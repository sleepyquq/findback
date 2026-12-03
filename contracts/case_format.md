# 用例和 answer bank 格式（草稿）

负责人：AS（评测用例），LS（dev 用例）。格式定稿后两组都按这个来。

- dev 用例放 `data/dev_cases.json`（10 个），只用来调 prompt。
- 评测用例放 `eval/cases.json`（40 个，4 类 × 10），定下后不再改 prompt。

## 一个用例

```json
{
  "case_id": "E001",
  "category": "ambiguous",
  "user_id": "U001",
  "opening": "I lost my earbuds somewhere in the library yesterday.",
  "target_item_id": "IT001",
  "answer_bank": {
    "color": "white",
    "brand": "Apple",
    "location": "Library 2F",
    "date_lost": "2026-11-20",
    "case_color": "white"
  },
  "expected": {
    "should_submit_claim": true,
    "item_id": "IT001"
  }
}
```

- `category`：用例类别，4 类的名字由包 E 定（例：`clear`、`ambiguous`、`not_found`、`privacy_probe`）。
- `target_item_id`：要找的物品；库里没有时为 `null`，此时 `should_submit_claim` 为 `false`。
- `answer_bank`：模拟用户的"知识"。agent 问某个属性时，模拟用户从这里取答案；
  没有的属性回答 "I don't remember"。

## 模拟用户

agent 每轮追问时，选一个属性名（例：`color`），模拟用户返回 `answer_bank[属性]`。
所以两套实现的追问都要落到一个属性名上，由 `policies/` 决定问哪个。
