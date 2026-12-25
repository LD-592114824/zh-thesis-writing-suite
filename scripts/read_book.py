"""Personal, local-only full-text reading aid. No network or model calls."""
import argparse
from collections import Counter
from itertools import groupby
import json
import os
from pathlib import Path
import re
import sqlite3
from statistics import median

import corpus_bridge as bridge


def resolve_db(db=None):
    bundled = Path(__file__).resolve().parents[1] / "corpus" / "body.sqlite3"
    cfg = Path.home() / ".config/zh-thesis-writing-suite/corpus.txt"
    if db:
        return Path(db)
    if bundled.is_file():
        return bundled
    if os.environ.get("MECH_CORPUS_DB"):
        return Path(os.environ["MECH_CORPUS_DB"])
    if cfg.is_file():
        return Path(cfg.read_text(encoding="utf-8-sig").strip())
    raise ValueError("未找到正文库，请指定 --db")


def load(db):
    path = resolve_db(db).expanduser().resolve(strict=True)
    cn = sqlite3.connect(path.as_uri()+"?mode=ro", uri=True)
    cn.row_factory = sqlite3.Row
    try:
        cn.execute("PRAGMA query_only=ON")
        cn.execute("BEGIN")
        order = dict(cn.execute("SELECT id,n FROM fulltext"))
        rows = bridge.source(cn)
        import domains
        domains.annotate(rows,cn)
        for row in rows:
            row["n"] = order[row["id"]]
        if not rows:
            raise ValueError("正文库为空")
        return sorted(rows, key=lambda r:(r["paper"], r["n"]))
    finally:
        cn.close()


def paper_count(rows):
    return len({r["paper"] for r in rows})


def profile(rows):
    good = [r for r in rows if not r["blocked"]]
    parts = []
    for section, group in groupby(sorted(good,key=lambda r:r["standard"]), key=lambda r:r["standard"]):
        block = list(group)
        # Only complete sentences, excluding headings and equation introductions.
        sentences = [s.strip() for r in block for s in re.findall(r"[^。！？]+[。！？]",r["raw"])
                     if len(re.findall(r"[\u4e00-\u9fff]",s)) >= 8]
        lengths = sorted(len(bridge.clean(s)) for s in sentences)
        if not lengths:
            continue
        parts.append({"章节":section,"段":len(block),"篇":paper_count(block),"句":len(lengths),
                      "句长中位数":median(lengths),"分句逗号中位数":median(s.count("，")+s.count(",") for s in sentences),
                      "句长中间一半":[lengths[(len(lengths)-1)//4],lengths[3*(len(lengths)-1)//4]]})
    return {"全文篇数":paper_count(rows),"正文段数":len(rows),"正文字符":sum(len(r["raw"]) for r in rows),
            "可参考篇数":paper_count(good),"可参考段数":len(good),
            "排除":dict(Counter(r["blocked"] for r in rows if r["blocked"])),
            "统计口径":"仅合格正文。句末为句号、问号或叹号，至少八个汉字，句长只计文字数字。统计用于观察，不能规定句长或证明模型已读。",
            "分节":parts}


def batches(rows, budget):
    result, group, length = [], [], 0
    for r in rows:
        if r["blocked"]:
            continue
        size = len(r["raw"])
        if group and (length+size>budget or group[-1]["paper"]!=r["paper"]):
            result.append(group)
            group, length = [], 0
        group.append(r)
        length += size
    if group:
        result.append(group)
    return result


def show(group, text):
    out = {"篇号":group[0]["paper"],"分区":group[0]["ci"],"段数":len(group),
           "首段":group[0]["id"],"末段":group[-1]["id"],"字符":sum(len(r["raw"]) for r in group)}
    if text:
        out["题名"] = group[0]["title"]
        out["原段"] = [{"段号":r["id"],"小节":r["section"],"正文":r["raw"]} for r in group]
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db")
    parser.add_argument("action",choices=("profile","plan","read"))
    parser.add_argument("--paper",help="篇号，如 C13")
    parser.add_argument("--section",help="章节名称片段")
    parser.add_argument("--batch",type=int)
    parser.add_argument("--budget",type=int,default=6000)
    parser.add_argument("--text",action="store_true",help="仅限本地授权环境，显示完整候选段落")
    args = parser.parse_args()
    if args.budget < 1500:
        parser.error("每批至少 1500 字符，超长单段不拆开")
    try:
        rows = load(args.db)
    except (OSError, ValueError, sqlite3.Error) as exc:
        parser.error(str(exc))
    if args.paper:
        rows = [r for r in rows if r["paper"].casefold()==args.paper.casefold()]
    if args.section:
        rows = [r for r in rows if args.section in r["standard"] or args.section in r["section"]]
    if not rows:
        parser.error("没有匹配的论文或章节")
    if args.action == "profile":
        result = profile(rows)
    else:
        groups = batches(rows,args.budget)
        if args.action == "plan":
            result = {"批数":len(groups),"提示":"批号与筛选条件及预算对应。计划不是已读记录。",
                      "清单":[dict(批号=i,**show(g,False)) for i,g in enumerate(groups,1)]}
        else:
            if not args.batch and not args.paper:
                parser.error("请指定 --paper 或 --batch")
            num = args.batch if args.batch is not None else 1
            if not 1<=num<=len(groups):
                parser.error("无该批合格段落，检查分区、筛选条件或批号")
            result = dict(批号=num,总批数=len(groups),**show(groups[num-1],args.text))
            result["下一批"] = num+1 if num<len(groups) else None
            result["说明"] = "仅输出符合规则的段落。编号跳跃处有省略。留存段号不代表已完成阅读。"
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__ == "__main__":
    main()
