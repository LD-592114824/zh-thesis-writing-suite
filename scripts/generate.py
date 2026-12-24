"""2.0 offline writing workspace. Prints JSON to stdout. No remote model calls."""
import argparse
import json
from pathlib import Path
import sqlite3
from collections import Counter

import read_book
import evidence_based_rewriting as evidence
import independent_academic_editor as editor
import exemplar_guided_writing as style
import writing_intent_retrieval as intents
import prose_quality_corpus as quality
import revision_pair_corpus as pairs
from semantic_retrieval import Encoder


def read(path):
    return path.read_text(encoding="utf-8-sig")


def load(path):
    return json.loads(read(path))


def command(a):
    if a.op=="extract":
        text = read(a.source)
        template = evidence.scaffold(text)
        if a.prompt:
            return {"填卡提示":evidence.extraction_prompt(text)}
        if a.local_port:
            response = editor.local_chat(evidence.extraction_prompt(text),a.local_port,a.model,tokens=a.tokens)
            result = editor.parse_json(response["正文"])
            template["事实"] = result["事实"]
            template["不入稿及原因"] = result.get("不入稿及原因",{})
            template["机器提取待核"] = True
        return template
    if a.op=="compose":
        plan = style.compose(evidence.project(load(a.card),a.mode),a.question,
                             load(a.notes) if a.notes else [])
        if a.local_port:
            result = editor.local_chat(style.prompt(plan),a.local_port,a.model,tokens=a.tokens)
            return evidence.candidate(load(a.card),result)
        return {"起草提示":style.prompt(plan)}
    if a.op=="verify":
        if a.links:
            return evidence.attest(load(a.card),read(a.draft),load(a.links))
        return evidence.check(load(a.card),read(a.draft))
    if a.op=="edit":
        handoff = editor.packet(evidence.project(load(a.card),"深度重写")["事实"],
                                a.question,read(a.draft),a.anti)
        if a.local_port:
            result = editor.local_chat(editor.prompt(handoff),a.local_port,a.model,tokens=a.tokens)
            return evidence.candidate(load(a.card),result)
        return {"状态":"已生成审读包，尚未独审","审读包":handoff}
    rows = read_book.load(a.db)
    if a.op=="index":
        items = quality.build(rows)
        if a.csv:
            quality.save(items,a.csv)
        if a.model_dir:
            n = Encoder(a.model_dir).index(rows,a.vectors)
        return {"正文":len(rows),"分层":Counter(x["tier"] for x in items),
                "向量数":n if a.model_dir else 0}
    records = quality.build(rows)
    vec = Encoder(a.model_dir).open(rows,a.vectors) if a.model_dir else None
    matches = intents.retrieve(records,a.intent,a.query,a.section,vec,
                               a.limit or (6 if a.scope=="小节" else 4),a.exclude,a.q1,a.benchmark)
    result = style.examples(matches,records,a.intent,a.text,a.scope)
    result["检索"] = "本地向量+词面+意图" if vec else "词面+意图，未用向量"
    if a.pairs and a.text and not a.benchmark:
        db = sqlite3.connect(a.pairs.resolve().as_uri()+"?mode=ro",uri=True)
        try:
            result["已许可人工改稿"] = pairs.approved(db,a.intent)
        finally:
            db.close()
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db")
    sub = p.add_subparsers(dest="op",required=True)
    s = sub.add_parser("extract")
    s.add_argument("source",type=Path)
    s.add_argument("--prompt",action="store_true")
    s.add_argument("--local-port",type=int)
    s.add_argument("--model",default="local")
    s.add_argument("--tokens",type=int,default=1400)
    for op in ("compose","edit","verify"):
        s = sub.add_parser(op)
        s.add_argument("card",type=Path)
        if op!="verify":
            s.add_argument("--question",required=True)
        if op=="compose":
            s.add_argument("--mode",choices=list(evidence.MODES),default="学术精修")
            s.add_argument("--notes",type=Path)
        else:
            s.add_argument("draft",type=Path)
        if op!="verify":
            s.add_argument("--local-port",type=int)
            s.add_argument("--model",default="local")
            s.add_argument("--tokens",default=1024,type=int)
        if op=="verify":
            s.add_argument("--links",type=Path)
        if op=="edit":
            s.add_argument("--anti",action="store_true")
    for op in ("index","select"):
        s = sub.add_parser(op)
        s.add_argument("--model-dir",type=Path)
        s.add_argument("--vectors",type=Path)
        if op=="index":
            s.add_argument("--csv",type=Path)
        else:
            s.add_argument("intent",choices=list(intents.INTENTS))
            s.add_argument("--scope",choices=["句子","段落","小节"],default="段落")
            s.add_argument("--limit",type=int,choices=range(1,9))
            s.add_argument("--query",default="")
            s.add_argument("--section",default="")
            s.add_argument("--exclude",action="append",default=[])
            s.add_argument("--pairs",type=Path)
            for k in ("q1","text","benchmark"):
                s.add_argument("--"+k,action="store_true")
    args = p.parse_args()
    if bool(getattr(args,"vectors",None))!=bool(getattr(args,"model_dir",None)):
        p.error("--vectors 与 --model-dir 须同时指定")
    print(json.dumps(command(args),ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
