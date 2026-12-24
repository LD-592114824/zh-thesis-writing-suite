"""Retrieve by communicative purpose. Descriptions double as semantic prototypes."""
import math
from collections import Counter
from corpus_bridge import GOALS, clean
import re

INTENTS = {
    "条件比较": ("同一条件下两组数值相差多少，改变条件后差异如何变化", "定量比较 设置对照"),
    "适用范围": ("在已测范围内成立的判断还有哪些限制和例外", "限定结论 限定假设"),
    "方法选择": ("原有方法遇到什么困难，改用另一做法的依据是什么", "说明方法选择 描述约束"),
    "趋势转折": ("随自变量变化，响应先上升后下降，在哪一段趋缓或转向", "描述趋势"),
    "收益代价": ("同一基准下一个指标改善但另一个指标变差", "讨论权衡"),
    "文献分歧": ("不同文献得出哪些相异结论，各自比较的条件是什么", "梳理文献"),
    "机理待证": ("观察到的现象可能由哪些因素引起，何种证据仍不足以区分解释", "解释成因 分析偏差"),
    "研究动因": ("实际对象在何种条件下出现什么尚未解决的问题", "引出问题 指出不足"),
    "试验复现": ("交代对象、处理顺序、取值、采样及计算过程", "说明条件 介绍系统 交代方法"),
    "指标定义": ("统计量的分子、分母、单位和适用对象如何确定", "定义指标 解释符号 引出公式"),
    "验证设计": ("区分用于确定参数与独立验证的数据，说明检验依据", "划分数据 说明验证"),
    "图表解读": ("指出图中哪一段或表中哪项数据支持具体判断", "引述图表"),
    "结论贡献": ("在给定对象和条件下取得的主要发现及其幅度", "归纳结论"),
    "资源可行性": ("已有试验条件能完成哪些工作，哪些条件尚未具备", "介绍系统 指出不足"),
    "后续计划": ("哪一项未解决的问题将通过什么具体方法继续验证", "提出展望"),
}
CUES = {k:(set(tags.split("|"))-{""},re.compile(pat)) for k,(tags,pat,_) in GOALS.items()}


def infer(row):
    goals = {k for k,(tags,p) in CUES.items() if row.get("task") in tags or p.search(row["raw"])}
    return [k for k,(_,targets) in INTENTS.items() if goals.intersection(targets.split())]


def grams(s):
    s = clean(s)
    return Counter(s[i:i+2] for i in range(len(s)-1))


def similarity(a,b):
    return sum(v*b[k] for k,v in a.items()) / max(1, math.sqrt(sum(x*x for x in a.values())*
                                                              sum(x*x for x in b.values())))


def retrieve(records, intent, query="", section="", encoder=None, limit=4, exclude=(), q1=False,
             benchmark=False, syntax=None):
    goal = INTENTS[intent][0]
    vec = encoder.search(goal+" "+query) if encoder else {}
    words = grams(query or goal)
    pool = []
    for x in records:
        r = x["row"]
        if (r["blocked"] or r["paper"] in exclude or (q1 and r["ci"]!="Q1")
                or (benchmark and x["fold"]=="留出")):
            continue
        if syntax and syntax not in x.get("syntax",[]):
            continue
        match = intent in x["intents"]
        if syntax and not match:
            continue
        semantic = vec.get(r["id"],0)
        lexical = similarity(words, x["terms"])
        same = bool(section and section in r["standard"]+r["section"])
        if not (match or lexical or semantic):
            continue
        score = (0.23*match + 0.10*same + 0.28*lexical + 0.55*semantic
                 + 0.12*x["score"] + 0.06*(r["ci"]=="Q1"))
        pool.append((score,x,match,lexical,semantic))
    out, seen, selected = [],set(),[]
    while pool and len(out)<limit:
        def rank(entry):
            diversity = max((similarity(entry[1]["terms"],t) for t in selected),default=0)
            return entry[0] - 0.18*diversity
        score,x,match,lex,sem = max(pool,key=rank)
        r = x["row"]
        seen.add(r["paper"])
        pool = [a for a in pool if a[1]["row"]["paper"] not in seen]
        if any(similarity(x["terms"],t)>.85 for t in selected):
            continue
        selected.append(x["terms"])
        out.append({"段号":r["id"],"篇号":r["paper"],"命中线索":match,"分区":r["ci"],
                    "句法线索":x.get("syntax",[]),"章节":r["section"],"语义":round(sem,4) if encoder else None,
                    "词面":round(lex,4),"分层":x["tier"],"同节段号":x["window"]})
    return out
