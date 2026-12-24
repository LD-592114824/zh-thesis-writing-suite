# 中文工科学位论文写作套件

[推荐提示词](#推荐提示词) · [公开语料库](corpus/README.md) · [100 篇论文索引](corpus/papers.csv) · [接入本地全文](corpus/README.md#接入自己有权使用的全文) · [安装方法](#安装方法)

面向中文工科论文、开题报告和文献综述。套件把证据核对、中文表达精修、引文检查和 Word 导出串在一起。你可以只改一句，也可以处理一个章节。

**公开版开箱可用。** 仓库提供 100 篇论文的来源索引、4,934 段的语言特征、24 类用法和 [24 组自拟改写对照](corpus/examples.tsv)。期刊样本以机械工程为主，表达方法可跨专业参考。期刊原文和个人数据库未随仓库发布。接入已有授权的本地全文后，可连续阅读整篇的合格段落，包括没有高亮的内容。

> **示例 · 材料工程**<br>
> 原句　随着烧结温度的不断升高，试样的孔隙率整体呈现出逐步下降的变化趋势。<br>
> 修改　试样的孔隙率随烧结温度升高而逐渐降低。<br>
> 让“孔隙率”直接作主语，删去重复的趋势描述，保留“逐渐”所表达的变化过程。

## 写前选样，写后比读

[三个内置模块的用法与跨专业示例](references/prose_calibration.md) · [12 类语体线索](corpus/calibration.csv) · [可选反防御性写作](optional/anti-defensive-writing/SKILL.md)

先按章节功能查看原段中的主语、动作和条件。写后复查修饰语、段落收束及跨章节重复，区分必要的术语复现和缺少新信息的重复。自动审查提供原文位置与比读建议，修改仍需结合具体研究。

公开索引覆盖 98 篇论文中的 3,264 个候选段。写作时有授权全文可用本地比读命令。普通聊天工具可附上单文件指南，无需安装其他工具。

## 连续论述与提纲式写作

[用跨专业示例判断何时保留分点](references/continuous_prose.md) · [同节连读索引](corpus/discourse.csv) · [自动复核](#改稿前后如何复检)

把研究现状写成“以下三方面”后逐项加小标题，容易把同一组证据拆散。新版先判断这些内容能否在自然段里接续，再决定是否保留编号。试验步骤、独立结论和模板规定的条目可以保留。九类线索可定位 98 篇论文中的 1,801 个中心段，支持按同一节连读前后文。

## 句段精修与证据复核

[跨专业改写示例与判断依据](references/prose_revision.md) · [改稿前后如何复检](#改稿前后如何复检)

例如“在独立测试集上的误差为 8%，在训练集上进一步降至 5%”容易让人理解为性能改善。若两组数据的用途不同，可写成“独立测试集和训练集上的误差分别为 8% 和 5%”。这里保留了两个数值，去掉了证据尚不能支持的判断。

## 推荐提示词

复制下列任一段，将方括号替换为自己的材料。使用普通聊天工具时，可以附上 [单文件表达指南](corpus/guide.md)。能读取仓库的 AI 可直接调用 `zh-thesis-writing-suite`。

**可选 · 反防御性写作**　推荐使用 ChatGPT 写作时开启。默认关闭，其他模型也可按需使用。将下面的指令加在任一写作提示词前即可。用“关闭反防御性写作”可在当前任务中停用。

```text
本次使用 zh-thesis-writing-suite，并开启 anti-defensive-writing。
先核对证据，突出最有依据的贡献，删去无根据的自我贬低、重复辩解和无关的过程叙述。
保留关键局限、负向结果、比较基准和必要限定，准确区分已完成的工作与计划。
```

参阅[启用范围与改写示例](references/anti_defensive.md)。该选项用于模型写作，与可选审稿分别控制，无需修改命令行参数。

### 通用提示词 · 写作与二次校准

```text
使用 zh-thesis-writing-suite 和获准使用的中文工科语料，完成以下写作或精修。
先核对研究对象、条件、数据和引文。写前按章节功能选取多篇合格论文，连读相邻原段，
观察作者怎样安排主语、动词和限定条件。离开范文，用我的材料独立成文。
让动作直接进入谓语，减少层层修饰、汇报措辞和隐性分点。保留专业名称和必要的编号。
连读相关章节，检查每一处重复是否增加了证据、方法或解释，删去没有新信息的评价。
写完再比读同类原段，复核语气、句间衔接和段落收束。无需模仿词频或句长。
保留负向结果、必要限定、数值归属及比较口径。区分一致性与准确性、计划与已验证的结果。
先给入稿正文。正文外简述实际比读范围和关键待核项。只能看公开特征时如实说明。
专业、章节、模板要求及材料：[填写]
```

### 1. 按优质中文期刊的表达习惯精修

```text
使用 zh-thesis-writing-suite 和配套中文工科表达语料库，精修下文。
先读相邻段落，判断主语、动词和指代是否清楚。参考同类章节的用词搭配、
虚词位置、长短句安排和上下句衔接，减少空泛评价、重复铺垫与机械排比。
能直接陈述观察结果时，让研究对象或具体指标作主语。原句准确自然时保留。
正文以自然段为主。先判断相邻内容是同一问题的不同证据，还是必须单列的独立任务。
不要先凑出几个方面，再逐项写编号、小标题和解释。检查反复出现的“在……方面”
“从……来看”和“一是、二是、三是”。让前段末句中的对象、条件或发现自然引出下段。
话题变了可以分段，不强并，不补造因果。保留学校要求、可复现步骤和需逐项引用的结论。

严格保留专业术语、数据、单位、比较基准、否定、适用条件、因果强度和引文归属。
只借鉴表达，不搬用范文的研究内容。先给可直接入稿的正文，再简述必要改动。
固定术语保持原名。多层修饰可拆为动作。条件和结论相邻，紧密的短句可合并。
检查“分别”前后的对应关系，勿自行补入平均值、因果关系或显著性。
如果只使用了公开特征和自拟示例，请如实说明，不要声称读过论文原文。

专业及章节：[填写]
原文及前后文：[粘贴获准处理的内容]
```

### 2. 根据图表和实验记录撰写结果与讨论

```text
使用 zh-thesis-writing-suite，根据我提供的图表、数据和实验记录撰写结果与讨论。
先核对比较对象、试验条件、指标定义和量纲，确定材料能支持的判断。
围绕同一组数据连续论述，条件变化时自然分段。不要按每幅图或每个指标各列一点。
保留必要的图表编号，不用连续的概括性小标题代替分析。
参考语料库中“结果与讨论”的表达，写清变化方向、幅度、局部差异和适用条件。
先核对统计量、评价条件和数据来源。条件不可比时，分别报告结果，不写成性能提升。
直接陈述收益与代价，区分观测、推测与已证实的原因。不要把仿真写成实测，或把数值差异写成统计显著。
正文后另列关键结论对应的图表或数据出处。材料不足的地方列为待核，不补造数值。

本节问题：[填写]
图表、记录及必要背景：[提供获准使用的材料]
```

### 3. 让本地 AI 对照完整论文写作

```text
请同时读取 zh-thesis-writing-suite 的 SKILL.md、全文协同写作指南和本地授权语料库。
先核实数据库是否可用，再按章节功能选择多篇论文，连续阅读相关正文和相邻段落。
不要把取样限制在旧版精选、标黄词句或某一专业。优先参考 CI Q1，择优参考 Q2。
优先检索“段落间承接”“证据递进”和“合理分点”，核对前段末句如何引出下一段。
正文以自然段为主。先判断相邻内容是同一问题的不同证据，还是必须单列的独立任务。
不要先凑出几个方面，再逐项写编号、小标题和解释。检查反复出现的“在……方面”
“从……来看”和“一是、二是、三是”。让前段末句中的对象、条件或发现自然引出下段。
话题变了可以分段，不强并，不补造因果。保留学校要求、可复现步骤和需逐项引用的结论。
写完运行结构审查，逐组判断是否保留，核对改写前后的事实与引文。
再按相同章节比读原段，检查多层定语、动词和段末评价。对照其他章节，看相近表述增加了什么信息。
Q3、Q4、低置信及评测材料仅供查阅。比较不同作者的句法和语气，再用我的事实独立成文。
写完后复核术语、数据、因果语气和措辞重合。正文外列出实际读过的篇号和段号，
将原文阅读、统计扫描和自拟示例分开说明。没有全文访问权限时改用公开资料。
不要将原文、数据库或私有文稿发送给外部服务。

任务和材料：[填写]
```

如需逐篇研读，可追加“按阅读计划分批读完全部合格正文，记录已读段号和可迁移的表达特点。未完成时给出下一批编号。” 一次生成阅读计划不代表模型已读完全部论文。

### 4. 专项复核提纲式写作

```text
请用 zh-thesis-writing-suite 复核下文的提纲式写作。先连读整节，找出总起句后反复使用
编号、段内标题和解释的地方，也检查不带编号的重复段首和只有一小段的小节。
正文以自然段为主。先判断相邻内容是同一问题的不同证据，还是必须单列的独立任务。
不要先凑出几个方面，再逐项写编号、小标题和解释。检查反复出现的“在……方面”
“从……来看”和“一是、二是、三是”。让前段末句中的对象、条件或发现自然引出下段。
话题变了可以分段，不强并，不补造因果。保留学校要求、可复现步骤和需逐项引用的结论。
先给出可直接入稿的正文，再简述哪些列项有保留价值。核对各项的数字、引文和条件，
不得改变证据强度或把计划写成已完成的工作。能运行工具时复查修改稿，如实说明范围。

章节、模板要求及原文：[填写]
```

## 快速试用

| 你的环境 | 从这里开始 |
|---|---|
| 只能在聊天窗口提供文件 | 使用 [单文件指南](corpus/guide.md) 和提示词 1 或 2 |
| AI 可读取本仓库 | 读取 [SKILL.md](SKILL.md)，检索公开特征与自拟对照 |
| 本机已有获准处理的全文 | 按 [本地导入说明](corpus/README.md#接入自己有权使用的全文) 接入数据库，使用提示词 3 |

在仓库根目录运行以下命令，查看与“直接动词”相关的表达建议、自拟改写和论文来源。只需 Python 3.10+，无需 API 密钥。

```bash
python -X utf8 scripts/public_corpus.py --name 直接动词 --section 结果
```

完整工作流还可调用下列配套技能。缺少依赖时，请说明实际完成的检查。

## 核心五技能分工与裁决优先级

> **语体最高裁决顺序**：`dissertation-polisher-zh` > `academic-writing-skills-zh-cn` > `humanizer-zh`

| 依赖技能 | 角色定位 | 核心职责与权限边界 |
|---|---|---|
| `researchwrite` | 逻辑与证据主脑 | 先核对证据再定提纲，严禁编造数据与越界推论 |
| `sci-introduction` | 综述与缺口架构师 | 按技术路线/国内外对比归纳现状，从不足自然过渡至切入点（综述段不提前推销自身工作） |
| `academic-writing-skills-zh-cn` | 学术衔接与引用审计官 | 控制段内 Given-to-New 递进、术语唯一与长短句节奏；调用 `audit_citations.py` 审计引用零错漏 |
| `dissertation-polisher-zh` | **学术语体最高裁决者** | 锁死正式中文工科学位论文书面语，清零口水话、工程汇报腔及格式瑕疵 |
| `humanizer-zh` | **受控去 AI 腔手术刀** | **仅限**剥离 AI 过渡套话、破折号、加粗清单与机械“首先/其次/最后”；**严禁**把学术动词改成日常口语 |
| `anti-defensive-writing` *（可选，默认关闭）* | 反防御性写作 | 推荐 ChatGPT 写作时开启。突出已有证据支持的贡献，删去无依据的自我贬低和反复辩解，保留关键限制及负向结果 |
| `paper-review-zh-cn` *(可选第 6 步)* | 导师/盲审把关官 | 终稿交付前模拟严格指导教授/评审视角排查论点-证据一致性 |

---

## 支持的三种工作模式

- **模式 A（新写 / 通篇大改）**：证据锁定 → 架构确认 → 五技能协同成文 → 审计与复核 → 安全导出规范 Word → 可选终审。
- **模式 B（Word 批注修订 + 同类拉网）**：提取 `.docx` 批注与锚点段落，修订批注并排查全文同类问题，按语境处理。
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

[anti-defensive-writing 套件版](optional/anti-defensive-writing/SKILL.md) 已随仓库提供。默认关闭，推荐 ChatGPT 写作时显式开启。可直接读取，或使用已安装的同名技能。套件版明确要求保留关键负向结果、验证范围和必要对照，原有五个核心技能独立可用。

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

## 语体校准命令

从仓库根目录运行。第一条查公开特征，后两条需要本地授权数据库。`--draft` 用于单节 Markdown，整篇 Word 可直接用下方的 `audit-docx`。

```bash
python -X utf8 scripts/public_corpus.py --section 结果 --style 动词使用
python -X utf8 scripts/corpus_bridge.py calibrate --section 结果 --style 研究结果表达 --text
python -X utf8 scripts/corpus_bridge.py calibrate --section 结果 --draft results.md --style 段落收束 --text
```

## 改稿前后如何复检

```bash
python -X utf8 scripts/corpus_bridge.py lint after.md --before before.md
python -X utf8 scripts/thesis_audit.py audit-md --md after.md --output report.json
python -X utf8 scripts/thesis_audit.py audit-docx --docx after.docx --output word-report.json
```

第一条比较正文的数值与部分单位、统计词、变化方向、否定、语气和引文标记。数值或引文数量相同、顺序变化时也会提示。没有原稿时省略 `--before before.md`。程序只检查表面差异，仍需核对哪些数值属于哪些对象，以及表格、公式、单位换算与引文所支持的主张。

后两条都在 JSON 的 `editorial_review` 中给出句段建议，供逐项判断。新增“语言与信息复核”和“语体校准”。跨节候选同时标出两个位置，需人工判断语义。章节匹配不足时只做局部复核。长句、连续短句或连接词不直接决定优劣。技术语境下的“节点”“需求”“进行了”等不再单独阻断。明确的格式错误及 `--custom-ban` 仍可阻断。若需沿用旧版禁词检查，在任一审计命令末尾加 `--strict-style`。请保留完整 scripts 目录。

结构提示按组给出。`outline_list` 对应连续编号，`outline_parallel` 对应重复段首或标签，`outline_headings` 对应连续短小节。可在“提示”中查看范围和建议。Word 位置按 XML 段落计数，同一段内的手动换行可能对应同一段号。提示本身不阻断。通过格式检查后仍需复核结构。

```bash
python -X utf8 scripts/corpus_bridge.py lint draft.md --section 研究现状
python -X utf8 scripts/thesis_audit.py audit-docx --docx steps.docx --allow-lists --output steps.json
python -X utf8 scripts/public_corpus.py --flow 段落间承接 --section 结果
python -X utf8 scripts/corpus_bridge.py flow --name 证据递进 --section 结果 --text
```

最后一条仅用于有权读取本地全文的环境。`--section` 在审查时指定初始章节，遇到正文标题后更新。在模板要求列项的片段上用 `--allow-lists` 可跳过编号、序词、标签式列项和短小节提示，仍检查重复的“在……方面”等框架。该选项作用于整份输入，自定义禁项和严格模式仍有效。

## 语料工具

| 文件 | 用途 |
|---|---|
| [公开检索](scripts/public_corpus.py) | 按表达、章节、篇号和 CI 分区查询公开资料 |
| [本地建库](scripts/build_local.py) | 导入已核准的 Markdown、TXT 文本 |
| [全文阅读](scripts/read_book.py) | 统计、安排阅读批次和读取连续段落 |
| [原文检索与复检](scripts/corpus_bridge.py) | 查询用法、检查语言问题和连续措辞重合 |
| [语体与格式](references/register_and_formatting_rules.md) | 学术措辞、公式和图表规范 |

执行 `python -m unittest discover -s tests` 可运行语料工具测试。

## License

代码参见 [MIT License](LICENSE)。论文题录和来源链接用于定位，论文权利归各自权利人所有。
