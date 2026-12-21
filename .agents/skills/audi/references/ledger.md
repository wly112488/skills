# 台账格式与核验

在本轮工作目录保存 `sources.json`、`inventory.json` 和 `ledger.json`。汇总中引用台账编号及落点。原话用路径、行号或截图编号定位，按需要摘取足够说明问题的部分。

## 来源清单

```json
[
  {"id":"chat","kind":"codex","path":"session.jsonl","first_line":12,"last_line":54},
  {"id":"slide","kind":"evidence","path":"slide.png"}
]
```

相对路径以 `sources.json` 所在目录为准。行号为解压后的实际 JSONL 行号，从 1 开始，两端都计入。省略范围时读取该指定日志的完整范围，记录实际读到的末行。`codex` 识别新旧两种用户发言事件，每条发言与每个附件块分别有编号。`evidence` 用于指定的导出、截图或文档，以文件为核对单位。阅读文件时逐段核对相关要求，并在台账的验收文字或落点中补上页码、段落或截图位置。

```sh
python3 <skill-dir>/scripts/feedback_check.py inventory sources.json > inventory.json
```

脚本读取指定文件。使用 Python 3.10 及以上，直接读取 `.jsonl.zst` 需要 Python 3.14 的 `compression.zstd`。原始清单保留路径和可回读的行号或附件块位置。来源打不开、记录无法解析或范围里找不到用户发言时，清单记录错误并返回非零状态。

## 整理后的台账

```json
{
  "dispositions": [
    {"id":"chat:L12","status":"recorded","issues":["R1","R2"]},
    {"id":"slide","status":"recorded","issues":["R1"]},
    {"id":"chat:L25","status":"excluded","reason":"仅授权开始执行"}
  ],
  "issues": [
    {"id":"R1","trigger":"用户给出典型页面截图","scope":"整稿同类页面","requirement":"查找并处理同类问题","acceptance":"按要求逐页核对同类位置","status":"proposed","target":"pptx 制作与验收中的修订规则"},
    {"id":"R2","trigger":"修订并列流程","scope":"并列节点和文字","requirement":"并列内容按首行对齐","acceptance":"同排标题和正文分别对齐","status":"covered","target":"pptx/references/production.md 的字号与版式"}
  ]
}
```

- 原始条目 `recorded` 要指向一个或多个要求。`excluded` 写明为何无独立要求。图片只补充同一条反馈时可指向相同编号。材料无法查看时用 `unreadable` 并说明原因。
- 要求 `covered` 记录已经核对过的具体落点。`proposed` 记录拟补的位置。`deferred` 写明暂缓原因。`superseded` 用 `superseded_by` 指向后续确认的要求。若修正只改变一部分条件，拆开受影响的部分，再建立替代关系。
- 命中同一主题时，分别问条件、范围、通过标准能否独立成立。比如「这一页用粗体」和「整稿同类页用粗体」分别保留各自范围。有后续明确扩大范围时，再标记旧要求被替代。

```sh
python3 <skill-dir>/scripts/feedback_check.py verify inventory.json ledger.json
```

脚本输出 JSON，检查原始清单中的每个编号都有处置、出处与要求双向关联、去向或原因存在、替代关系可追溯。结构错误或材料无法核对时返回非零。通过后逐条核验原话、规则及成品，确认合并没有丢失条件。现有规则已写明而真实结果未验证时，把实际执行状态列为待验证。
