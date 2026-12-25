import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"scripts"))

import build_local
import public_corpus as public
import read_book
from corpus_bridge import RULES


def cli(name, *args):
    # Explicit file paths must work without access to the author's configuration.
    command = [sys.executable, "-X", "utf8", str(ROOT/"scripts"/name), *map(str,args)]
    env = dict(os.environ, MECH_CORPUS_DB="no-private-db")
    return json.loads(subprocess.check_output(command, env=env, encoding="utf-8"))


class PublicRelease(unittest.TestCase):
    def test_snapshot(self):
        rows = list(public.table("paragraphs.csv"))
        papers = list(public.table("papers.csv"))
        self.assertEqual(len(papers),300)
        self.assertEqual(len({r["段号"] for r in rows}),19859)
        self.assertEqual({r["篇号"] for r in rows},{r["篇号"] for r in papers})
        self.assertEqual(sum(bool(r["表达标签"]) for r in rows),12105)
        self.assertEqual(sum(r["用途"]=="候选" for r in rows),13246)
        self.assertFalse(any(r["用途"]=="候选" and r["CI最高分区"] not in ("Q1","Q2") for r in rows))
        self.assertFalse(any(r["来源页"].split("://")[0] not in ("http","https") for r in papers))

    def test_examples(self):
        names = [r["name"] for r in RULES]
        self.assertEqual(len(set(names)),24)
        self.assertEqual(set(names),{r["表达"] for r in public.table("examples.tsv")})
        for name in names:
            self.assertGreater(public.search(name=name)["匹配段数"],0,name)

    def test_public_cli(self):
        hit = cli("public_corpus.py","--name","直接动词","--section","结果")
        self.assertGreater(hit["匹配篇数"],0)
        self.assertEqual(public.search(paper="C12")["匹配段数"],0)
        self.assertGreater(public.search(paper="C12",include_readonly=True)["其中只读段数"],0)

    def test_local(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            data = base/"local.sqlite3"
            source = base/"manifest.csv"
            source.write_text("篇号,文件,用途,题名\nC13,a.md,已核选用,\nC12,b.txt,已核选用,\nMY01,c.txt,只读,自拟\n",encoding="utf-8")
            (base/"a.md").write_text("## 结果\n甲组的输出随温度升高而减小。\n\n峰值相差较小。",encoding="utf-8")
            for name in ("b","c"):
                (base/f"{name}.txt").write_text("只读文本。",encoding="utf-8")
            self.assertEqual(build_local.build(source,data),(3,4))
            with self.assertRaises(FileExistsError):
                build_local.build(source,data)
            self.assertEqual(read_book.profile(read_book.load(data))["可参考段数"],2)
            hit = cli("read_book.py","--db",data,"read","--batch","1","--text")
            self.assertEqual(hit["篇号"],"C13")
            self.assertEqual(len(hit["原段"]),2)
            use = cli("corpus_bridge.py","--db",data,"usage","--name","随量变化","--text")
            self.assertEqual(use["表达检索"][0]["段"],1)
            found = cli("corpus_bridge.py","--db",data,"find","--section","结果","--context","--text")
            self.assertEqual(found["结果"][0]["后段"][0],"C13-L0002")


if __name__=="__main__":
    unittest.main()
