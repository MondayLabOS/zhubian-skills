# Research Handoff Schema

`research-handoff.json` 是调研 Skill 与主编、实测、选题和写稿 Skill 之间的机器可读合同。

## 顶层字段

```json
{
  "meta": {
    "researched_at": "2026-07-11",
    "content_ecosystem": "overseas-led",
    "ecosystem_rationale": "英文官方资料、YouTube 教程和 Reddit 讨论更丰富",
    "source_count": 10
  },
  "product": {
    "name": "Example Product",
    "official_url": "https://example.com",
    "company": "Example Inc.",
    "category": "AI workflow tool",
    "one_line_positioning": "将多步骤资料处理变成可复用工作流"
  },
  "market_context": [
    {
      "text": "市场正在从单点生成转向连续工作流",
      "source_ids": ["s3", "s4"]
    }
  ],
  "key_findings": [
    {
      "id": "f1",
      "dimension": "positioning",
      "text": "产品定位为面向内容团队的工作流工具",
      "status": "verified",
      "source_ids": ["s1"]
    }
  ],
  "sources": [
    {
      "id": "s1",
      "title": "Example Product Overview",
      "url": "https://example.com/product",
      "source_type": "official",
      "platform": "official-site",
      "author": "Example Inc.",
      "published_at": "2026-06-10",
      "accessed_at": "2026-07-11",
      "content_access": "full",
      "engagement": {
        "views": null,
        "likes": null,
        "favorites": null,
        "comments": null,
        "shares": null
      },
      "summary": "介绍产品定位、主要功能和目标用户。",
      "core_functions": ["资料导入", "工作流执行"],
      "use_cases": ["内容研究", "团队协作"],
      "editorial_value": "适合确认官方定位和当前功能边界。",
      "timestamps": []
    }
  ],
  "recommended_tests": [
    {
      "id": "t1",
      "title": "从资料导入到报告输出",
      "rationale": "验证产品是否真正形成连续工作流",
      "suggested_input": "一组产品资料链接和 PDF",
      "observe": ["导入成功率", "结构化质量", "人工确认点"],
      "source_ids": ["s1", "s5"]
    }
  ],
  "unverified_claims": [
    {
      "text": "官方称可减少 80% 研究时间",
      "reason": "未找到独立测试",
      "source_ids": ["s1"]
    }
  ],
  "coverage_gaps": [
    {
      "area": "long_term_use",
      "detail": "产品发布不足一个月，缺少长期用户反馈。"
    }
  ]
}
```

## 约束

### meta

- `researched_at`：`YYYY-MM-DD`；
- `content_ecosystem`：`domestic-led`、`overseas-led`、`global-mixed`；
- `source_count`：必须等于 `sources` 实际数量；
- `ecosystem_rationale`：简要说明路由依据。

### product

必需字段：`name`、`official_url`、`company`、`category`、`one_line_positioning`。

无法确认公司或类别时使用 `null`，不要猜测。`official_url` 必须是 HTTP(S) URL。

### source

必需字段：

- `id`：唯一，建议 `s1`、`s2`；
- `title`；
- `url`：唯一 HTTP(S) URL；
- `source_type`：`official`、`video`、`article`、`community`；
- `platform`；
- `published_at`：已知时用 `YYYY`、`YYYY-MM` 或 `YYYY-MM-DD`，未知用 `null`；
- `accessed_at`：`YYYY-MM-DD`；
- `content_access`：`full`、`partial`、`transcript`、`metadata_only`；
- `engagement`：记录原始数据或 `null`；
- `summary`；
- `core_functions`；
- `use_cases`；
- `editorial_value`；
- `timestamps`：视频可写 `[{"at":"03:12","note":"演示批量导入"}]`，其他来源用空数组。

`metadata_only` 来源可以进入资料表，但不能单独支撑 `verified`、`official_claim` 或 `user_signal` 发现。

`official` 表示官网、官方博客、官方账号或创始团队发布，不计入外部来源配额。`article`、`video` 和 `community` 只用于非官方来源；官方文章或官方视频仍标为 `official`。默认至少包含 5 个 `article` 与 5 个 `video`。同一内容的转载、翻译、镜像或跨平台重复发布只保留一个 source。

### key_findings

- `dimension` 建议使用：`positioning`、`trend`、`market_position`、`first_use`、`pain_point`、`use_case`、`competitor`、`limitation`；
- `status`：`verified`、`official_claim`、`user_signal`、`hypothesis`；
- 除 `hypothesis` 外，`source_ids` 不得为空；
- 所有 `source_ids` 必须存在于 `sources`。

### recommended_tests

必需字段：`id`、`title`、`rationale`、`suggested_input`、`observe`、`source_ids`。

推荐测试只描述尚未执行的任务，不包含虚构结果。

### coverage_gaps

每项包含 `area` 和 `detail`。记录资料不可访问、资料过时、视频无字幕、样本不足或必须真实使用才能确认的部分。

若外部文章或外部视频未达到最低覆盖，分别使用 `area: "external_article"` 或 `area: "external_video"`，并在 `detail` 中写明已检索平台、查询词、检索日期和不足原因。校验器只在存在对应缺口记录时允许低于 5 个，并给出警告。
