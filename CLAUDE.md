# zhubian-skills - 星期一研究室主编工作流 Skill 集合

Markdown + Python + Codex Skills

<directory>
skills/ - 可独立安装的主编工作流 Skill；当前包含 ai-product-deep-research。
</directory>

<config>
README.md - 面向使用者说明仓库定位、现有 Skill 与安装方法。
</config>

## 目录地图

```text
zhubian-skills/
├── CLAUDE.md
├── README.md
└── skills/
    └── ai-product-deep-research/
        ├── SKILL.md
        ├── agents/openai.yaml
        ├── assets/research-report-template.md
        ├── references/
        │   ├── handoff-schema.md
        │   ├── research-dimensions.md
        │   └── source-routing.md
        └── scripts/validate_research_bundle.py
```

## 架构决策

- 每个 Skill 保持独立目录，可单独复制到 `~/.codex/skills`。
- `SKILL.md` 是执行合同；`references/` 与 `assets/` 保存按需加载的规则和模板。
- `scripts/` 只放确定性校验工具，不保存调研结果或运行缓存。
- 根地图直接描述当前唯一 Skill；新增第二个真实模块时再为各 Skill 补 L2 地图，避免文档先于复杂度膨胀。

## 开发规范

- 修改 Skill 后运行 `quick_validate.py`。
- 修改扩展报告结构后同步更新模板、handoff schema 与校验器。
- 不提交密钥、Cookie、个人会话、调研输出或 `__pycache__`。

## 变更日志

- 2026-07-12：初始化仓库，加入产品调研 Skill。
- 2026-07-18：将 Skill 标识符与公开路径统一为 ai-product-deep-research。

[PROTOCOL]: 变更时更新此头部，然后检查 CLAUDE.md
