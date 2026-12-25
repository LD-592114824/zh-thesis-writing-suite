"""Find adjacent paragraphs with surface cues. Tags never certify writing quality."""
import re

if __package__:
    from .outline_review import INDEX, STEP
else:
    from outline_review import INDEX, STEP

TIPS = {
    "自然段起笔":"观察首句如何点明对象或条件，后文能否沿用该主语。",
    "段落间承接":"连读前段末句与本段开头，核对共同对象或指代所指。",
    "问题自然引出":"找出条件和已有证据，判断哪一步仍难回答。",
    "连续比较":"核对前后段的比较项、条件和指标是否一致。",
    "多因素论述":"观察变量之间如何并列、转折或分述，不把并列改成因果。",
    "证据递进":"连读证据与后续判断，区分观察、解释与推测。",
    "自然归纳":"看归纳句是否保留前文的适用范围和例外。",
    "合理分点":"对照独立结论或操作顺序，判断编号是否便于引用或复现。",
    "章节组织":"结合原节起始或收束位置，观察同一问题如何展开。"
}
COMPARE = re.compile(r"相比|相较|对比|高于|低于|大于|小于|相近|不同于|优于|相差|分别为")
LINK = re.compile(r"^(?:但|然而|因此|由此|为此|此外|相应地|相比之下|进一步|上述|在此基础|基于此|这[一项种些说明表]|考虑到上述|为解决|由上|对于该)")
LIMIT = re.compile(r"尚未|仍[存在需有]|难以|有待|不足|受限|未能|无法|缺乏|不能|局限")
EVIDENCE = re.compile(r"结果|数据|观测|试验|实验|测量|仿真|图\s*\d|表\s*\d|可见|分析表明|发现")
JUDGMENT = re.compile(r"可知|可以看出|说明|表明|可见|推测|可能|原因|这是由于|因此|进一步|由此|验证|反映")
SUMMARY = re.compile(r"综合(?:以上|上述|分析)|综上|总体(?:上|而言)|总的来看|由此可|由以上|由上述|据此|由此得")
FORMULA = re.compile(r"^(?:式中|其中[，,:：]|上式|符号|注[：:]|[图表]\s*\d+[\s.])")


def common(left, right):
    # A shared sequence at the seam is a lexical clue, not coreference analysis.
    def grams(text):
        return {part[i:i+4] for part in re.findall(r"[\u4e00-\u9fff]{4,}",text)
                for i in range(len(part)-3)}
    return bool(grams(left[-100:]) & grams(right[:80]))


def index(rows):
    lookup = {r["id"]:r for r in rows}
    for r in rows:
        def adjacent(key):
            other = lookup.get(r[key])
            if (other and other["paper"] == r["paper"] and other["section"] == r["section"]
                    and other["standard"] == r["standard"]
                    and other["next" if key=="prev" else "prev"] == r["id"]):
                return other
        left, right = adjacent("prev"), adjacent("next")
        # Never skip a missing or restricted paragraph to fill a window.
        first, last = not left, not right
        if r["blocked"]:
            yield r, [], []
            continue
        if left and left["blocked"]:
            left = None
        if right and right["blocked"]:
            right = None
        window = [p["id"] for p in (left,r,right) if p]
        tags = []
        s = r["raw"].strip()
        before = left["raw"].strip() if left else ""
        after = right["raw"].strip() if right else ""
        if left or right:
            mark = INDEX.match(s)
            if mark:
                if (INDEX.match(before) or INDEX.match(after)) and (
                        re.search("结论|步骤|流程|创新点",r["section"]+r["standard"]) or STEP.match(s[mark.end():])):
                    tags.append("合理分点")
            elif not FORMULA.match(s) and len(re.findall(r"[\u4e00-\u9fff]",s)) >= 16:
                if re.match(r"^(?:为|在|根据|由于|针对|考虑|随着|当|通过|采用|基于|由|为使|利用|对于)", s) or first:
                    tags.append("自然段起笔")
                if before and (LINK.search(s) or common(before,s)):
                    tags.append("段落间承接")
                if LIMIT.search(s) and (before or re.search("但|然而|存在|目前|尽管",s)):
                    tags.append("问题自然引出")
                if before and COMPARE.search(s) and (COMPARE.search(before) or EVIDENCE.search(before)):
                    tags.append("连续比较")
                if re.search("影响|随着|因素|变化|不同|条件下|取决于",s) and re.search("、|以及|分别|同时|而|另一方面",s):
                    tags.append("多因素论述")
                if before and EVIDENCE.search(before) and JUDGMENT.search(s):
                    tags.append("证据递进")
                if before and SUMMARY.search(s):
                    tags.append("自然归纳")
                if (first and right) or (last and left):
                    tags.append("章节组织")
        yield r, tags, window


def search(rows, args):
    lookup = {r["id"]:r for r in rows}
    pool = [(r,t,w) for r,t,w in index(rows) if args.name in t
            and (not args.section or args.section in r["standard"] or args.section in r["section"])
            and (not args.paper or args.paper.casefold()==r["paper"].casefold())
            and (not args.q1 or r["ci"]=="Q1")]
    found, seen = [], set()
    for r, tags, window in sorted(pool,key=lambda x:(x[0]["ci"],-len(x[2]),x[0]["id"])):
        if r["paper"] in seen:
            continue
        seen.add(r["paper"])
        item = {"篇号":r["paper"],"分区":r["ci"],"原节":r["section"],"中心段":r["id"],
                "段号":window,"线索":tags}
        if args.text:
            item["连续原段"] = [lookup[i]["raw"] for i in window]
        found.append(item)
        if len(found)>=args.limit:
            break
    return {"性质":"本地合格原段，标签为自动线索" if args.text else "本地定位，无原文",
            "复核":TIPS[args.name],"匹配段数":len(pool),"结果":found}
