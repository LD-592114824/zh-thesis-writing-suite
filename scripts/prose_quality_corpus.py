"""Prioritize examples for reading, never certify quality or override review."""
from collections import Counter
from hashlib import sha256
import csv
import discourse
import academic_prose_calibration as cal
from writing_intent_retrieval import infer, grams, INTENTS

DIMS = ("句段完整","凝练","动作明确","修饰简明","具体信息","衔接","语气有据","可迁移")
TIERS = {"核心候选":"优先比读的自动候选，仍需核对语义和上下文。",
         "优先候选":"自动选样，回读对象与限定后决定是否借鉴。",
         "一般候选":"可检索的全文候选，短句和公式附近也可能有好写法。"}
NOTES = {"意图·"+k:v[0]+"。自动线索，须按原意筛选。" for k,v in INTENTS.items()}
NOTES.update({"选样·"+k:v for k,v in TIERS.items()})


def assess(r,tags,window):
    text = r["raw"].strip()
    style, length = cal.features(text)
    terms = grams(text)
    clean = not any(c in text for c in "�^{}") and text.endswith(("。","！","？"))
    concrete = "研究结果表达" in style or "连续比较" in tags or "证据递进" in tags
    readable = 18<=length<=78
    dimensions = [clean and length>=12, readable and len(terms)>=.72*sum(terms.values()),
                  "动词使用" in style, "定语层次" not in style, concrete or "多因素论述" in tags,
                  "句间衔接" in style or "段落间承接" in tags or "主语延续" in style,
                  "评价性措辞" not in style or concrete,
                  len(window)>1 and not discourse.FORMULA.match(text) and len(terms)>=30]
    return dict(zip(DIMS,map(int,dimensions))),terms


def build(rows):
    items = []
    for r,tags,window in discourse.index(rows):
        blocked = r["blocked"]
        dims,terms = ({},{}) if blocked else assess(r,tags,window)
        fold = "只读" if blocked else ("留出" if int(sha256(r['paper'].encode()).hexdigest(),16)%10==0 else "开发")
        items.append(dict(row=r,window=window,terms=terms,features=dims,score=sum(dims.values())/8,
                          intents=[] if blocked else infer(r),fold=fold,tier="只读" if blocked else "一般候选"))
    # Separate paper-level folds so held-out texts never affect development rankings.
    for fold in ("开发","留出"):
        batch = [x for x in items if x["fold"]==fold]
        ordered = sorted((x for x in batch if x["features"]["句段完整"] and
                          x["features"]["可迁移"] and x["score"]>=.625 and x["intents"]),
                         key=lambda x:(-x["score"],x["row"]["id"]))
        for tier,ratio,cap in [("核心候选",.06,5),("优先候选",.19,14)]:
            counts = Counter()
            for x in ordered:
                if sum(counts.values())>=round(len(batch)*ratio):
                    break
                k = x["row"]["paper"]
                if counts[k]<cap and x["tier"]=="一般候选":
                    x["tier"] = tier
                    counts[k]+=1
    return items


def public(x):
    r = x["row"]
    return {"段号":r["id"],"篇号":r["paper"],"分层":x["tier"],"分组":x["fold"],
            "意图":"|".join(x["intents"]),"审核":"只读" if r["blocked"] else "机器初筛",
            **{k:x["features"].get(k,"") for k in DIMS}}


def save(items,path):
    with path.open("w",encoding="utf-8-sig",newline="") as f:
        writer = csv.DictWriter(f,fieldnames=list(public(items[0])),lineterminator="\n")
        writer.writeheader()
        writer.writerows(map(public,items))
