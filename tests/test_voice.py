import json
from hashlib import sha256
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import voice_model as vm
import voice_guidance as vg
import exemplar_guided_writing as style
import evidence_based_rewriting as ev
from test_generation import card
import generate

RAW = "流量增大后，试验组的最高温度比参考组降低了 17 ℃。"
WORDS = [["流量","NOUN",2,"nsubj"],["增大","VERB",9,"advcl"],["后","ADP",2,"case"],
         ["，","PUNCT",2,"punct"],["试验组的最高","ADJ",6,"amod"],["温度","NOUN",9,"nsubj"],
         ["比","ADP",8,"case"],["参考组","NOUN",9,"obl"],["降低","VERB",0,"root"],
         ["了","AUX",9,"aux"],["17","NUM",9,"nummod"],["℃","NOUN",9,"obl"],["。","PUNCT",9,"punct"]]


def record(i=1,blocked=False,ci="Q1"):
    return {"id":str(i),"paper":"P"+str(i),"raw":RAW,"ci":ci,"blocked":blocked,
            "standard":"结果与讨论","section":"试验"}


def sample(rows):
    return [(r["id"],vm.sx.digest(r),json.dumps(vm.features(RAW,[WORDS]))) for r in rows]


class VoiceTests(unittest.TestCase):
    def test_alignment(self):
        parsed = vm.features("  "+RAW+"\n"+RAW,[WORDS,WORDS])
        self.assertEqual([("  "+RAW+"\n"+RAW)[p["l"]:p["r"]] for p in parsed],[RAW,RAW])
        self.assertIn(["主谓","温度","降低"],parsed[0]["pairs"])
        self.assertIn("前置状语从句",parsed[0]["tags"])
        self.assertFalse(vm.features("无此原文",[WORDS]))

    def test_access(self):
        rows = [record(),record(2,True),record(3,ci="Q2"),record(4)]
        data = sample(rows)
        rows[-1]["raw"] += "已改"
        self.assertEqual(len(vm.unpack(rows,data,q1=True)),1)
        self.assertFalse(vm.unpack(rows,data,q1=True,exclude=["P1"]))
        self.assertEqual(len(vm.unpack(rows,data)),2)

    def test_benchmark(self):
        rows = [record(i) for i in range(50)]
        items = vm.unpack(rows,sample(rows),benchmark=True)
        self.assertTrue(items)
        self.assertLess(len(items),50)
        self.assertTrue(all(int(sha256(r["row"]["paper"].encode()).hexdigest(),16)%10 for r in items))

    def test_select(self):
        rows = [record(ci="Q2"),record(2)]
        items = vm.unpack(rows,sample(rows))
        pack = vg.choose(items,"条件比较",syntax="主语与动作",word="温度")
        self.assertEqual([i["篇号"] for i in pack["示范"]],["P2"])
        for test in [dict(word="电流"),dict(syntax="并列谓语")]:
            self.assertFalse(vg.choose(items,"条件比较",**test)["示范"])
        self.assertFalse(vg.choose(items,"后续计划")["示范"])

    def test_macro(self):
        rows = [record(i) for i in range(4)]
        it = vm.unpack(rows,sample(rows))
        for i,v in enumerate(it):
            v["values"][0] = 10*(i+1)
        self.assertEqual(vm.distribution(it+[it[-1]]*60)["句长"][1],25)
        self.assertNotIn("句长",vm.distribution(it[:3]))
        self.assertEqual(vm.pair_stats(it+it)[("主谓","温度","降低")],(4,8))
        self.assertEqual(len(vg.compare(RAW,vm.distribution(it),it)["对读"]),9)

    def test_prompt_and_leakage(self):
        rows = [record()]
        pack = vg.choose(vm.unpack(rows,sample(rows)),"条件比较")
        plan = style.compose(ev.project(card(),"深度重写"),"测量结果",[])
        s = vg.compose(plan,pack)
        self.assertLess(s.index(RAW),s.index("8 ℃"))
        self.assertNotIn("1#1",s)
        self.assertNotIn("编号隐藏",s)
        self.assertTrue(vg.check_transfer(RAW,pack)["疑似迁入"])
        self.assertFalse(vg.check_transfer(RAW,pack,RAW)["疑似迁入"])
        self.assertTrue(vg.check_transfer("温度为 17 ℃。",pack)["疑似迁入"])

    def test_public(self):
        with patch.object(vm,"load",side_effect=AssertionError("public read private")):
            p = vg.context(None,"条件比较","建立模型",public=True)
            self.assertTrue(p["分布"]["篇数"])
            self.assertTrue(p["公开搭配"])
            self.assertFalse(p["示范"])
            self.assertFalse(vg.context(None,"条件比较",public=True,benchmark=True)["分布"])

    def test_no_unapproved_handoff(self):
        from argparse import Namespace
        rows = [record()]
        pack = vg.choose(vm.unpack(rows,sample(rows)),"条件比较")
        pack["状态"]="本地原句"
        with TemporaryDirectory() as d, patch.object(vg,"context",return_value=pack), \
                patch.object(generate.editor,"local_chat") as chat:
            f = Path(d)/"card.json"
            f.write_text(json.dumps(card()),encoding="utf8")
            a = Namespace(op="compose",card=f,mode="学术精修",question="结果",notes=None,db=None,
                          local_port=8123,allow_examples=False,section="",syntax=None,intent="条件比较",
                          source="auto",q1=False,benchmark=False,limit=3,exclude=[],word="")
            with self.assertRaises(ValueError):
                generate.command(a)
            chat.assert_not_called()
            a.local_port = None
            result = generate.command(a)
            self.assertEqual(result["示范来源"],["1#1"])
            self.assertIn(RAW,result["起草提示"])
            log = Path(d)/"log.json"
            log.write_text(json.dumps(result),encoding="utf8")
            draft = Path(d)/"draft.md"
            draft.write_text(RAW,encoding="utf8")
            verify = Namespace(op="verify",card=f,draft=draft,links=None,compose_log=log,db=None)
            with patch.object(vm,"load",return_value=vm.unpack(rows,sample(rows))):
                self.assertTrue(generate.command(verify)["示范复核"]["疑似迁入"])
            with patch.object(vm,"load",return_value=[]):
                with self.assertRaises(ValueError):
                    generate.command(verify)
