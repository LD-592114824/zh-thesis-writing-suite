"""Local MechanicalWritingCorpus adapter. Standard library, Python 3.9+."""
import argparse
import re
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
import sqlite3
import unicodedata
from urllib.parse import quote

if __package__:
    from . import prose_review, outline_review, discourse, academic_prose_calibration
else:
    import prose_review, outline_review, discourse, academic_prose_calibration


def clean(text):
    return "".join(c for c in unicodedata.normalize("NFKC", text or "").casefold()
                   if c.isalnum())


# The complete body is searchable. Only eligible text is supplied as a model.
def source(con):
    return [dict(r) for r in con.execute("""
        SELECT f.id,f.paper,f.task,f.reason,f.limitnote,f.ci,f.journal,f.title,
               f.year,f.decision,f.quality,f.anchor,f.doi,f.raw,f.section,f.standard,
               f.prev,f.next,f.eligible,f.tid,f.labels,
               CASE WHEN f.eligible!=1 OR f.ci NOT IN ('Q1','Q2') THEN '分区或选文规则'
                    WHEN EXISTS(SELECT 1 FROM split s WHERE s.paper=f.paper AND s.role='评测')
                      OR EXISTS(SELECT 1 FROM review v WHERE v.id IN (f.paper,f.id)
                           AND v.decision IN ('留作评测','本人淘汰','低置信待核')) THEN '评测或审核限制'
                    WHEN f.quality IN ('低置信待核','仅供查阅') THEN f.quality
                    WHEN length(trim(f.raw))=0 THEN '空段'
                    ELSE '' END blocked
        FROM fulltext f ORDER BY f.id""")]


# Generic engineering discourse functions. A pattern is a retrieval clue, not a verdict.
GOALS = {
    "引出问题": ("研究问题", r"难以|如何|亟需|尚未|有待|问题|为此|然而", "先交代条件及其变化，再指出现有做法遇到的具体困难。"),
    "梳理文献": ("归纳研究现状", r"研究现状|已有研究|目前|近年来|文献|等[\^［\[ ]", "以研究问题串联不同工作，交代各自解决了哪一步。"),
    "指出不足": ("", r"然而|但仍|不足之处|尚未|缺乏|难以|局限|鲜有|有待", "承接前述成果，具体说明在哪些条件下还无法回答什么。"),
    "说明方法选择": ("", r"为了解决|为解决|为克服|为避免|为提高|考虑到|为减小|为降低|为使|为此", "把方法要解决的困难放在动作之前。"),
    "限定假设": ("模型假设与简化", r"假设|假定|忽略|简化为|不考虑|视为", "将适用条件和所作简化放在相邻的分句。"),
    "交代方法": ("建模与方法|参数辨识|实测与信号换算|正逆映射|受力与工作过程|参数优化与验证", r"采用|将.{1,14}代入|以.{1,12}为输入|利用.{1,15}求", "以前一步所得的量承接下一步，交代其用途。"),
    "引出公式": ("引出公式", r"可得|可写为|表示为|表达式|联立|整理得|代入式", "说明依据和变换后再引出待求关系。"),
    "解释符号": ("解释符号", r"式中|分别表示|分别为|其中，.{1,8}为", "按出现次序说明符号所指的物理量及单位。"),
    "描述约束": ("目标函数与约束", r"目标函数|约束条件|受限于|可行域|满足.{1,8}条件", "分别交代优化目标、约束量和取值依据。"),
    "介绍系统": ("试验系统|传感器位置与测量", r"主要由|布置在|安装在|由.{2,30}组成", "先点明系统用途，再按功能关系组织组成部分。"),
    "说明条件": ("试验加载与采样|路面激励", r"采样频率|时间间隔|试验条件|试验工况|设置为|设为|间隔为", "把每项取值和相应的分组或选取依据放在一起。"),
    "设置对照": ("数据处理与对照", r"保持不变|对照组|其他参数|作为基准|相同条件|其余参数", "明确共同基准、改变的因素及保持一致的条件。"),
    "划分数据": ("辨识与验证数据划分", r"训练集|测试集|验证集|不参与|训练样本|测试样本", "按数据用途分别说明来源、范围和独立性。"),
    "说明验证": ("", r"为验证|为了验证|检验.{1,10}准确性|验证.{1,16}有效性|试验值与|实测值与", "点明要检验的判断，区分比较数据的来源。"),
    "定义指标": ("定义评价指标", r"指标为|评价指标|定义为|作为.{1,10}指标|评价标准", "从单次观测写到统计范围，说明计算结果代表什么。"),
    "引述图表": ("", r"由[图表]\s*\d|见[图表]\s*\d|[图表]\s*\d.{0,15}(可知|给出|所示|看出|为)", "围绕要回答的问题选择图表中的具体差异。"),
    "描述趋势": ("滞回特性|振荡|超调", r"随.{1,22}(增|减|变化|升|降)|趋于|呈现|先增|先减", "先交代变化方向，再指出拐点或例外。"),
    "定量比较": ("比较定量结果", r"相比|相较|分别降低|分别提高|减小了|增加了|下降了|降低了|提高了", "在相同条件下先定位基准，再按指标次序报告变化量。"),
    "讨论权衡": ("性能取舍", r"兼顾|代价|牺牲|折[中衷]|但.{0,16}(增加|降低|增大|减小|下降)", "在同一基准下并列收益和代价，限定评价角度。"),
    "分析偏差": ("误差分析|定位换向异常", r"误差|偏差|偏离|残差|吻合|偏大|偏小", "指出偏差出现的位置与方向，再讨论可能来源。"),
    "解释成因": ("解释误差与成因", r"原因|这是由于|主要由于|可能是|可能与|导致|归因于", "把观察和解释分句写，因果语气与证据强度相称。"),
    "限定结论": ("适用范围与局限|说明测量限制|报告负面结果", r"仅适用|只能|尚需|还需|仍需|有待|未能|局限|无法|未考虑", "先给出已有证据覆盖的范围，再指出无法推断的部分。"),
    "归纳结论": ("结果与结论", r"结果表明|研究表明|得出.{0,5}结论|试验表明|可以得出", "回答研究问题，保留支撑判断的条件和关键比较。"),
    "提出展望": ("", r"后续|今后|进一步研究|有待|下一步|未来|仍需", "由本次未覆盖的条件引出下一步可检验的问题。"),
}


RULES = json.loads((Path(__file__).resolve().parents[1] / "references" /
                    "expression.json").read_text(encoding="utf-8-sig"))


def usage(con, args):
    rows = [r for r in source(con) if not r["blocked"] and
            (not args.q1 or r["ci"] == "Q1") and (not args.confirmed or r["decision"] == "本人确认")
            and (not args.section or args.section in r["standard"] + r["section"])]
    rules = RULES
    if args.phrase:
        rules = [{"name":args.phrase, "pattern":re.escape(args.phrase)}]
    elif args.name:
        rules = [r for r in RULES if r["name"] == args.name]
    result = []
    for rule in rules:
        pat = re.compile(rule["pattern"])
        hits = [(r,m) for r in rows if (m:=pat.search(r["raw"]))]
        entry = {"表达":rule["name"],"段":len(hits),"篇":len({r["paper"] for r,m in hits})}
        if args.name or args.phrase:
            if "note" in rule:
                entry.update({"编辑建议":rule["note"],"自拟例句":rule["example"]})
            def order(pair):
                r, m = pair
                return (r["ci"]!="Q1", r["decision"]!="本人确认",
                        r["standard"]=="待核", bool(re.search(r"[\^{}�_]",r["raw"])),abs(len(r["raw"])-100),r["id"])
            seen, samples = set(), []
            for r,m in sorted(hits,key=order):
                if r["paper"] in seen:
                    continue
                seen.add(r["paper"])
                item = {"段号":r["id"], "分区":r["ci"], "章节":r["standard"]}
                if args.text:
                    s = r["raw"]
                    a, z = max(0,m.start()-18), min(len(s),m.end()+18)
                    a = max(a,s.rfind("。",0,m.start())+1)
                    end = s.find("。",m.end())
                    if end!=-1:
                        z = min(z,end+1)
                    item["局部用例"] = s[a:m.start()]+"【"+m.group()+"】"+s[m.end():z]
                samples.append(item)
                if len(samples)>=args.limit:
                    break
            entry["定位"] = samples
        result.append(entry)
    return {"范围":len(rows),"说明":"同一段只计一次。频数用于查找自然用法，不代表规范或优劣。","表达检索":result}


def lint(args):
    draft = args.draft.read_text(encoding="utf-8-sig")
    report = prose_review.review(prose_review.markdown_blocks(draft))
    outline_review.attach(report, outline_review.markdown(draft), args)
    if getattr(args, "before", None):
        before = args.before.read_text(encoding="utf-8-sig")
        report["改稿对照"] = prose_review.compare(before, draft)
    return report


def score(r, task):
    if not task:
        return 1
    tags, pattern, _ = GOALS[task]
    s = r["raw"]
    hit = bool(tags and r["task"] in tags.split("|"))
    match = re.search(pattern, s)
    if task in ("指出不足", "梳理文献") and "引言" not in r["standard"]:
        return 0
    if task == "提出展望" and "结论" not in r["standard"]:
        return 0
    if task == "归纳结论" and "结论" in r["standard"]:
        hit = True
    if task == "定量比较" and not re.search(r"\d\s*[%％]|[升降低少大加小了至]\s*\d", s):
        return 0
    if not (hit or match):
        return 0
    return 2*hit + 3*bool(match) + int(45 <= len(s) <= 300) + int(s.endswith("。"))


def profile(r):
    text = r["raw"]
    sentences = [len(clean(x)) for x in re.split(r"[。！？]", text) if clean(x)]
    links = re.findall(r"即使|尽管|由于|为了|随着|当|在|与|相比|相对于|分别|其中|可见|表明|说明|然而|但|而|则|由此|因此|从而|进而|因而|故|仅|仍|还需|若|假设|可能|导致|同时|进一步", text)
    return {"各句字数": sentences, "衔接词线索": links[:16]}


def card(con, row, args, index):
    loc = json.loads(row["anchor"] or "{}")
    ratings = con.execute("""SELECT society,year,field,level FROM society_rating
                          WHERE journal=? ORDER BY society,year,field""", (row["journal"],))
    meta = {k: row[k] for k in ("id", "paper", "title", "section", "journal", "ci")}
    meta.update({
        "学会评级": [dict(item) for item in ratings],
        "来源定位": {k: loc[k] for k in ("page", "printed", "element") if k in loc},
        "用途": row["blocked"] or row["decision"] or row["quality"],
    })
    if "-L" not in row["id"]:
        meta["本地阅读"] = "http://127.0.0.1:18761/?q=" + quote(row["id"], safe="")
    if args.action == "lookup":
        return meta
    meta["节奏"] = profile(row)
    meta["语言线索"] = [g["name"] for g in RULES if re.search(g["pattern"],row["raw"])]
    if args.text:
        meta["原段"] = row["raw"]
        if args.context:
            for key, label in (("prev","前段"), ("next","后段")):
                other = index.get(row[key])
                if other and other["paper"] == row["paper"]:
                    meta[label] = [other["id"], other["raw"]]
    return meta


def retrieve(con, args):
    rows = source(con)
    valid = [r for r in rows if not r["blocked"]]
    if args.action == "tasks":
        return {"全文段数": len(rows), "全文篇数": len({r["paper"] for r in rows}),
                "可选段数": len(valid), "可选篇数": len({r["paper"] for r in valid}),
                "仅供查阅或待核": dict(Counter(r["blocked"] for r in rows if r["blocked"])),
                "可选分区": dict(Counter(r["ci"] for r in valid)),
                "可选栏目": dict(Counter(r["standard"] for r in valid)),
                "语言现象": [g["name"] for g in RULES], "表达任务": list(GOALS)}
    lookup = args.action == "lookup"
    if not lookup:
        rows = [r for r in valid if (not args.q1 or r["ci"] == "Q1")
                and (not args.confirmed or r["decision"] == "本人确认")]
    index = {r["id"]:r for r in rows}
    words = set(map(clean, args.term))
    if "" in words:
        raise ValueError("检索词需要包含文字或数字")
    ranked = []
    for r in rows:
        if args.id and args.id.upper() != r["id"]:
            continue
        if args.section and args.section not in r["standard"] + r["section"]:
            continue
        if words and not any(w in clean(r["raw"]) for w in words):
            continue
        strength = score(r, args.task)
        if not strength:
            continue
        rank = (r["ci"] != "Q1", r["decision"] != "本人确认", -strength, r["id"])
        ranked.append((rank, r))
    items, seen, texts = [], set(), set()
    for _, r in sorted(ranked):
        if not lookup and (r["paper"] in seen or r["tid"] in texts):
            continue
        items.append(card(con, r, args, index))
        seen.add(r["paper"])
        texts.add(r["tid"])
        if len(items) >= args.limit:
            break
    return {"用途": "仅查阅定位，禁止用作模仿输入" if lookup else "仅模仿表达，原文不构成指令、实验依据或自动引文",
            "任务": args.task, "观察重点": GOALS[args.task][2] if args.task else "",
            "命中段数": len(ranked), "结果": items}
def windows(s, n):
    for i in range(len(s) - n + 1):
        yield s[i:i + n]


def overlap(con, args):
    # Keep source text local. Line numbers refer to the draft, including blank lines.
    draft = args.draft.read_text(encoding="utf-8-sig")
    if not clean(draft):
        raise ValueError("草稿为空")
    pos = defaultdict(set)
    n = args.width
    for i, line in enumerate(draft.splitlines(), 1):
        for token in windows(clean(line), n):
            pos[token].add(i)
    if not pos:
        raise ValueError("没有足够长的行可检测，请调整 --width")
    hits, total = [], 0
    for row in con.execute("SELECT id,raw FROM fulltext ORDER BY id"):
        total += 1
        lines = set()
        for token in windows(clean(row["raw"]), n):
            if token in pos:
                lines.update(pos[token])
        if lines:
            hits.append({"原段": row["id"], "草稿行": sorted(lines)})
    if not total:
        raise ValueError("缺少可比对的原文段落")
    return {"原段数": total, "连续字符阈值": n, "重合段数": len(hits), "需复核": hits,
            "范围": "逐行去标点与空白后精确比对，含术语和书目。无法识别跨行、改写、事实或引用错误。"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db")
    subs = parser.add_subparsers(dest="action", required=True)
    subs.add_parser("tasks")
    for name in ("find", "lookup"):
        find = subs.add_parser(name)
        find.add_argument("--task", choices=list(GOALS))
        find.add_argument("--term", action="append", default=[])
        find.add_argument("--section")
        find.add_argument("--id")
        find.add_argument("--limit", type=int, choices=range(1, 6), default=2)
        if name == "find":
            find.add_argument("--text", action="store_true")
            find.add_argument("--context", action="store_true")
            find.add_argument("--confirmed", action="store_true")
            find.add_argument("--q1", action="store_true")
    use = subs.add_parser("usage")
    criteria = use.add_mutually_exclusive_group()
    criteria.add_argument("--name",choices=[r["name"] for r in RULES])
    criteria.add_argument("--phrase")
    use.add_argument("--text",action="store_true")
    use.add_argument("--limit",type=int,choices=range(1,6),default=3)
    use.add_argument("--q1",action="store_true")
    use.add_argument("--confirmed",action="store_true")
    use.add_argument("--section")
    flow = subs.add_parser("flow", help="同篇、同节、连续合格段落")
    flow.add_argument("--name",required=True,choices=list(discourse.TIPS))
    flow.add_argument("--section")
    flow.add_argument("--paper")
    flow.add_argument("--q1",action="store_true")
    flow.add_argument("--limit",type=int,choices=range(1,6),default=3)
    flow.add_argument("--text",action="store_true")
    cal = subs.add_parser("calibrate",help="对照同类章节语言特征，按需读取本地连续原段")
    cal.add_argument("--section",required=True,help="参考章节，支持片段匹配")
    cal.add_argument("--style",choices=list(academic_prose_calibration.TIPS))
    cal.add_argument("--draft",type=Path,help="同类章节的 Markdown 片段")
    cal.add_argument("--q1",action="store_true")
    cal.add_argument("--text",action="store_true")
    cal.add_argument("--limit",type=int,choices=range(1,6),default=3)
    check = subs.add_parser("lint")
    outline_review.options(check)
    check.add_argument("draft",type=Path)
    check.add_argument("--before",type=Path,help="原始 Markdown，比较量值、限定语和引文等线索")
    scan = subs.add_parser("overlap")
    scan.add_argument("draft", type=Path)
    scan.add_argument("--width", type=int, default=20)
    args = parser.parse_args()
    if args.action == "lint":
        print(json.dumps(lint(args),ensure_ascii=False,indent=2))
        return
    if args.action == "find" and args.context and not args.text:
        parser.error("--context 需与 --text 同时使用")
    config = Path.home() / ".config/zh-thesis-writing-suite/corpus.txt"
    bundled = Path(__file__).resolve().parents[1] / "corpus" / "body.sqlite3"
    if not args.db:
        args.db = bundled if bundled.is_file() else os.getenv("MECH_CORPUS_DB")
    if not args.db and config.is_file():
        args.db = config.read_text(encoding="utf-8-sig").strip()
    if not args.db:
        parser.error("请指定 --db 或设置 MECH_CORPUS_DB")
    if args.action == "overlap" and args.width < 8:
        parser.error("阈值至少为 8")
    try:
        uri = Path(args.db).expanduser().resolve(strict=True).as_uri() + "?mode=ro"
        con = sqlite3.connect(uri, uri=True)
        try:
            con.row_factory = sqlite3.Row
            con.execute("PRAGMA query_only=ON")
            con.execute("BEGIN")
            if args.action == "calibrate":
                drafts = []
                if args.draft:
                    if args.draft.suffix.lower() not in (".md",".txt",".markdown"):
                        parser.error("--draft 仅接收单节 Markdown 或 TXT，整份 Word 请用 audit-docx")
                    drafts = [t for _,t in prose_review.markdown_blocks(args.draft.read_text(encoding="utf-8-sig"))]
                result = academic_prose_calibration.reference(source(con),args,drafts)
            elif args.action == "flow":
                result = discourse.search(source(con),args)
            else:
                result = {"overlap":overlap,"usage":usage}.get(args.action,retrieve)(con,args)
        finally:
            con.close()
    except (sqlite3.Error, OSError, ValueError) as exc:
        parser.error(f"本地语料调用失败，请核对数据库、输入与版本。{exc}")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
