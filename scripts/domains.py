"""Domain filters apply to eligible sources before ranking or calibration."""
from collections import Counter
import csv
from pathlib import Path

CATALOG = Path(__file__).resolve().parents[1]/"corpus"/"domains.csv"
MODES = ("general","deep","transfer")
RULES = {
    "general":"同一研究对象优先看本领域，按句子承担的任务选例。不同文章的事实不能拼接。",
    "deep":"先比较同领域不同作者怎样称呼本稿已有的量、怎样选择谓词及安排主语。对读相邻句的承接方式。只采用适合本稿的搭配。单篇出现的术语不能当作通用习惯。",
    "transfer":"先把来源句抽象成条件、对象、动作、结果、例外之间的关系。清空原文的术语和数值，用本稿事实重新确定主语、动词、单位与证据强度。只迁移语序和衔接，原领域的专业搭配、机理和结论全部留在原文。"
}


def catalog():
    if not CATALOG.exists():
        return {}
    with CATALOG.open(encoding="utf-8-sig",newline="") as f:
        return {(x["篇号"],x["DOI"].strip().casefold()):x["领域"] for x in csv.DictReader(f)}


def annotate(rows,conn):
    # Require both identifier and DOI, including when the user opens an older database.
    lookup = catalog()
    if conn.execute("select 1 from sqlite_master where name='domain_v4' and type='table'").fetchone():
        lookup.update({(p,d.strip().casefold()):v for p,d,v in conn.execute(
            "select paper,doi,domain from domain_v4") if d})
    for r in rows:
        r["domain"] = lookup.get((r["paper"],(r.get("doi") or "title:"+r.get("title","")).strip().casefold()),"")


def info(rows):
    groups = {}
    for r in rows:
        key = r.get("domain") or "未标注"
        item = groups.setdefault(key,[set(),set(),0])
        item[0].add(r["paper"])
        if not r["blocked"]:
            item[1].add(r["paper"])
            item[2]+=1
    return {k:{"全文篇数":len(p),"候选篇数":len(q),"候选段数":n} for k,(p,q,n) in sorted(groups.items())}


def options(a):
    return {k:getattr(a,k,v) for k,v in (("domain",""),("strategy","general"),
            ("donor",""),("topic",""))}


def add(s):
    s.add_argument("--domain",default="",help="目标领域，名称见 domains")
    s.add_argument("--strategy",choices=MODES,default="general")
    s.add_argument("--donor",default="",help="跨领域时限定示范领域")
    s.add_argument("--topic",default="",help="同域子题，字面匹配题名或正文")


def scope(items,domain="",strategy="general",donor="",topic=""):
    if strategy not in MODES or (strategy!="general" and not domain.strip()):
        raise ValueError("深度模仿或跨域迁移须指定目标领域")
    if donor and (strategy!="transfer" or donor==domain):
        raise ValueError("示范领域须与目标不同且仅供跨域迁移")
    if topic and strategy=="transfer":
        raise ValueError("跨域按表达任务选样，不按来源术语过滤")
    if domain and not (domain=="外部领域" and strategy=="transfer" and donor) and domain not in set(catalog().values())|{x["row"].get("domain") for x in items}:
        raise ValueError("未知目标领域。请用 domains 查询，库外领域用 外部领域 并明确指定 --donor" if domain!="外部领域" else "库外领域需指定供体")
    keep=[]
    for it in items:
        r=it["row"]
        d=r.get("domain","")
        if strategy=="transfer":
            if not d or d==domain or (donor and d!=donor):
                continue
        elif domain and domain!=d:
            continue
        if topic and topic.casefold() not in (r.get("title","")+" "+r["raw"]).casefold():
            continue
        keep.append(it)
    return keep


def describe(items,domain="",strategy="general",donor="",topic=""):
    counts=Counter({d:len({i["row"]["paper"] for i in items if i["row"].get("domain")==d})
                    for d in {i["row"].get("domain","") for i in items} if d})
    return {"策略":strategy,"目标":domain,"指定来源":donor,"子题":topic,
            "筛选后篇数":dict(sorted(counts.items())),"执笔要求":RULES[strategy]}
