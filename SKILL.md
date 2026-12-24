---
name: zh-thesis-writing-suite
description: >-
  Version 2.0.1. Evidence-led Chinese engineering prose, intent retrieval and editing.
  Orchestrates five core skills with optional anti-defensive writing and peer review for writing,
  restructuring, comment-revising, and auditing Chinese engineering graduate
  theses, thesis proposals (开题报告), and literature reviews (文献综述).
  Locks strict formal academic register by prioritizing dissertation-polisher-zh
  and academic-writing-skills-zh-cn over humanizer-zh (restricting humanizer-zh
  strictly to stripping AI boilerplate without introducing colloquialisms or
  engineering-report tone). Use whenever the user asks to write or overhaul an
  academic thesis/proposal/review with the five-skill workflow, eliminate
  colloquialisms (口水话) and engineering-report tone (工程汇报腔), revise Word
  commented drafts with same-class sweeps, or invoke "五技能组合", "五技能写作",
  "五技能分工", or "中文学位论文写作套件". Use for 中文工科表达精修、模仿优质期刊行文、语料辅助写作、去 AI 味、中文句法自然度、信息增量、跨章节复核、语体校准、连续论述、过度分点与提纲式写作审查、句段改写及改稿前后证据核对。
---

# 中文工科学位论文五技能写作套件（zh-thesis-writing-suite）

## Overview

适用于各工科专业的学位论文、开题报告、文献综述与论文段落。以研究事实、学科定义和用户指定的格式为准。先让读者看清对象、动作、条件和判断，再调整措辞与节奏。作者写得准确自然的部分原样保留。

### 2.0 写作入口

先读[生成与独立审读](references/generation.md)。以下步骤属于套件内部工作，按任务取舍。读者只收到要求的正文和必要的待核项。旧版审查模块留到成稿后使用。

- 先定改动深度。轻度润色和学术精修保留作者原句作为参照。深度重写与独立写作先提取并复核事实，起草时关闭原文，保留术语、原始数据、出处与证据边界。未授权重构时不得扩大改动范围。
- 先明确读者此处需要知道什么，再依表达意图比较不同作者的写法。观察具体谓语、主语承接、修饰范围、数字与参照物的距离。范文只能影响表达，不能贡献研究事实。话题相同但写法不合适时弃用。没有可用原文时从材料直接写。
- **起草前先定最后一个有依据的判断。** 逐项核对“对象、关系、范围、状态”，把同一对象的事实合写。可以调换陈述顺序，不能调换事实的方向或承担动作的对象。每个新分句须能指出材料中相应的关系。不要为连贯添加机理、效果或下一步建议。原文只报关系时，写到关系为止。句间承接必须有证据。决定下一句该补什么，何处可以结束。允许不设置总起句、结尾评价或形式对称的分项。保留足以复现方法的次序和必要编号。
- 审读时另起无历史上下文，只给核准事实、读者问题和待审正文。在本机没有独立通道时改用同上下文复读并如实说明。用原材料核对两稿，按句择优，错误的改写直接退回。若编辑稿引入新判断，沿材料逐句恢复。若原句已经准确、没有证据支持扩写，直接沿用原句。未经核对的模型输出只是候选稿。

### 原有三个表达复核模块

写作或校订时读[中文表达与语料对照](./references/prose_calibration.md)。单句只处理适用的语言问题。全文按章节功能连读并复核。下列模块适用于所有工科，不依赖可选技能。

| 模块 | 写作时执行 |
|---|---|
| `natural_chinese_prose` | 先找中心词和主要动作。把不必要的名词化表达改成动词，检查多层定语和管理性措辞。保留规范名称、真实限制及简洁的原句。 |
| `semantic_redundancy_review` | 逐段检查末句的信息增量，比较不同章节的相近论述。保留必要复述，核实各处是否引入新问题、新证据或新判断。检查段内隐性分点和跨节证据版本。 |
| `academic_prose_calibration` | 写前选取不同作者在同类章节的表达实例，写后再次比读。只在能读取原文时声称比读。统计只决定复读顺序，不作为写作配额。 |

### 可选技能的启用规则

`anti-defensive-writing` 默认关闭。**推荐使用 ChatGPT 写作时按需开启**，模型名称不触发自动调用。仅当用户在当前写作任务中明确要求启用该技能、开启反防御性写作或直接要求消除防御性措辞时启用。以用户最近的明确指令为准，关闭后恢复基础流程。新任务不继承。讨论技能本身、引用示例、普通润色和单纯去 AI 腔均不触发。开关独立于可选审稿，适用于单句精修及模式 A、B、C。

启用后先读[反防御性写作边界与示例](./references/anti_defensive.md)。通过技能目录按名称读取 `anti-defensive-writing`，或查找与本套件同级的 `anti-defensive-writing/SKILL.md`、`~/.codex/skills/anti-defensive-writing/SKILL.md`、`~/.agents/skills/anti-defensive-writing/SKILL.md`。仓库还提供[反防御性写作套件版](./optional/anti-defensive-writing/SKILL.md)，启用后可直接读取。也可使用用户直接提供的技能原文。所有来源均缺失时说明未加载该技能，按套件现有规范继续，不中断写作。未开启时无需查找或加载。

事实、引文、评价口径、用户指定的结构和学术语体规则优先。即使外部技能建议回避不占优的结果，也必须保留影响结论的局限、负向结果和必要限定。禁止事后更换基准、隐去主要指标或选择性报告。不能凭词表删除“仅”“未”“下降”。

## 使用范围

- 改一句或一段时，结合上述生成步骤按[句段精修与证据复核](./references/prose_revision.md)处理。默认返回可以入稿的文字。只在用户要求或有歧义时另列改动依据与待核事项。
- 写章节或改全文时，读上下文、术语和数据来源，选择下列模式。涉及重构、脚本审计或导出时执行对应步骤。核对工作放在正文外。
- 仅评价稿件时，保持只读。对同一内容并排举例，分别评价用词、句子、段落和证据强度。不得从文风推断作者身份或用自动提示数代替优劣判断。

## Dependencies

本技能负责统筹调度，不重复实现底层技能，执行前按需读取并遵循以下已安装技能：

| 依赖技能 | 角色定位 | 核心职责与边界 |
|---|---|---|
| `researchwrite` | 逻辑与证据主脑 | 先盘点事实与证据，再确立论点与章节合同；严禁编造数据、虚构实验或越界推论 |
| `sci-introduction` | 综述与缺口架构师 | 按研究问题、方法或证据组织文献综述；由现有不足自然推导研究切入点，**禁止在综述段提前推销自身工作** |
| `academic-writing-skills-zh-cn` | 学术衔接与引用审计官 | 控制段内 Given-to-New 推进、术语唯一性与句长节奏；调用其 `scripts/audit_citations.py` 执行引用一致性与顺序编号核验 |
| `dissertation-polisher-zh` | **中文学术语体最高裁决者** | **拥有最高语体优先级**；强制正式中文工科学位论文书面语，清零日常口语与工程汇报口吻，执行“本X”一致性、图题无标点、缩略语首现定义与公式规范 |
| `humanizer-zh` | **受控去 AI 腔手术刀** | **权限严格受限**：仅用于清除 AI 腔与机械套话（空泛过渡词、虚假对比、破折号、加粗项目清单、“首先/其次/最后”堆砌），**严禁将正式学术动词或形容词改写为日常口语** |
| `anti-defensive-writing` *（可选，默认关闭）* | 反防御性写作 | 推荐 ChatGPT 写作时开启。突出已有证据支持的贡献，删去无依据的自我贬低和反复辩解，保留关键限制及负向结果 |
| `paper-review-zh-cn` *(可选第 6 步)* | 导师/盲审模拟把关官 | 成稿导出前或用户明确要求时，以严格指导教授/审稿人视角复核论证严密性、主张与证据边界以及跨章节一致性 |

### 冲突裁决总则（不可违反）

> **语体裁决顺序**：`dissertation-polisher-zh` > `academic-writing-skills-zh-cn` > `humanizer-zh`。  
> 凡 `humanizer-zh` 的改写建议导致出现口语词（如“严苛得多”“清楚”“做法”“压低”“绕开”“跑通”）或削弱学术精确性，一律驳回并改用正式书面学术表达。完整替换对照表见 [references/register_and_formatting_rules.md](./references/register_and_formatting_rules.md)。

## Operating Modes

根据用户当前输入自动选择对应模式：

- **模式 A（新写 / 通篇大改）**：执行完整 6 步流程（证据盘点 → 架构确认 → 五技能协同成文 → 脚本与引用双审计 → Word 导出与 XML 核验 → 可选第 6 步审稿）。
- **模式 B（Word 批注修订 + 同类拉网）**：先用 `scripts/thesis_audit.py extract-comments` 提取全部批注，逐条定位修改；**逐项排查全文同类问题，结合上下文处理，不按同词批量替换**，再执行审计与写回。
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

**若开启反防御性写作**，在事实核对后先确定材料能支持的主要贡献及成立条件。按论证需要取舍过程细节。开题报告分别交代前期发现和拟检验的问题。批注修订与局部精修遵守原有改动范围。

### Step 2. 结构规划与文献缺口构建（`sci-introduction` + `researchwrite`）
1. 围绕问题比较已有工作解决了什么、在什么条件下仍有局限。可按机理、方法或评价条件组织。文献确有分歧时写明依据，不强行构造地域或技术路线的对立。
2. 综述段落只评述已有研究及其客观不足，不提前夹带“本文已经做了……”的汇报式推销；在文末或切入点段自然衔接到后续章节。
3. 在读者需要转换问题或尺度时，用上一段的具体发现引出下一段。删去仅预告目录或重复结论的句子。

### 连续论述与提纲式写作约束（高优先级，适用所有专业和模式）

先读[连续论述与提纲式写作约束](./references/continuous_prose.md)。本规则用于论文正文，不限制审计报告或用户要求的大纲。

正文以自然段为主。先判断相邻内容是同一问题的不同证据，还是必须单列的独立任务。
不要先凑出几个方面，再逐项写编号、小标题和解释。检查反复出现的“在……方面”
“从……来看”和“一是、二是、三是”。让前段末句中的对象、条件或发现自然引出下段。
话题变了可以分段，不强并，不补造因果。保留学校要求、可复现步骤和需逐项引用的结论。

摘要、背景、研究现状、研究不足、理论分析和结果讨论从严复核。研究内容和方法视任务独立性而定。创新点、算法流程、独立结论和规范条款可按需编号。不要把每段统一写成“现状、问题、措施”，也不要只删编号或用加粗词替代小标题。保留用户指定的层次与交叉引用。

### Step 2.5 中文表达检索与改写（所有工科专业，模式 A、B、C）

1. 读取 [中文表达精修](./references/chinese_expression.md)，优先检查动词搭配、指代和语序。读 [公开表达语料库](./corpus/README.md) 和 [自拟改写](./corpus/examples.tsv)。例如运行 `python -X utf8 scripts/public_corpus.py --name 直接动词 --section 结果`。没有命令行时参考 [单文件指南](./corpus/guide.md)。公开数据不含期刊原段，自拟例句不得作为证据。
2. 已接入授权数据库时，另读 [全文协同写作](./references/fulltext.md)，按篇或按节查看连续正文。检索范围包括没有标签的合格段落。仅在允许处理原文的本地环境使用 --text，不将论文全文或私有文稿发送给外部模型。
3. 根据目标学科和证据独立成句，保留准确自然的原句。说明实际使用的公开资料、本地原段或统计范围，避免把检索命中称为已读。缺少数据库、脚本或其他依赖时说明未执行的检查，不虚构结果。

4. 跨段写作时先运行 `python -X utf8 scripts/public_corpus.py --flow 段落间承接`。有授权原文时可用 `python -X utf8 scripts/corpus_bridge.py flow --name 段落间承接 --text`，比较不同论文前段末句与本段开头，再按需回读整节。遇到必要列项时对照“合理分点”。不能只模仿编号或段落长度。

5. 写前按章节选样。公开检索用 `python -X utf8 scripts/public_corpus.py --section 结果 --style 动词使用`。本地获准环境可用 `python -X utf8 scripts/corpus_bridge.py calibrate --section 结果 --style 研究结果表达 --text`。替换章节及观察项，比较原段中的具体用法。不能把机械工程样本的用词强加给其他专业。

### Step 3. 按句段精修

读取[句段精修与证据复核](./references/prose_revision.md)。以下判断用于审校，不按这四项机械安排论文段落。

- **句子**　先抽出主语、谓语和宾语。比较同类指标，找出多层定语真正修饰的中心词。把可确认的操作还原成动词，保留规范术语、试验名和必需的重复。
- **衔接**　连读前后句。主语相同、语义紧密时可以合句。对象改变时补出名词。条件与结果、基准与比较值尽量放在一起。不要为句长配额拆句。
- **段落**　分别判断一句有几个判断、整段有几个重点。观察、解释、局限转换时考虑分段。先写具体发现，删去不增加信息的评价和引导语。
- **证据**　写“提高、降低、进一步改善”前先比对样本、工况、基准、指标、统计量和单位。评价条件不同时分述结果。收益与代价同等呈现。保留否定、范围和推测，禁止擅加“平均”“显著”“首次”“证明”或将计划改成既有结果。

### Step 3.5 学术语体与格式
同时查阅[语体与排版手册](./references/register_and_formatting_rules.md)。术语和量值含义优先于同义替换。
1. **语体锁死（`dissertation-polisher-zh`）**：通篇使用正式客观第三人称工科学术书面语；避免无关的自称、口语和项目汇报措辞。删除无关内部代号及私人路径。保留复现实验所需的软硬件规格、型号、正式试验名称和技术术语，区分项目节点与网络节点等同形用法。
2. **衔接与节奏（`academic-writing-skills-zh-cn`）**：已知信息引出新信息，句长依表达需要调整；全文同一概念严格唯一术语；英文缩略语首次出现给出“中文全称（English Full Name, ABBR）”。
3. **受控去 AI 腔（`humanizer-zh`）**：审查重复起句、空泛评价、机械排比和工程汇报腔。保留有实义的连接、列举和限定词。不能为回避某个词而改变主语、术语、统计量或判断强度。同时严格执行**全篇括号极简红线（覆盖正文、表格与图表标题）**：正文中除必要的列项序号外，仅保留英文全称/缩略语首次定义、数学函数/公式编号/物理单位与子图编号三类必要括号；表格中除表头计量单位与待填标记外，禁止使用 `较弱（原因）`、`数值（降幅）` 等括号补充；图题与表题中（含多子图子标题）严禁出现全角括号 `（...）`。
4. **图表与公式规范**：
   - 图题、表题不加句号、逗号、顿号或括号，正文严禁使用“上图/下图/如下表所示”，统一写“见图 X.Y / 见表 X.Y”。
   - 独立编号公式使用 `$$ ... , \qquad (X.Y) $$`（切忌用 `\tag{X.Y}`，避免 Pandoc 转 Word 时丢失编号）。
   - 参考文献每条独立分段（双换行），图片占位或插图使用空 alt `![](...)` 防止 Word 出现双图题。

### Step 4. 修改前后核对与审计

写后回看各节的自然度、信息增量和证据边界。审查报告中的“语体校准”使用公开统计。对获准读取的本地语料，写前命令加入 `--draft results.md` 比对单节草稿。回到对应原段检查明显差异。检查跨章节复述是否承担不同功能，再决定删改。无同类样本则说明限制，勿强行匹配。保留省略后会改变结论的词句。

若开启反防御性写作，回查原稿的重要反例、主要指标和必要限定是否仍在，确认没有把局部结果夸大成整体优势，也没有把研究计划写成已验证的贡献。审稿与回复阶段逐项回答实质问题。

连读整节，逐组复核编号小标题、隐性分点和碎片化小节。审计中的“结构复核”给出组数，“提示”定位起止行或段。无章节标题的片段可传 `--section 研究现状`。仅在模板明确要求列项的片段使用 `--allow-lists`。默认将段首全角序号交给结构复核，必要编号不作括号解释处理。改后检查原条目中的事实、引文和交叉引用是否完整。

对已有 Markdown，运行 `python -X utf8 scripts/corpus_bridge.py lint after.md --before before.md`。无原稿时省略 `--before`。本地有授权语料时可用 `overlap` 检查连续重合。按原稿逐项核实术语、数据归属、单位、方向、条件、否定和引文，无文本差异提示也需检查对象调换。没有可运行的文件时直接对照上下文，不宣称运行了工具。

1. 运行 `scripts/thesis_audit.py audit-md`（如有课题专属禁用词如旧型号、旧采样率、内部代号，通过 `--custom-ban` 传入 JSON 规则文件）。
2. 运行 `academic-writing-skills-zh-cn/scripts/audit_citations.py` 检查正文引用与参考文献表的一致性、顺序编号与孤立条目。
3. 查看 `editorial_review` 的段落、句法和推断提示。逐条判断，不追求提示数为零。核对 `blocking_total` 与用户要求，修复明确错误后复检。必要术语、原始引文与项目规则冲突时保留事实并报告冲突。仅需兼容旧式禁词检查时，使用 `--strict-style`。

### Step 5. 安全导出 Word 与 XML 结构验收
1. 运行 `scripts/thesis_audit.py export-docx` 调用 Pandoc（`--from markdown+tex_math_dollars --standalone`）导出 `.docx`。脚本会在覆盖目标文件前自动向 `--backup-dir` 备份；若目标 `.docx` 正被 Word 占用锁定，自动写入同目录洁净备选文件名（如 `*_精修版.docx`）并在报告中标明，不破坏用户正在打开的文件。
2. 运行 `scripts/thesis_audit.py audit-docx` 直接解析 `word/document.xml`，核验表格数、图题数、原生可编辑 OMML 编号公式数、参考文献条数，以及禁用词/口语/工程汇报词在最终 `.docx` 中的 复查结果。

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
2. **只改批注点、不扫全篇同类**：修完用户点名的一处“工程汇报口吻”后，后续章节仍残留“定版/联调/交付/排期/节点”。**对策**：逐处辨认同类用法，技术含义和项目管理含义分开处理。
3. **Pandoc 导出公式用 `\tag{X.Y}` 导致 Word 丢编号**：Pandoc 转 `.docx` 会静默剥离 `\tag{}`。**对策**：统一写成 `$$ ... , \qquad (X.Y) $$`，并用 `audit-docx` 核验 OMML 编号公式数量。
4. **参考文献单换行导致 Word 合并成一大段，或图片带 alt 导致双图题**：**对策**：参考文献条目之间保留空行，图片语法使用空 alt `![](path)` 配合独立图题段落。
5. **未做备份或文件锁检测直接覆写用户正在打开的 Word**：导致 `IOException` 或丢弃用户未保存批注。**对策**：一律通过 `export-docx` 自动备份并捕获锁文件异常。
6. **正文、表格或图表标题高频使用全角括号 `（...）` 做补充插注**：不仅正文易出现“带旁注说明书”式 AI 腔，对比表单元格也常满屏堆砌 `弱（黑箱）`、`终值（降幅）`、图题夹带 `（工况 A）` 等括号补充。**对策**：正文仅保留英文术语/缩略语定义与数学/单位/子图必要括号，表格仅保留表头单位与待填项，图题表题严禁全角括号，由 `thesis_audit.py` 的 `Prose_parenthetical_stuffing` 与 `Table_parenthetical_stuffing` 及图题检查自动清零。
