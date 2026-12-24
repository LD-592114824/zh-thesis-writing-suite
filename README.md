# 中文工科学位论文写作套件

[推荐提示词](#推荐提示词) · [公开语料库](corpus/README.md) · [100 篇论文索引](corpus/papers.csv) · [接入本地全文](corpus/README.md#接入自己有权使用的全文) · [安装方法](#安装方法)

面向中文工科论文、开题报告和文献综述。套件把证据核对、中文表达精修、引文检查和 Word 导出串在一起。你可以只改一句，也可以处理一个章节。

**公开版开箱可用。** 仓库提供 100 篇论文的来源索引、4,934 段的语言特征、24 类用法和 [24 组自拟改写对照](corpus/examples.tsv)。期刊样本以机械工程为主，表达方法可跨专业参考。期刊原文和个人数据库未随仓库发布。接入已有授权的本地全文后，可连续阅读整篇的合格段落，包括没有高亮的内容。

> **示例 · 材料工程**<br>
> 原句　随着烧结温度的不断升高，试样的孔隙率整体呈现出逐步下降的变化趋势。<br>
> 修改　试样的孔隙率随烧结温度升高而逐渐降低。<br>
> 让“孔隙率”直接作主语，删去重复的趋势描述，保留“逐渐”所表达的变化过程。

## 句段精修与证据复核

[跨专业改写示例与判断依据](references/prose_revision.md) · [改稿前后如何复检](#改稿前后如何复检)

例如“在独立测试集上的误差为 8%，在训练集上进一步降至 5%”容易让人理解为性能改善。若两组数据的用途不同，可写成“独立测试集和训练集上的误差分别为 8% 和 5%”。这里保留了两个数值，去掉了证据尚不能支持的判断。

## 推荐提示词

复制下列任一段，将方括号替换为自己的材料。使用普通聊天工具时，可以附上 [单文件表达指南](corpus/guide.md)。能读取仓库的 AI 可直接调用 `zh-thesis-writing-suite`。

### 1. 按优质中文期刊的表达习惯精修

```text
使用 zh-thesis-writing-suite 和配套中文工科表达语料库，精修下文。
先读相邻段落，判断主语、动词和指代是否清楚。参考同类章节的用词搭配、
虚词位置、长短句安排和上下句衔接，减少空泛评价、重复铺垫与机械排比。
能直接陈述观察结果时，让研究对象或具体指标作主语。原句准确自然时保留。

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
先核对比较对象、试验条件、指标定义和量纲，列出材料能支持的判断。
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
Q3、Q4、低置信及评测材料仅供查阅。比较不同作者的句法和语气，再用我的事实独立成文。
写完后复核术语、数据、因果语气和措辞重合。正文外列出实际读过的篇号和段号，
将原文阅读、统计扫描和自拟示例分开说明。没有全文访问权限时改用公开资料。
不要将原文、数据库或私有文稿发送给外部服务。

任务和材料：[填写]
```

如需逐篇研读，可追加“按阅读计划分批读完全部合格正文，记录已读段号和可迁移的表达特点。未完成时给出下一批编号。” 一次生成阅读计划不代表模型已读完全部论文。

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

## 改稿前后如何复检

```bash
python -X utf8 scripts/corpus_bridge.py lint after.md --before before.md
python -X utf8 scripts/thesis_audit.py audit-md --md after.md --output report.json
python -X utf8 scripts/thesis_audit.py audit-docx --docx after.docx --output word-report.json
```

第一条比较正文的数值与部分单位、统计词、变化方向、否定、语气和引文标记。数值或引文数量相同、顺序变化时也会提示。没有原稿时省略 `--before before.md`。程序只检查表面差异，仍需核对哪些数值属于哪些对象，以及表格、公式、单位换算与引文所支持的主张。

后两条都在 JSON 的 `editorial_review` 中给出句段建议，供逐项判断。长句、连续短句或连接词不直接决定优劣。技术语境下的“节点”“需求”“进行了”等不再单独阻断。明确的格式错误及 `--custom-ban` 仍可阻断。若需沿用旧版禁词检查，在任一审计命令末尾加 `--strict-style`。原有脚本现在需与同目录的 `prose_review.py` 一起使用。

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
