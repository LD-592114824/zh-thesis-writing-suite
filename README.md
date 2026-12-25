# 中文工科学位论文写作套件 4.0.0

[推荐提示词](#推荐提示词) · [公开语料库](corpus/README.md) · [300 篇论文索引](corpus/papers.csv) · [接入本地全文](corpus/README.md#接入自己有权使用的全文) · [安装方法](#安装方法)

面向中文工科论文、开题报告和文献综述。套件把证据核对、中文表达精修、引文检查和 Word 导出串在一起。你可以只改一句，也可以处理一个章节。

**公开版开箱可用。** 仓库提供 300 篇论文的来源索引、19,859 段的语言特征、24 类用法和 [24 组自拟改写对照](corpus/examples.tsv)。按主领域归类，覆盖分布不均。期刊原文和个人数据库未随仓库发布。接入已有授权的本地全文后，可连续阅读整篇的合格段落，包括没有高亮的内容。

> **示例 · 材料工程**<br>
> 原句　随着烧结温度的不断升高，试样的孔隙率整体呈现出逐步下降的变化趋势。<br>
> 修改　试样的孔隙率随烧结温度升高而逐渐降低。<br>
> 让“孔隙率”直接作主语，删去重复的趋势描述，保留“逐渐”所表达的变化过程。

## 4.0 如何生成正文

先看[各领域可用篇数](corpus/coverage.json)与[检索和写作示例](references/domains.md)。同域写作比较不同作者对相似对象的用词和语序。跨域写作只借用条件、比较和承接关系。领域筛选在打分前生效，指定领域缺样时返回空结果。

```bash
python scripts/public_corpus.py --domain 食品与加工工程 --section 结果
python scripts/generate.py domains
python scripts/generate.py voice --domain 车辆与悬架 --strategy deep --intent 趋势转折 --text
python scripts/generate.py voice --domain 土木与结构 --strategy transfer --intent 条件比较 --text
```

第一条只查公开索引，后三条需要授权本地库。

**原句直接参与起草。** 本地版先按写作目的找出真实原句，连同动词搭配、谓语前后的成分顺序、同类论文的表达分布，放入起草提示。写后按示范来源回查重合、数字和引文。未接入授权全文时使用公开统计和自拟示例。

[原句示范与操作说明](references/voice.md) · [篇间语言分布](corpus/voice.csv) · [跨篇短搭配](corpus/usage.csv)

合格的 13,246 段共定位 36,918 句。27,674 句通过示范初筛，仍需结合语境取舍。11,517 组搭配在至少两篇论文中出现，公开版从中选取 38 组供查阅。统计对每篇论文赋相同权重，避免篇幅长的论文主导参照。

```bash
python scripts/generate.py voice --intent 条件比较 --q1 --text
python scripts/generate.py compose local/card.json --question "两组数据有何差别" --intent 条件比较
```


主套件负责起草和定稿。各角色只指出职责内、有原文位置的疑点。明确的事实问题先处理，语体偏好靠后。文献综述不规定转折次数，正文无需逐项加标题。原句自然准确时保留。

[主笔与审读分工](references/cooperation.md) · [从事实卡到成稿](references/generation.md) · [本地增强与对照测试](references/evaluation.md) · [句法检索](corpus/syntax.csv)

13,246 个合格候选段增加了六类依存句法线索。可把意图、分区和句法条件合用，先读原句再决定如何写。机器分析可能误判，段落命中只说明其中出现过该结构。下例检索 Q1 论文中讲试验复现、可能含并列谓语的段落。

```bash
python -X utf8 scripts/public_corpus.py --intent 试验复现 --syntax 并列谓语 --ci Q1
```

本次[写作对照与适用范围](references/evaluation.md#本次版本对照)记录了保留旧稿的情况和新增文字偏多的问题。

## 写前选样，写后比读

[三个内置模块的用法与跨专业示例](references/prose_calibration.md) · [12 类语体线索](corpus/calibration.csv) · [可选反防御性写作](optional/anti-defensive-writing/SKILL.md)

先按章节功能查看原段中的主语、动作和条件。写后复查修饰语、段落收束及跨章节重复，区分必要的术语复现和缺少新信息的重复。自动审查提供原文位置与比读建议，修改仍需结合具体研究。

公开索引覆盖 298 篇论文中的 13,246 个候选段。写作时有授权全文可用本地比读命令。普通聊天工具可附上单文件指南，无需安装其他工具。

## 连续论述与提纲式写作

[用跨专业示例判断何时保留分点](references/continuous_prose.md) · [同节连读索引](corpus/discourse.csv) · [自动复核](#改稿前后如何复检)

把研究现状写成“以下三方面”后逐项加小标题，容易把同一组证据拆散。新版先判断这些内容能否在自然段里接续，再决定是否保留编号。试验步骤、独立结论和模板规定的条目可以保留。九类线索可定位 298 篇论文中的 7,299 个中心段，支持按同一节连读前后文。

## 句段精修与证据复核

[跨专业改写示例与判断依据](references/prose_revision.md) · [改稿前后如何复检](#改稿前后如何复检)

例如“在独立测试集上的误差为 8%，在训练集上进一步降至 5%”容易让人理解为性能改善。若两组数据的用途不同，可写成“独立测试集和训练集上的误差分别为 8% 和 5%”。这里保留了两个数值，去掉了证据尚不能支持的判断。

## 推荐提示词

### 1. 通用写作与精修

```text
使用 zh-thesis-writing-suite 4.0 和我有权使用的语料库，完成[专业、章节和任务]。改动深度为[轻度润色／学术精修／深度重写／独立写作]。研究依据为[材料]，须遵守[模板要求]。

由主套件执笔。先核实研究对象、量值、单位、条件、引文、否定和完成状态。区分观测与解释。列明读者到这里已经知道什么，这一段还需交代什么，仅供内部选句。

按段落用途到全文库检索，优先读取不同论文中语义关系相近的完整原句和上下文。选取最贴切的少量原句作为起草时的语言示范。看哪个量作主语，动词带什么对象，限定语放在哪里，前后句怎样承接。结合跨篇搭配与同类章节的句法分布，用本专业术语和我的事实重新组织句子。遇到条件、口径或证据强度不同，舍弃不适用的写法。若只有公开库，使用汇总和自拟对照，说明没有读到期刊原句。

准确自然的原句可以保留。按证据决定是否转折、分段和总结。连续论述不拆成题头加编号的提纲，独立步骤、平行比较和规定编号照留。不要追求固定句长或刻意求新。

成稿后撤去示例，逐句回查我的资料，核实是否误带示例中的数字、引文、对象、因果或连续表述。再与同类原句比读，删去无信息增量的解释。各子技能只报疑点，由主套件取舍。先交可入稿正文，另列实际参照的篇段、借鉴的表达和需核实之处。
```

### 2. 只审读，保留原稿

```text
使用 zh-thesis-writing-suite 4.0，只审读，不改稿。对照[原始依据]与[草稿]，核对事实归属、术语、引文和结论范围。再看是否把连续论述拆成提纲，是否重复解释同一个判断，是否把具体动作写成抽象评价。指出能唯一定位的原文、问题、依据和可能影响。保留合理的专业重复和并列。有疑问时说明还缺什么证据。没有实质问题时无需凑数。
```

### 3. 本地全文与 ChatGPT 可选设置

在提示词 1 后按需追加以下内容。普通聊天环境请附单文件指南和自己的材料。仅有公开索引时无法阅读期刊原文。

```text
从本地 300 篇论文的全文库检索，Q1 优先，Q2 从合格样本中择优。Q3、Q4、待核和禁用段仅作查阅。检索不局限于精选或高亮。按章节功能与写作意图比较不同来源，结合句法线索回读上下文。若无合适样本，沿用本专业术语与原稿自然表达。列明实际读过的篇段，区分检索覆盖与通读范围。
```

ChatGPT 写作时推荐显式开启下列选项，默认关闭。

```text
本次开启套件版 anti-defensive-writing，仅审查无依据的自贬、辩解和拔高。保留不利结果、适用条件和真实局限。由主套件决定是否改动。
```

### 4. 同领域深度模仿

```text
使用 zh-thesis-writing-suite 4.0。任务是[专业与章节]，我的事实和证据是[材料]。先查看领域覆盖，再把检索限于[领域]，需要时加子题[术语]。按段内要说清的问题，分别找不同论文的真实原句，连读前后文。比较作者把哪个量放在句首，动词支配什么对象，条件管到哪里，下一句怎样接续。保留我稿中的专业名称，选贴切的搭配重新写。范文没有证据效力。样本不足时说明缺口，不静默改用邻近领域。
先交付可直接使用的连续正文。只在文后短列实际参考的篇段、采纳或舍弃的表达及仍需核对的事实。核对数值、引文、因果、否定和限定范围，检查重复句架与提纲式分点。若只有公开索引，明确说明未读原句。
```

### 5. 跨领域表达迁移

```text
请用 zh-thesis-writing-suite 4.0 写[领域、章节]，依据仅限[材料]。目标领域是[目标]，从[其他领域，可指定]找承担相同表达任务的原句，对照条件放置、比较顺序、指代承接和判断语气。先用自己的话说明这些句子在比较什么，再放下原句，用我的研究对象和实测量重新组织。不要照换名词，不移入示例中的机理、专用搭配、图号、数值或结论。先写正文，文后说明迁移了哪处表达关系，有什么不能类推。证据不够时保留边界，不用套话补齐。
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

## 主笔与审读分工

| 审读角色 | 在套件内负责 | 不能据此修改 |
|---|---|---|
| researchwrite | 对照来源查事实、遗漏、过度推断 | 真实负向结果、证据强度 |
| sci-introduction | 引言、绪论、研究现状、相关工作或文献综述中检查比较条件 | 不强制国内外分组、缺口句及转折次数 |
| academic-writing-skills-zh-cn | 核对术语、引文和指代 | 不规定每段按问题、原因、方法展开 |
| dissertation-polisher-zh | 检查语域与用户提供的模板 | 不增设编号、章首概述和小结，不为显得正式替换普通动词 |
| humanizer-zh | 标出动作被埋没、同义反复、提纲复述与机械节奏 | 不改术语、数据和必要的平行句，不添加个人口吻 |
| anti-defensive-writing | 可选，指出缺少依据的自我评价 | 不淡化失败、局限和代价 |
| paper-review-zh-cn | 可选，提出需回查的证据疑问 | 不代写新结论或执行改稿 |

## 支持的三种工作模式

- **模式 A（新写 / 通篇大改）**：证据锁定 → 架构确认 → 主套件成文 → 审计与复核 → 安全导出规范 Word → 可选终审。
- **模式 B（Word 批注修订 + 同类拉网）**：提取 `.docx` 批注与锚点段落，修订批注并排查全文同类问题，按语境处理。
- **模式 C（纯学术语体精修）**：保留原结构、参考文献编号与已嵌入高清插图，专治口水话、工程汇报腔与 AI 腔。

---

## 安装方法

### 1. 安装本套件

将本仓库克隆至全局技能目录（以 `~/.agents/skills/` 为例，Antigravity / Codex 均自动发现）：

```bash
git clone https://github.com/LD-592114824/zh-thesis-writing-suite.git ~/.agents/skills/zh-thesis-writing-suite
```

### 2. 可选的独立工具

套件已内置角色边界。以下工具可按需另装，无需把所有写作指令一并交给模型。
- `researchwrite`
- `sci-introduction`（[stephenlzc/sci-introduction](https://github.com/stephenlzc/sci-introduction)）
- `academic-writing-skills-zh-cn` & `paper-review-zh-cn`（[WenyuChiou/academic-writing-skills](https://github.com/WenyuChiou/academic-writing-skills)）
- `dissertation-polisher-zh`（[ChipsAhoyM/dissertation-polisher-zh](https://github.com/ChipsAhoyM/dissertation-polisher-zh)）
- `humanizer-zh`

[anti-defensive-writing 套件版](optional/anti-defensive-writing/SKILL.md) 已随仓库提供。默认关闭，推荐 ChatGPT 写作时显式开启。在套件内只使用随附版本。套件版明确要求保留关键负向结果、验证范围和必要对照，原有五个核心技能独立可用。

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
