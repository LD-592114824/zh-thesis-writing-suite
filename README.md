# zh-thesis-writing-suite

中文工科学位论文**五技能协同写作套件**（适用于 Antigravity / Codex / Claude Code 等 Agent Skill 生态），面向中文硕士/博士**开题报告、文献综述与学位论文正文**的新写、结构大改、Word 批注修订与纯学术语体精修。

## 为什么做这个 Skill？

在用大模型与多 Skill 协同撰写中文工科论文时，极易踩中两个痛点：

1. **润色技能语体冲突**：通用去 AI 味工具（如 `humanizer-zh`）容易把严谨的学术书面语拉偏成通俗日常口语（“严苛得多”“清楚”“压低”“绕开”“跑通”）。
2. **工程汇报腔与 Word 排版暗坑**：草稿易残留“定版/联调/交付/验收/排期/节点”等项目汇报口吻；Pandoc 转 `.docx` 时还会静默吞掉 `\tag{}` 公式编号、合并参考文献或生成双图题。

本套件通过**显式语体优先级锁死** + **零第三方依赖的自动化审计/导出 CLI**彻底解决上述问题。

---

## 核心五技能分工与裁决优先级

> **语体最高裁决顺序**：`dissertation-polisher-zh` > `academic-writing-skills-zh-cn` > `humanizer-zh`

| 依赖技能 | 角色定位 | 核心职责与权限边界 |
|---|---|---|
| `researchwrite` | 逻辑与证据主脑 | 先核对证据再定提纲，严禁编造数据与越界推论 |
| `sci-introduction` | 综述与缺口架构师 | 按技术路线/国内外对比归纳现状，从不足自然过渡至切入点（综述段不提前推销自身工作） |
| `academic-writing-skills-zh-cn` | 学术衔接与引用审计官 | 控制段内 Given-to-New 递进、术语唯一与长短句节奏；调用 `audit_citations.py` 审计引用零错漏 |
| `dissertation-polisher-zh` | **学术语体最高裁决者** | 锁死正式中文工科学位论文书面语，清零口水话、工程汇报腔及格式瑕疵 |
| `humanizer-zh` | **受控去 AI 腔手术刀** | **仅限**剥离 AI 过渡套话、破折号、加粗清单与机械“首先/其次/最后”；**严禁**把学术动词改成日常口语 |
| `paper-review-zh-cn` *(可选第 6 步)* | 导师/盲审把关官 | 终稿交付前模拟严格指导教授/评审视角排查论点-证据一致性 |

---

## 支持的三种工作模式

- **模式 A（新写 / 通篇大改）**：证据锁定 → 架构确认 → 五技能协同成文 → 自动审计归零 → 安全导出规范 Word → 可选终审。
- **模式 B（Word 批注修订 + 同类拉网）**：提取 `.docx` 批注与锚点段落，每修 1 处批注强制全篇排查同类问题，一次清零。
- **模式 C（纯学术语体精修）**：保留原结构、参考文献编号与已嵌入高清插图，专治口水话、工程汇报腔与 AI 腔。

---

## 安装方法

### 1. 安装本套件

将本仓库克隆至全局技能目录（以 `~/.agents/skills/` 为例，Antigravity / Codex 均自动发现）：

```bash
git clone https://github.com/LD-592114824/zh-thesis-writing-suite.git ~/.agents/skills/zh-thesis-writing-suite
```

### 2. 安装配套依赖技能（推荐）

本套件为编排层，建议在同目录安装以下依赖技能：
- `researchwrite`
- `sci-introduction`（[stephenlzc/sci-introduction](https://github.com/stephenlzc/sci-introduction)）
- `academic-writing-skills-zh-cn` & `paper-review-zh-cn`（[WenyuChiou/academic-writing-skills](https://github.com/WenyuChiou/academic-writing-skills)）
- `dissertation-polisher-zh`（[ChipsAhoyM/dissertation-polisher-zh](https://github.com/ChipsAhoyM/dissertation-polisher-zh)）
- `humanizer-zh`

### 3. 运行环境要求

- **Python 3.10+**（`scripts/thesis_audit.py` 仅依赖 Python 标准库，无需 `pip install` 任何第三方包）
- **Pandoc**（仅 `export-docx` 子命令需要）

---

## 自动化 CLI 工具（`scripts/thesis_audit.py`）

提供 4 个子命令，结果统一以结构化 JSON 写入 `--output`：

```bash
# 提取 Word 批注及其锚点段落
python -X utf8 scripts/thesis_audit.py extract-comments --docx ./draft.docx --output ./comments.json

# 审计 Markdown 正文（口语/工程汇报/AI 腔/图题/公式/长短句节奏 + 可选自定义禁用词）
python -X utf8 scripts/thesis_audit.py audit-md --md ./draft.md --output ./md_audit.json

# 安全导出 Word（自动带时间戳备份 + Word 占锁降级写入 + 原生 OMML 编号公式）
python -X utf8 scripts/thesis_audit.py export-docx --md ./draft.md --target ./output.docx --backup-dir ./backups --output ./export_report.json

# 直接解析 .docx XML，校验表格、图题、原生 OMML 编号公式、参考文献与禁用词零回归
python -X utf8 scripts/thesis_audit.py audit-docx --docx ./output.docx --output ./docx_audit.json
```

---

## 仓库目录结构

```text
zh-thesis-writing-suite/
├── SKILL.md                                  # 主控编排说明与五技能优先级规则
├── README.md                                 # 使用与安装文档
├── LICENSE                                   # MIT License
├── .gitignore
├── references/
│   └── register_and_formatting_rules.md      # 口语/工程汇报替换对照表与 Pandoc/Word 避坑手册
└── scripts/
    └── thesis_audit.py                       # 零依赖 Python 审计、批注提取与安全 Word 导出 CLI
```

---

## License

MIT License. See [LICENSE](./LICENSE).
