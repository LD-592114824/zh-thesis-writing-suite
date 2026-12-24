"""Transparent style cues, with same-section reference samples and no AI score."""
import csv
from pathlib import Path
import re
from collections import Counter, defaultdict
from statistics import median

if __package__:
    from . import natural_chinese_prose as zh, discourse
else:
    import natural_chinese_prose as zh
    import discourse

TIPS = {
    "动词使用":"看谓语如何交代操作及对象。动作词也可能用作术语。",
    "名词化程度":"找出以名词出现的动作，比较还原为谓语后是否更清楚。",
    "定语层次":"检查长修饰语的中心词及限定范围，保留规范名称。",
    "主语延续":"看相邻句如何用相同起笔或指代承接对象，核对主语是否改变。",
    "虚词使用":"观察为、由、将、则等词的位置和作用，勿照搬词频。",
    "句子节奏":"长短句相邻时，哪些条件和判断必须放在一起？",
    "句间衔接":"核对转折、递进或因果是否确有依据。",
    "段落起笔":"首句如何交代条件、研究目的或观察对象？",
    "段落收束":"末句怎样归纳发现、限制解释或提出待解问题？",
    "评价性措辞":"评价强度是否有量化比较或试验条件支持？",
    "专业术语复现":"比较跨句重复的四字片段，区分必要术语和重复铺垫。",
    "研究结果表达":"连读数值、单位、比较对象、差异方向和适用范围。"
}
PATH = Path(__file__).resolve().parents[1]/"corpus"/"calibration.csv"
FIELDS = ["段号","篇号","标准章节","CI最高分区","语体线索","句长中位数"]
OPEN = re.compile(r"^(?:为|在|当|考虑|针对|对于|基于|根据|由|采用|随着|利用|如果|若)")
END = re.compile(r"可见|表明|说明|综上|据此|由此|因此|可知|可以看出|有待|尚需|尚未|仍需|可能|可用于|提供|意味着")
FOLLOW = re.compile(r"^(?:其|该|此|上述|这种|这一|这些|前者|后者|两者|二者)")
SECTIONS = [
    ("参考文献|目录|计划|预期|可行性|工作条件|创新点|研究内容|任务分工|预算|进度|成果形式",""),
    ("引言|绪论|背景|研究意义|研究现状|综述|相关工作|文献回顾","引言与研究现状"),
    ("结论|展望|总结","结论与展望"),
    ("机理|局限","机理与局限"),
    ("结果|讨论|对比分析|性能分析","结果与讨论"),
    ("仿真设置|数据处理|数据预处理","数据处理与仿真设置"),
    ("算法设计|参数辨识","算法设计与参数辨识"),
    ("实验|试验|测试方法|测试系统","试验系统与方法"),
    ("理论|数学模型","理论与数学模型")]


def features(text):
    parts = zh.sentences(text.strip())
    if not parts:
        return [],0
    lens = [zh.size(s) for s in parts]
    flags = [
        zh.ACTION.search(text),
        zh.NOUN.search(text),
        any(zh.dense(c) for c in zh.CLAUSE.findall(text)),
        any(FOLLOW.search(b) or (a[:3]==b[:3] and len(a)>=3) for a,b in zip(parts,parts[1:])),
        len(zh.FUNCTION.findall(text))>=2,
        len(parts)>=2 and max(lens)-min(lens)>=15,
        any(zh.LINK.search(s) for s in parts[1:]),
        OPEN.search(parts[0]),
        END.search(parts[-1]),
        zh.EVAL.search(text),
        zh.recurrence(parts)>0,
        re.search(r"\d",text) and zh.RESULT.search(text)]
    return [key for key,flag in zip(TIPS,flags) if flag],median(lens)


def record(r):
    tags, length = features(r["raw"])
    return dict(zip(FIELDS,[r["id"],r["paper"],r["standard"],r["ci"],"|".join(tags),length]))


def public():
    with PATH.open(encoding="utf-8-sig",newline="") as stream:
        return list(csv.DictReader(stream))


def summary(rows):
    if not rows:
        return {"段数":0}
    counts = Counter(t for r in rows for t in r["语体线索"].split("|") if t)
    lens = [float(r["句长中位数"]) for r in rows if float(r["句长中位数"])>0]
    return {"段数":len(rows),"各段句长中位数的中位数":median(lens) if lens else None,
            "线索段数":{name:counts[name] for name in TIPS}}


def compare(drafts, refs):
    sample = []
    for t in drafts:
        tags,length = features(t)
        if length:
            sample.append({"语体线索":"|".join(tags),"句长中位数":length})
    result = {"参考篇数":len({r["篇号"] for r in refs}),"参考":summary(refs)}
    if sample:
        result["稿件"] = summary(sample)
    if not sample or not refs:
        return result
    if len(sample)<3 or result["参考篇数"]<3 or len(refs)<10:
        result["说明"]="样本较少，仅展示观察值，不排序差异。"
        return result
    rates = {}
    for k in TIPS:
        def rate(side):
            return result[side]["线索段数"][k]/result[side]["段数"]
        rates[k] = round(100*(rate("稿件")-rate("参考")),1)
    result["优先对照"] = [
        {"线索":k,"稿件减参考（百分点）":rates[k],"复核":TIPS[k]}
        for k in sorted(rates,key=lambda k:-abs(rates[k]))[:3] if rates[k]]
    return result


def calibrate(blocks):
    if not PATH.is_file():
        return {"说明":"缺少公开语体索引，略过统计对照。"}
    draft,ref = defaultdict(list),defaultdict(list)
    for _,section,s in blocks:
        target = next((key for pattern,key in SECTIONS if re.search(pattern,section)), "")
        if target:
            draft[target].append(s)
    if not draft:
        return {"说明":"未匹配可比章节。可用 --section 指定片段所属章节，或手工比读。"}
    for r in public():
        ref[r["标准章节"]].append(r)
    return {"依据":"公开候选段的表达特征。按章节功能粗匹配，不含原文。差值只用于选择比读位置，不是目标或评分。",
            "章节":{k:compare(v,ref[k]) for k,v in draft.items()}}


def reference(rows,args,draft):
    pool, choices = [], []
    lookup = {r["id"]:r for r in rows}
    for r,_,window in discourse.index(rows):
        if r["blocked"] or (args.q1 and r["ci"]!="Q1"):
            continue
        if args.section not in r["standard"] and args.section not in r["section"]:
            continue
        rec = record(r)
        pool.append(rec)
        if args.style and args.style not in rec["语体线索"].split("|"):
            continue
        choices.append((r,rec,window))
    result = compare(draft,pool)
    result["说明范围"]="统计以所选章节全部合格段为基准。语体选项只筛选阅读示例。"
    result["命中段数"]=len(choices)
    if args.style:
        result["比读问题"]=TIPS[args.style]
    found,seen = [],set()
    for r,rec,window in sorted(choices,key=lambda x:(x[0]["ci"],-len(x[2]),x[0]["id"])):
        if r["paper"] in seen:
            continue
        seen.add(r["paper"])
        item = {**rec,"原节":r["section"],"连读段号":window}
        if args.text:
            item["原段"]=[lookup[k]["raw"] for k in window]
        found.append(item)
        if len(found)>=args.limit:
            break
    result["本地原段" if args.text else "仅定位"]=found
    return result
