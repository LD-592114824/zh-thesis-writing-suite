---
name: zh-thesis-writing-suite
description: >-
  Orchestrates a five-skill plus optional peer-review workflow for writing,
  restructuring, comment-revising, and auditing Chinese engineering graduate
  theses, thesis proposals (开题报告), and literature reviews (文献综述).
  Locks strict formal academic register by prioritizing dissertation-polisher-zh
  and academic-writing-skills-zh-cn over humanizer-zh (restricting humanizer-zh
  strictly to stripping AI boilerplate without introducing colloquialisms or
  engineering-report tone). Use whenever the user asks to write or overhaul an
  academic thesis/proposal/review with the five-skill workflow, eliminate
  colloquialisms (口水话) and engineering-report tone (工程汇报腔), revise Word
  commented drafts with same-class sweeps, or invoke "五技能组合", "五技能写作",
  "五技能分工", or "中文学位论文写作套件". Use for 中文工科表达精修、模仿优质期刊行文、语料辅助写作、去 AI 味。
---

# 中文工科学位论文五技能写作套件（zh-thesis-writing-suite）

## Overview

本技能将经过实战验证的**五技能协同分工 + 语体优先级锁死 + 自动化脚本核验 + 可选导师/审稿人终审**封装为标准流水线，适用于中文工科硕士/博士**文献综述、开题报告与学位论文正文**的新写、大改、Word 批注修订及纯语体精修。

本技能专门解决两类常见失效：
1. **润色技能语体冲突**：通用去 AI 味技能容易把正式学术书面语拉偏为日常口语（“口水话”）；本技能强制锁定正式学位论文语体为最高优先级。
2. **工程汇报化与格式暗坑**：清除项目汇报式表达与内部实验代号，并通过脚本自动验证引用编号、禁用词、原生 Word OMML 编号公式与文件安全写回。

## Dependencies

本技能负责统筹调度，不重复实现底层技能，执行前按需读取并遵循以下已安装技能：

| 依赖技能 | 角色定位 | 核心职责与边界 |
|---|---|---|
| `researchwrite` | 逻辑与证据主脑 | 先盘点事实与证据，再确立论点与章节合同；严禁编造数据、虚构实验或越界推论 |
| `sci-introduction` | 综述与缺口架构师 | 按技术流派与国内外研究对比组织文献综述；由现有不足自然推导研究切入点，**禁止在综述段提前推销自身工作** |
| `academic-writing-skills-zh-cn` | 学术衔接与引用审计官 | 控制段内 Given-to-New 推进、术语唯一性与句长节奏；调用其 `scripts/audit_citations.py` 执行引用一致性与顺序编号核验 |
| `dissertation-polisher-zh` | **中文学术语体最高裁决者** | **拥有最高语体优先级**；强制正式中文工科学位论文书面语，清零日常口语与工程汇报口吻，执行“本X”一致性、图题无标点、缩略语首现定义与公式规范 |
| `humanizer-zh` | **受控去 AI 腔手术刀** | **权限严格受限**：仅用于清除 AI 腔与机械套话（空泛过渡词、虚假对比、破折号、加粗项目清单、“首先/其次/最后”堆砌），**严禁将正式学术动词或形容词改写为日常口语** |
| `paper-review-zh-cn` *(可选第 6 步)* | 导师/盲审模拟把关官 | 成稿导出前或用户明确要求时，以严格指导教授/审稿人视角复核论证严密性、主张与证据边界以及跨章节一致性 |

### 冲突裁决总则（不可违反）

> **语体裁决顺序**：`dissertation-polisher-zh` > `academic-writing-skills-zh-cn` > `humanizer-zh`。  
> 凡 `humanizer-zh` 的改写建议导致出现口语词（如“严苛得多”“清楚”“做法”“压低”“绕开”“跑通”）或削弱学术精确性，一律驳回并改用正式书面学术表达。完整替换对照表见 [references/register_and_formatting_rules.md](./references/register_and_formatting_rules.md)。

## Operating Modes

根据用户当前输入自动选择对应模式：

- **模式 A（新写 / 通篇大改）**：执行完整 6 步流程（证据盘点 → 架构确认 → 五技能协同成文 → 脚本与引用双审计 → Word 导出与 XML 核验 → 可选第 6 步审稿）。
- **模式 B（Word 批注修订 + 同类拉网）**：先用 `scripts/thesis_audit.py extract-comments` 提取全部批注，逐条定位修改；**每改一处语病或规范问题，必须全篇拉网排查同类表达并一次清零**，再执行审计与写回。
- **模式 C（纯学术语体精修）**：保留原有章节结构、参考文献编号与已嵌入插图，重点清零日常口水话、工程汇报腔、AI 腔与术语漂移，不擅自删改核心事实与数据。

## Quick Start

使用 Python 3.10+。语料工具默认向终端输出，原有 thesis_audit.py 子命令需指定 --output。先尝试公开检索，使用本地全文时按接入指南设置数据库。

```bash
# 1. 提取 Word 批注（模式 B）
python -X utf8 ~/.agents/skills/zh-thesis-writing-suite/scripts/thesis_audit.py extract-comments --docx "./draft.docx" --output "./comments.json"

# 2. 对 Markdown 正文执行五技能语体/规范审计（可附加项目自定义禁用词）
python -X utf8 ~/.agents/skills/zh-thesis-writing-suite/scripts/thesis_audit.py audit-md --md "./draft.md" --output "./md_audit.json"

# 3. 执行学术引用零错漏审计（复用 academic-writing-skills-zh-cn）
python -X utf8 ~/.agents/skills/academic-writing-skills-zh-cn/scripts/audit_citations.py "./draft.md"

# 4. 安全导出 Word（自动备份 + 占用保护 + Pandoc OMML 公式）并执行 XML 核验
python -X utf8 ~/.agents/skills/zh-thesis-writing-suite/scripts/thesis_audit.py export-docx --md "./draft.md" --target "./target.docx" --backup-dir "./backups" --output "./export_report.json"
python -X utf8 ~/.agents/skills/zh-thesis-writing-suite/scripts/thesis_audit.py audit-docx --docx "./target.docx" --output "./docx_audit.json"
```

## Workflow

### Step 1. 事实锁定与模式判定（`researchwrite`）
1. 核对当前文档类型（文献综述 / 开题报告 / 学位论文章节）、真实实验数据、硬件参数、术语锁定表与待确认项；不确定之处标明“待确认”，绝不编造。
2. 如为模式 B，运行 `extract-comments` 导出批注 JSON，逐条列出批注锚点与修改意图。
3. 模式 A 涉及整篇重构或结构调整时，先输出章节大纲与核心改动清单，经用户确认后再动笔。

### Step 2. 结构规划与文献缺口构建（`sci-introduction` + `researchwrite`）
1. 文献综述与国内外现状按“技术流派/机理主线 → 定量局限 → 国内外路径分歧 → 递进研究缺口”组织。
2. 综述段落只评述已有研究及其客观不足，不提前夹带“本文已经做了……”的汇报式推销；在文末或切入点段自然衔接到后续章节。
3. 为每章配置简明导语段与承上启下收尾句，保证整篇论证链闭环（控制语境之外避免滥用“闭环”二字）。

### Step 2.5 中文表达检索与改写（所有工科专业，模式 A、B、C）

1. 读取 [中文表达精修](./references/chinese_expression.md)，优先检查动词搭配、指代和语序。读 [公开表达语料库](./corpus/README.md) 和 [自拟改写](./corpus/examples.tsv)。例如运行 `python -X utf8 scripts/public_corpus.py --name 直接动词 --section 结果`。没有命令行时参考 [单文件指南](./corpus/guide.md)。公开数据不含期刊原段，自拟例句不得作为证据。
2. 已接入授权数据库时，另读 [全文协同写作](./references/fulltext.md)，按篇或按节查看连续正文。检索范围包括没有标签的合格段落。仅在允许处理原文的本地环境使用 --text，不将论文全文或私有文稿发送给外部模型。
3. 根据目标学科和证据独立成句，保留准确自然的原句。说明实际使用的公开资料、本地原段或统计范围，避免把检索命中称为已读。缺少数据库、脚本或其他依赖时说明未执行的检查，不虚构结果。

### Step 3. 五技能协同起草或精修（语体最高优先级锁死）
开始改写前，先查阅 [references/register_and_formatting_rules.md](./references/register_and_formatting_rules.md)，同步执行以下四条红线：
1. **语体锁死（`dissertation-polisher-zh`）**：通篇使用正式客观第三人称工科学术书面语；清零“我们/本人”、口水话与工程汇报词（如“定版/联调/交付/验收/跑通/汇报/工作范围/排期/节点”）；清零内部实验日志代号、脚本名、显卡型号与本地磁盘路径。
2. **衔接与节奏（`academic-writing-skills-zh-cn`）**：保持每段 Given-to-New 推进与长短句交错（单句无断句中文尽量控制在 85 字以内）；全文同一概念严格唯一术语；英文缩略语首次出现给出“中文全称（English Full Name, ABBR）”。
3. **受控去 AI 腔（`humanizer-zh`）**：剥离“此外/值得注意的是/需要指出的是/综上所述/由此可见”“不仅……而且……”“首先……其次……最后……”、破折号 `——`、加粗项目符号列表与空泛升华收尾；**绝不因去 AI 味而引入口语词**。同时严格执行**全篇括号极简红线（覆盖正文、表格与图表标题）**：正文中仅保留英文全称/缩略语首次定义、数学函数/公式编号/物理单位与子图编号三类必要括号；表格中除表头计量单位与待填标记外，禁止使用 `较弱（原因）`、`数值（降幅）` 等括号补充；图题与表题中（含多子图子标题）严禁出现全角括号 `（...）`。
4. **图表与公式规范**：
   - 图题、表题不加句号、逗号、顿号或括号，正文严禁使用“上图/下图/如下表所示”，统一写“见图 X.Y / 见表 X.Y”。
   - 独立编号公式使用 `$$ ... , \qquad (X.Y) $$`（切忌用 `\tag{X.Y}`，避免 Pandoc 转 Word 时丢失编号）。
   - 参考文献每条独立分段（双换行），图片占位或插图使用空 alt `![](...)` 防止 Word 出现双图题。

### Step 4. 自动化多维审计与归零修复

先用 `scripts/corpus_bridge.py lint draft.md` 检查冗语、主语、重复句首与量值表述，并在可用时用 `overlap draft.md` 对照全文。两项均为编辑提示，结合上下文决定。核对修改前后的术语、数据、条件、否定、因果强度及引文归属。以下原有强制检查继续执行。

1. 运行 `scripts/thesis_audit.py audit-md`（如有课题专属禁用词如旧型号、旧采样率、内部代号，通过 `--custom-ban` 传入 JSON 规则文件）。
2. 运行 `academic-writing-skills-zh-cn/scripts/audit_citations.py` 检查正文引用与参考文献表的一致性、顺序编号与孤立条目。
3. 若任一阻塞项（口语黑名单、工程汇报黑名单、AI 腔、禁用词、箭头 `→`、相对位置图表引用、引用错漏）命中数 > 0，**必须定位修复并重新编译与复检，直至全部归零**。

### Step 5. 安全导出 Word 与 XML 结构验收
1. 运行 `scripts/thesis_audit.py export-docx` 调用 Pandoc（`--from markdown+tex_math_dollars --standalone`）导出 `.docx`。脚本会在覆盖目标文件前自动向 `--backup-dir` 备份；若目标 `.docx` 正被 Word 占用锁定，自动写入同目录洁净备选文件名（如 `*_精修版.docx`）并在报告中标明，不破坏用户正在打开的文件。
2. 运行 `scripts/thesis_audit.py audit-docx` 直接解析 `word/document.xml`，核验表格数、图题数、原生可编辑 OMML 编号公式数、参考文献条数，以及禁用词/口语/工程汇报词在最终 `.docx` 中的 0 命中状态。

### Step 6. 可选：导师/盲审视角把关（`paper-review-zh-cn`）
当用户完成整章或全稿定稿、准备提交导师审阅或开题/预答辩前，提示并按需调用 `paper-review-zh-cn` 执行一轮内部严格审阅（重点核查论点-证据匹配度、研究边界、可行性与创新点是否自洽），只修实质缺陷，避免无休止返工。

## Utility Scripts

本技能内置 `scripts/thesis_audit.py`（纯 Python 标准库，无第三方依赖），提供四个子命令，均要求通过 `--output` 输出结构化 JSON 报告：

| 子命令 | 用途 | 关键参数 |
|---|---|---|
| `extract-comments` | 提取 Word 文档全部批注及其锚点段落文本 | `--docx`, `--output` |
| `audit-md` | 审计 Markdown 正文（18+ 项五技能语体/口语/工程汇报/AI 腔/图题/公式/长句规则 + 可选自定义禁用词） | `--md`, `--output`, `[--refs-heading "## 6 参考文献"]`, `[--custom-ban ban.json]` |
| `export-docx` | Pandoc 导出 `.docx`，覆盖目标前自动备份，遇 Word 锁文件自动降级写入安全副文件名 | `--md`, `--target`, `--output`, `[--backup-dir]`, `[--pandoc]` |
| `audit-docx` | 直接解析 `.docx` XML，统计表格、图题、原生 OMML 编号公式、参考文献并做回归黑名单校验 | `--docx`, `--output`, `[--custom-ban ban.json]`, `[--expect-figs N]`, `[--expect-tables N]`, `[--expect-eqs N]`, `[--expect-refs N]` |

## Common Mistakes

1. **放任 `humanizer-zh` 覆盖学位论文语体**：把“物理含义清晰”改成“物理含义清楚”，把“提出了更为严格的约束”改成“严苛得多”。**对策**：始终让 `dissertation-polisher-zh` 掌管词表，`humanizer-zh` 只删结构套话。
2. **只改批注点、不扫全篇同类**：修完用户点名的一处“工程汇报口吻”后，后续章节仍残留“定版/联调/交付/排期/节点”。**对策**：每收到 1 条批注，先扩充黑名单并全篇拉网清零。
3. **Pandoc 导出公式用 `\tag{X.Y}` 导致 Word 丢编号**：Pandoc 转 `.docx` 会静默剥离 `\tag{}`。**对策**：统一写成 `$$ ... , \qquad (X.Y) $$`，并用 `audit-docx` 核验 OMML 编号公式数量。
4. **参考文献单换行导致 Word 合并成一大段，或图片带 alt 导致双图题**：**对策**：参考文献条目之间保留空行，图片语法使用空 alt `![](path)` 配合独立图题段落。
5. **未做备份或文件锁检测直接覆写用户正在打开的 Word**：导致 `IOException` 或丢弃用户未保存批注。**对策**：一律通过 `export-docx` 自动备份并捕获锁文件异常。
6. **正文、表格或图表标题高频使用全角括号 `（...）` 做补充插注**：不仅正文易出现“带旁注说明书”式 AI 腔，对比表单元格也常满屏堆砌 `弱（黑箱）`、`4.24（较精确求根下降 81.49%）`、图题夹带 `（工况 A）` 等括号补充。**对策**：正文仅保留英文术语/缩略语定义与数学/单位/子图必要括号，表格仅保留表头单位与待填项，图题表题严禁全角括号，由 `thesis_audit.py` 的 `Prose_parenthetical_stuffing` 与 `Table_parenthetical_stuffing` 及图题检查自动清零。
