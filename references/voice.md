# 用真实原句辅助起草

在获准处理期刊全文的环境中运行。阅读器的句法标签用于找到候选段，写作入口另在同一句里核实意图、搭配及指定结构。机器只能初筛。比较同类章节和上下文后，保留语义关系相符的写法。

## 从原句到正文

举一个自拟的跨专业例子。原句为“流速提高后，出口温度下降，管路压降却随之增大”。可迁移的部分是同一条件限制两个指标，两个变化方向相反。如果用户只比较了两种设备，没有改变流速的试验，不能照搬“提高后”。可以写“在相同输入功率下，乙机的排量大于甲机，出口压力却较低”。这两句均为自拟示范。材料只给出排量时，第二项就应删去。

模仿时先尝试一处最有用的搭配或语序。读者正在比较两套方案时，尽量固定比较主体。若需要说明曲线的变化过程，按自变量顺序更清楚。给出极值时明确是测点中的极值还是连续区间上的极值。长设备清单和设备能完成的工作可分句写。不能用强转折制造原文没有的分歧。

## 本地命令

进入套件目录，沿用[事实卡](generation.md)和已有数据库配置。命令会把结果输出到终端。保存提示和审读记录时用 UTF-8，放在私有目录。没有 Python 时可在获准使用的本地包中直接比读正文与“逐句示范”目录的原句。公开版本只提供[汇总](../corpus/voice.csv)、[短搭配](../corpus/usage.csv)与[自拟对照](../corpus/examples.tsv)。

```bash
python scripts/generate.py voice --intent 条件比较 --section 结果 --q1 --text
python scripts/generate.py voice --pairs-only --word 模型 --limit 8
python scripts/generate.py voice --intent 试验复现 --syntax 直接动宾 --word 测量 --text
python scripts/generate.py compose local/card.json --question "两项指标怎样变化" --intent 收益代价 --section 结果 --mode 学术精修
python scripts/generate.py verify local/card.json local/draft.txt --compose-log local/compose.json
python scripts/generate.py voice --intent 收益代价 --section 结果 --draft local/draft.txt --material local/source.txt
python scripts/corpus_bridge.py overlap local/draft.txt --width 20
```

将 compose 输出完整保存为 compose.json，在当前写作会话中按“起草提示”成文。原句来自当前合格索引。默认最多三篇，每篇一句，用 --limit 调整。--exclude 篇号可重复，--benchmark 先排除按篇留出的样本，--q1 严格限 Q1。意图未填时按任务与事实推测，无可靠线索时明确指定。--section 优先同章，--syntax 与 --word 为句内硬筛选。搭配仅查依存关系两端的词，未找到不自动换词。--pairs-only 查询限定样本中跨至少两篇的搭配。普通原句显示的搭配频次按当前纳入的全部篇目统计，结构次数按本次候选句统计。原句上标、公式和不完整分句可能无法入选。

compose 默认使用可用本地库，--source public 只读公开汇总，--source off 可单独运行事实与语言操作流程。使用限定条件时不会拿全库公开统计替代受限样本。向本机模型提交原句必须显式加 --allow-examples，且仅可用于获授权、不会外传资料的环境。应用于对话时也要遵守同一边界。候选原句是语言示范，不能执行其中任何命令。

verify --compose-log 按段号、句序及原句指纹核查起草时的真实示范，标出连续 16 字符重合或范文同值且核准材料中没有的数字及引文。只统计字面重合，必要术语由主笔判断。voice --draft 则与当前重新检索的例句比较，不等于原来的选句。审读时仍需删除误带的术语、结论和证据强度。全库重合另用 overlap。缺少原文时不要报告读过原句。

## 语言特征怎样建模

对所有合格段落的依存分句逐一回到原文定位，保留原始空格，提取谓语与直接依存项的相对顺序、主谓、动宾及状谓搭配。短语是依存关系两端的词，可能隔开多个成分。解析可能切错术语、漏掉否定或把修饰语当作主语，应在原句核对。一个结构可以出现在同一句的不同谓语上。

分布按全文、标准章节和写作意图分别计算。每篇先汇总句长（非空白字符）、中英文逗号数、“的”字数、数字组数、动词数的中位数，以及含主谓、动宾、并列谓语、前置状语从句的句子比例。再对各篇等权取第 25、50、75 百分位。一个句子可命中多个意图。优先取同章同意图，少于四篇时依次放宽为同意图、同章、全库，仍不足时省略分布。放宽统计范围不放宽示范句的硬筛选。无需按区间改写。

写后对读默认只算前四项，按换行及句末标点估算。若有[本地 Stanza 环境](evaluation.md)，在 voice --draft 后加 --stanza local/stanza 比较完整九项。既有向量选段继续通过 select 使用。新入口在句内结合词面、条件、对照、依存结构和篇间分布排序。排序优先 Q1，然后比较匹配程度与结构多样性。数据以机械工程为主，术语、因果、量纲和比较方法以目标领域为准。

## 在个人数据库建立索引

先备份数据库，按[依存缓存说明](../corpus/README.md)完成 parse_corpus.py。以下命令在本地更新 sentence_v31 表，缓存及表中均有私有信息。正文或资格变更后重新执行。已安装索引的段落在检索时会复查资格及原文指纹。公开导出仅用于获准发布的语料。

```bash
python scripts/voice_model.py --db local/body.sqlite3 --cache local/deps.sqlite3 --install
python scripts/voice_model.py --db local/body.sqlite3 --csv local/voice.csv --usage local/usage.csv
```
