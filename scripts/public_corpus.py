"""Search the redistributable index and original teaching examples, offline."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import statistics
import syntax_examples

from corpus_bridge import RULES
from discourse import TIPS
from writing_intent_retrieval import INTENTS
from prose_quality_corpus import TIERS
import academic_prose_calibration as calibration

DATA = Path(__file__).resolve().parents[1] / "corpus"


def table(name):
    with (DATA / name).open(encoding="utf-8-sig", newline="") as stream:
        yield from csv.DictReader(stream, delimiter="\t" if name.endswith(".tsv") else ",")


def search(name=None, section="", ci="", paper="", include_readonly=False, limit=3, flow=None, style=None, intent=None, tier=None, benchmark=False, syntax=None, domain=""):
    papers = {p["篇号"]: p for p in table("papers.csv")}
    for x in table("domains.csv"):
        papers[x["篇号"]]["领域"]=x["领域"]
    result = {"数据类型": "公开表达特征和自拟示例，未读取论文原文"}
    pool = [r for r in table("paragraphs.csv")
            if (include_readonly or r["用途"] == "候选")
            and (not paper or r["篇号"].casefold() == paper.casefold())
            and (not domain or papers[r["篇号"]]["领域"]==domain)
            and (not ci or r["CI最高分区"] == ci)
            and section in r["标准章节"]]
    if name:
        pool = [r for r in pool if name in r["表达标签"].split("|")]
    if intent or tier or benchmark:
        extra = {r["段号"]:r for r in table("generation.csv")
                 if (not intent or intent in r["意图"].split("|"))
                 and (not tier or r["分层"]==tier)
                 and (not benchmark or r["分组"]=="开发")}
        pool = [{**r,**extra[r["段号"]]} for r in pool if r["用途"]=="候选" and r["段号"] in extra]
        result["选样说明"] = "机器初筛，需复核语境和表达。"
        if intent:
            result["写作问题"] = INTENTS[intent][0]
    if syntax:
        tags = {r["段号"]:r for r in table("syntax.csv") if syntax in r["句法线索"].split("|")}
        pool = [{**r,**tags[r["段号"]]} for r in pool if r["用途"]=="候选" and r["段号"] in tags]
        result["句法观察（机器初筛）"] = syntax_examples.TIPS[syntax]
    if style:
        records = {r["段号"]:r for r in calibration.public() if style in r["语体线索"].split("|")}
        pool = [{**r,**records[r["段号"]]} for r in pool if r["段号"] in records and r["用途"]=="候选"]
        result["语体复核"] = calibration.TIPS[style]
    if flow:
        meta = {r["段号"]:r for r in table("discourse.csv") if flow in r["论述线索"].split("|")}
        pool = [{**r,**meta[r["段号"]]} for r in pool if r["段号"] in meta and r["用途"]=="候选"]
        result["跨段复核"] = TIPS[flow]
    result["匹配篇数"] = len({r["篇号"] for r in pool})
    result["匹配段数"] = len(pool)
    result["其中只读段数"] = sum(r["用途"] == "只读" for r in pool)
    valid = [r for r in pool if r["用途"] == "候选"]
    counts = Counter(t for r in valid for t in r["表达标签"].split("|") if t)
    result["候选表达频次"] = dict(counts.most_common())
    result["候选段长中位数"] = statistics.median(int(r["字符数"]) for r in valid) if valid else None
    if name:
        rule = next(r for r in RULES if r["name"] == name)
        result["编辑建议"] = rule["note"]
        result["自拟对照（与论文无关）"] = next(
            r for r in table("examples.tsv") if r["表达"] == name)
    seen, matches = set(), []
    for r in sorted(pool, key=lambda r: (r["用途"] != "候选",r["CI最高分区"],r["段号"])):
        if r["篇号"] in seen:
            continue
        seen.add(r["篇号"])
        matches.append({**papers[r["篇号"]], **r})
        if len(matches) >= limit:
            break
    result["来源定位（每篇至多一段）"] = matches
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--intent",choices=list(INTENTS))
    cli.add_argument("--tier",choices=list(TIERS))
    cli.add_argument("--benchmark",action="store_true")
    cli.add_argument("--name", choices=[r["name"] for r in RULES])
    cli.add_argument("--syntax",choices=list(syntax_examples.TIPS))
    cli.add_argument("--style",choices=list(calibration.TIPS),help="按语体线索查找写作候选段")
    cli.add_argument("--flow",choices=list(TIPS),help="同节连续段落的公开定位，不含论文原文")
    cli.add_argument("--section", default="")
    cli.add_argument("--domain", default="")
    cli.add_argument("--paper", default="")
    cli.add_argument("--ci", default="", choices=["Q1", "Q2", "Q3", "Q4"])
    cli.add_argument("--include-readonly", action="store_true", help="同时列出只读段定位，排除于文风统计之外")
    cli.add_argument("--limit", type=int, default=3, choices=range(1, 101), metavar="1..100")
    print(json.dumps(search(**vars(cli.parse_args())), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
