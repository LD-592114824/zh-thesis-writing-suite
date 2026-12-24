from contextlib import closing
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from collections import Counter

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import evidence_based_rewriting as ev
import exemplar_guided_writing as style
import independent_academic_editor as ed
import prose_quality_corpus as quality
import writing_intent_retrieval as ir
import revision_pair_corpus as pairs
import writing_benchmark as bench
import public_corpus


def card():
    result = ev.scaffold("编号隐藏。温升 8 ℃[1]。")
    result["事实"][0].update({"对象":"温升","关系":"测得","内容":"8 ℃",
                            "性质":"观测","引文":"[1]","保留":["8 ℃"]})
    return result


def row(i,paper,blocked="",prev=None,next=None):
    return dict(id=i,paper=paper,standard="结果与讨论",section="结果",ci="Q1",blocked=blocked,
                prev=prev,next=next,raw="与参考组相比，试验组的平均流量提高了4%，但功耗也增加了。")


class GenerationTests(unittest.TestCase):
    def test_depth(self):
        for name in ev.MODES:
            plan = ev.project(card(),name)
            prompt = style.prompt(style.compose(plan,"温升是多少？",["B"]))
            self.assertEqual("编号隐藏" in prompt,name in ("轻度润色","学术精修"))
            self.assertNotIn("S1",prompt)
            self.assertIn("[1]",prompt)

    def test_unresolved(self):
        for value in (ev.scaffold("有待核实。"),dict(card(),机器提取待核=True),
                      dict(card(),来源={"S1":"供核","S2":"不能无故漏掉"})):
            with self.assertRaises(ValueError):
                ev.project(value,"独立写作")

    def test_evidence_placement(self):
        fact = "材料不可被参考覆盖"
        self.assertGreater(style.grounded(fact,"回答","语序参考").index(fact),
                           style.grounded(fact,"回答","语序参考").index("语序参考"))
        prompt = ed.prompt(ed.packet(fact,"目的","可能错误的草稿"))
        self.assertGreater(prompt.index(fact),prompt.index("可能错误的草稿"))
        self.assertNotIn("语序参考",prompt)

    def test_editor(self):
        facts = ev.project(card(),"深度重写")["事实"]
        req = ed.packet(facts,"报告观测值","温升为 8 ℃[1]。")
        self.assertNotIn(ed.ANTI,ed.prompt(req))
        self.assertNotIn("编号隐藏",ed.prompt(req))
        self.assertIn(ed.ANTI,ed.prompt(ed.packet(facts,"目的","稿",True)))

    def test_reject_notes(self):
        with self.assertRaises(ValueError):
            style.choose(["D","未经核实的研究内容"])
        self.assertEqual(style.choose([]),"")
        self.assertIn("主语",style.choose(["B"]))

    def test_json_transport(self):
        self.assertEqual(ed.parse_json("\x60\x60\x60json\n[\"B\"]\n\x60\x60\x60"),["B"])
        with self.assertRaises(ValueError):
            ed.parse_json("untrusted\n[1]")

    def test_literal_guard(self):
        self.assertEqual(ev.candidate(card(),{"正文":"温升为 7 ℃。"})["状态"],"退回复核")
        ok = "温升为 8 ℃[1]。"
        self.assertNotIn("已验收",ev.candidate(card(),{"正文":ok})["状态"])
        links = [{"原句":ok,"事实序号":[1],"核准":True,"复核说明":"已核对"}]
        self.assertEqual(ev.attest(card(),ok,links)["事实数"],1)
        with self.assertRaises(ValueError):
            ev.attest(card(),ok+"其他结论。",links)

    def test_filters(self):
        entries = [row("a","P",next="b"),row("b","P","评测",prev="a"),row("c","Q"),
                   row("d","R"),row("e","S")]
        entries[-1]["ci"]="Q2"
        data = quality.build(entries)
        data[2]["fold"]="留出"
        self.assertEqual(data[0]["window"],["a"])
        self.assertEqual(data[1]["tier"],"只读")
        hits = ir.retrieve(data,"条件比较",benchmark=True,exclude=["P"],q1=True)
        self.assertEqual([r["段号"] for r in hits],["d"])
        self.assertNotIn("本地原段",style.examples(hits,data,"条件比较")["候选"][0])
        data[3]["row"]["blocked"]="撤回"
        with self.assertRaises(ValueError):
            style.examples(hits,data,"条件比较",True)

    def test_public_coverage(self):
        records = list(public_corpus.table("generation.csv"))
        old = {r["段号"]:r for r in public_corpus.table("paragraphs.csv")}
        self.assertEqual({r["段号"] for r in records},set(old))
        self.assertEqual(len(records),len(old))
        groups = {}
        for r in records:
            if old[r["段号"]]["用途"]!="候选":
                self.assertEqual((r["意图"],r["分层"]),("","只读"))
            else:
                self.assertEqual(groups.setdefault(r["篇号"],r["分组"]),r["分组"])
        for intent in ir.INTENTS:
            self.assertGreater(public_corpus.search(intent=intent,benchmark=True)["匹配段数"],0)

    def test_pair_consent(self):
        with closing(sqlite3.connect(":memory:")) as db:
            pairs.seed(db)
            rec = dict(原稿="未修改",改稿="已修改",意图="条件比较",来源="自拟测试",类型="机器",
                       理由="测试边界",许可模仿=True,人工原改=True,确认依据="测试声明")
            with self.assertRaises(ValueError):
                pairs.add(db,rec)
            rec["类型"]="导师"
            pairs.add(db,rec)
            self.assertEqual(len(pairs.approved(db,"条件比较")),1)
            db.execute("update revision_pairs set enabled=0")
            self.assertFalse(pairs.approved(db,"条件比较"))

    def test_benchmark(self):
        items=list(bench.tasks())
        self.assertEqual(len(items),180)
        self.assertEqual(len({x["id"] for x in items}),180)
        self.assertEqual(len({x["domain"] for x in items}),20)
        self.assertEqual(Counter(t["category"] for t in items),{k:n for k,n,_,_ in bench.TASKS})
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)
            bench.blind({"T01-01":{"A":"一","B":"二"}},path,seed=6)
            self.assertEqual(bench.score(path)["配对偏好"],{})
            self.assertEqual(bench.score(path)["待评"],2)
            with self.assertRaises(FileExistsError):
                bench.blind({"T01-01":{"A":"覆盖"}},path)
