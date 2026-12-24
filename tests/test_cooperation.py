import json
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import review_policy as rp
import independent_academic_editor as ed
import syntax_examples as sx
import public_corpus
import generate
import writing_intent_retrieval as ir
from argparse import Namespace
from test_generation import card


def item(role="humanizer-zh",key="重复判断",span="温升"):
    return {"角色":role,"问题":key,"原句":span}


class Cooperation(unittest.TestCase):
    def test_roles(self):
        self.assertEqual(len(rp.active()),4)
        self.assertEqual(len(rp.active("引言",True,True)),7)
        for role in ("sci-introduction","anti-defensive-writing","paper-review-zh-cn"):
            test = item(role,next(iter(rp.RULES[role])))
            self.assertFalse(rp.resolve("温升",[test],rp.active())["待裁决"])
            self.assertTrue(rp.resolve("温升",[test],rp.active("研究现状",True,True))["待裁决"])

    def test_conflicts(self):
        issues = [item(),item("researchwrite","事实出入","温升为"),item(),item(span="未知"),
                  item("humanizer-zh","事实出入"),item()|{"改写":"任意"},item(span="为"),
                  item(span="偏高")]
        result = rp.resolve("温升为零。误差为零，读数偏高。",issues,rp.active())
        self.assertEqual([t["问题"] for t in result["待裁决"]],["事实出入","重复判断"])
        self.assertEqual(len(result["未采纳"]),6)
        self.assertNotIn("任意",json.dumps(result,ensure_ascii=False))

    def test_empty(self):
        draft = "温升较小"
        decision = rp.resolve(draft,[item(span="无")],rp.active())
        self.assertEqual(rp.master(ed.packet("数据","任务",draft),decision),"")
        with self.assertRaises(ValueError):
            rp.resolve(draft,{"原句":"任意"},rp.active())

    def test_modes(self):
        with TemporaryDirectory() as td:
            folder = Path(td)
            paths = [folder/k for k in ("card","draft","issues")]
            for path,text in zip(paths,[json.dumps(card()),"温升为 8 ℃[1]。","[]"]):
                path.write_text(text,encoding="utf8")
            a = Namespace(op="resolve",card=paths[0],draft=paths[1],issues=paths[2],
                          question="温升",anti=False,section="结果",peer=False,local_port=None,
                          model="local",tokens=512)
            self.assertEqual(generate.command(a)["处理"],"原稿未改")
            a.op = "review"
            a.local_port = 8000
            with patch.object(ed,"local_chat",return_value={"正文":json.dumps([item()])}) as chat:
                self.assertNotIn("正文",generate.command(a))
                self.assertEqual(chat.call_count,1)
            a.op = "edit"
            with patch.object(ed,"local_chat",side_effect=[{"正文":json.dumps([item()])},{"正文":"温升为 9 ℃。"}]) as chat:
                self.assertEqual(generate.command(a)["状态"],"退回复核")
                self.assertIn("唯一执笔人",chat.call_args.args[0])
            self.assertEqual(paths[1].read_text(encoding="utf8"),"温升为 8 ℃[1]。")

    def test_tags(self):
        edges = [[["传感器","NOUN",2,"nsubj"],["采集","VERB",0,"root"],["信号","NOUN",2,"obj"]]]
        self.assertEqual(sx.classify(edges),["主语与动作","直接动宾"])

    def test_stale_and_blocked(self):
        with TemporaryDirectory() as td:
            db = Path(td)/"local.db"
            rows = [{"id":str(i),"blocked":i==1,"raw":"样本"} for i in range(3)]
            sx.install(db,[(r["id"],sx.digest(r),"直接动宾") for r in rows])
            rows[2]["raw"] = "变更"
            records = [{"row":r} for r in rows]
            sx.attach(records,db)
            self.assertEqual([x.get("syntax") for x in records],[["直接动宾"],None,None])

    def test_combined_filter(self):
        r = {"id":"P","blocked":False,"paper":"A","ci":"Q1","raw":"测量压力","section":"方法"}
        x = dict(row=r,terms=ir.grams(r["raw"]),syntax=["直接动宾"],intents=["趋势转折"],
                 score=1,tier="一般候选",window=["P"])
        self.assertFalse(ir.retrieve([x],"试验复现","测量压力",syntax="直接动宾"))
        self.assertTrue(ir.retrieve([x],"趋势转折","测量压力",syntax="直接动宾"))
        self.assertFalse(ir.retrieve([x],"趋势转折","测量压力",syntax="并列谓语"))

    def test_public(self):
        eligible = {x["段号"] for x in public_corpus.table("paragraphs.csv") if x["用途"]=="候选"}
        lines = list(public_corpus.table("syntax.csv"))
        self.assertEqual(len(lines),len(eligible))
        self.assertEqual({x["段号"] for x in lines},eligible)
        self.assertEqual(set(lines[0]),{"段号","句法线索"})
        self.assertFalse(public_corpus.search(syntax="直接动宾",ci="Q4",include_readonly=True)["匹配段数"])
        self.assertTrue(public_corpus.search(syntax="并列谓语",intent="试验复现",ci="Q1")["匹配段数"])
