# 表达分层、本地运行与质量评测

## 选样口径

先使用 corpus_bridge 的既有选用规则。Q1 优先，Q2 须按来源与用途择优，Q3、Q4、未核实、评测专用和淘汰材料只读。公开数据按段号关联，不能以公开标签替代本机权限。句段窗口要求同篇、同节、同标准章节、双向相邻、逐段合格。索引覆盖没有黄色标注的正文。

prose_quality_corpus 记录八项可解释的代理特征。句段完整看标点和抽取残留，凝练看句长与重复，动作看已知谓词，修饰看长定语，具体信息看定量或多因素比较，衔接看承接线索，语气看评价与证据是否共现，可迁移看上下文与是否为公式引导。每项 0 或 1，不代表人工评分。术语复现、公式、短句和特殊学科写法都可能影响匹配。满足基本完整与上下文等条件后，在各分组内先取约 6% 核心候选，再取约 19% 优先候选，每篇分别至多 5 和 14 段。不足时留空。其余合格段照常检索。选用时还要判断该段是否写得自然准确。

writing_intent_retrieval 将 24 类旧线索映射为 15 种读者问题。向量、词面、章节、意图、表达特征及期刊分区共同排序，抑制近重复，每篇至多一个中心段。自动线索可能把普通转折误判为收益与代价。要确认基准、两项变化及方向，再决定是否使用。科研写作不限于这些意图或表达操作。

## 可选环境

通用命令仅用 Python 3.10+ 标准库。增强版可在单独的 Python 3.12 虚拟环境安装以下组合。模型请自行核对使用许可，勿将权重、向量和个人数据提交仓库。

```bash
python -m pip install "numpy>=2,<3" onnxruntime tokenizers==0.22.2 stanza==1.12.0 torch==2.9.1 transformers==4.57.3
python scripts/generate.py --db local/body.sqlite3 index --model-dir local/bge --vectors local/vectors.npz --csv local/features.csv
python scripts/generate.py --db local/body.sqlite3 select 收益代价 --query "同一基准下的改善和代价" --model-dir local/bge --vectors local/vectors.npz --benchmark --text
python scripts/chinese_syntax_analysis.py local/draft.txt --model local/stanza
```

向量示例使用 [BGE 中文小模型的 ONNX 转换](https://huggingface.co/Xenova/bge-small-zh-v1.5)。将 tokenizer.json 与 onnx/model_quantized.onnx 放在同一 bge 目录。使用首词元向量、归一化与余弦相似度，长段只编码前 512 个词元，词面仍读整段。更换模型、增加或修改合格原文须重建。查询时重查资格与文本摘要，撤回的段落不会因缓存被召回。语义相似不证明参考段适用。

句法示例使用 [Stanza 简体中文资源](https://huggingface.co/stanfordnlp/stanza-zh-hans/tree/v1.12.0/models)。按 Stanza 1.12.0 的资源目录准备 resources.json 和 zh-hans 子目录，分词用 gsdsimp，词性、词形与依存分析用 gsdsimp_nocharlm，预训练词向量用 fasttext157。离线加载。对照原句检查主语、谓词、修饰语中心、介词附着和依存距离。长距离不等于错误，公式、特殊符号与专业复合词可能切错。不要用解析结果自动拆分术语。

## 改稿对

```bash
python scripts/revision_pair_corpus.py local/pairs.db --seed
python scripts/revision_pair_corpus.py local/pairs.db --add local/pair.json
python scripts/revision_pair_corpus.py local/pairs.db --approved 条件比较
python scripts/revision_pair_corpus.py local/pairs.db --revoke 记录编号
```

记录须含来源、类型、意图、原稿、改稿、理由。类型取作者、导师、机器或自拟。仅有可靠的人工改稿来源、明确许可及确认依据才可设置“人工原改”和“许可模仿”为 true。脚本校验声明，无法证明声明真伪。禁止将 AI 自改稿冒充导师修订。相同前后文组合不得重复录入。撤回后记录保留并停止选用。seed 只导入自拟例句，不自动批准。使用 select 时可加 `--pairs local/pairs.db --text`。基准模式完全停用改稿对。

## 180 项评测

[测试场景](../corpus/scenarios.tsv) 全为自拟。20 个工程场景按 10 种任务交叉组合，180 项并非 180 个独立实验。涉及文献的编号只是合成占位符。覆盖中文句法重构 30、名词化改写 20、背景意义 15、文献综述 15、试验方法 20、数据图表 20、机理解释 15、结论创新点 15、冗余压缩 20、跨章一致性 10。语料按论文编号哈希固定留出约一成，彼此相邻的段落不会跨组。普通检索仍可访问所有合格段落。做真实论文留出测试时必须开启 --benchmark 并用 --exclude 显式排除目标论文。合成题并不评估对留出论文的预测精度。

```bash
python scripts/writing_benchmark.py tasks
python scripts/run_benchmark.py --out local/run1 --baseline local/old/SKILL.md --port 19137 --model local --model-dir local/bge --vectors local/vectors.npz --db local/body.sqlite3
python scripts/writing_benchmark.py score --folder local/run1/blind
```

运行前准备好 5805639 版本的 SKILL.md，以及只在本机处理输入、已关闭思考文本输出的兼容服务。仅使用已有权限允许提供原段的服务。程序先通过原段选取表达操作，按意图复用观察。每次运行用新目录，更换模型或种子不复用缓存。断点续跑要求提示摘要相同。脚本每题分别生成 A 基础提示，B 旧版 Step 3 精修指令，C 新版事实与生成指令，D 加例文比读，E 在 D 后新请求审读，F 在 D 后新请求审读并叠加反防御性写作原则。F 仅在专项测试中激活，普通写作默认关闭。B 与 F 为指令消融，不代表完整外部技能执行。3.0 中 E 与 F 先输出受限问题数组，再由主笔处理有效意见。无有效意见沿用 D。格式不合法则报告错误。默认同一模型、不同请求。C 至 F 使用预制事实，不能据此断言自动抽取质量。

可用其他模型产生的同格式输出单独建组。使用 `python scripts/writing_benchmark.py blind --outputs local/outputs.json --folder local/blind2` 随机匿名化。输入格式为 `{"T01-01":{"A":"实际输出一","B":"实际输出二"}}`。不要把解码表 key.json 交给评分人。只把 ratings.csv 交给获授权的评阅者，按 1 至 5 分评事实、自然度、动词与句法、信息密度、连贯性、语气与边界。5 表示无需修改，3 表示有实质问题但可修正，1 表示不可采纳。优先判定事实准确，再比较其余维度。缺失评分不作胜负判断。多名评者分开保存。不要把自动审查项减少称为用户偏好或 AI 检测通过。

## 本次版本对照

3.1 使用同一助手完成 8 组新题并复测 8 组此前的写作样本。新版每题比读开发组 Q1 原句两处，再自行写作。新题的 3.0 基线在升级前写成，另八组使用上次实际的 3.0 试写。新版更合适 7 组，相当 5 组，旧版更合适 4 组。旧稿更好的例子涉及趋势的叙述次序、转折强度、样品分组与设备清单。两版均由写作者自评，未独立盲评，也未隔离单项功能的效果。原有 run_benchmark.py 用于旧式表达代码消融，不代表本次真实原句路径。

## 3.0 试写记录

同一助手在同一上下文中，先按 v2.0.1 写作，再按 3.0 候选稿写作。材料包括开题报告中的 8 处和自拟的 6 组其他工科任务。由写作者对照事实归属、谓语选择、语句衔接、重复解释和论断范围自行选稿。没有使用独立评分者或外部生成模型。

14 组中，新稿较合适 8 组，差别不大 4 组，旧稿较合适 2 组。两组原稿直接保留。开题报告的 8 处新稿都更长，其中研究动因和分类判据两处旧稿更紧凑。测试后补充了并读稿件、核实新增解释是否必要的提示。分数对应补充前的试写，尚未单独验证该提示的效果。

这些结果只用于检查工作流。不能据此推断其他模型或所有学科的表现，也不能当作 AI 生成概率或独立盲评。私人材料和两版试写不随仓库发布。

## 4.0 领域检索回归

同一助手按 8 张自拟事实卡试写 32 个短段。比较 3.1 与 4.0 各自在原 100 篇和扩展 300 篇库上的表现。各组统一采用开发集，4.0 对五题限定同域，三题排除本领域并按需指定来源。按每题前两句复读，4.0 的小库有四题无合格示范，大库八题均有结果。扩库后十个同域来源位和六个跨域来源位都符合设定。这里检验的是领域筛选，不能把来源达标率当作写作质量。

结果段中，把同一条件下的两项读数相邻放置，有助于避免读者在多个“分别”间回找对应项。旧版在熟悉的工科材料上也能写出自然的段落。扩大来源后仍有重复交代条件、领域相同但实验步骤不匹配的情况。试写和评读由同一助手完成，未做独立盲评，不据此推断全专业效果或 AI 检测概率。没有公开文献原句或私人文稿。
