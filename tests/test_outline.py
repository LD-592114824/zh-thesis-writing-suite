import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import outline_review as outline
import public_corpus as public
import discourse

LEAD = "目前仍存在以下三个方面的问题。"
ITEMS = ["采样范围有限。已有记录仅覆盖低温区间。","观测时间不足。部分试件尚在服役。","数据可比性问题。两组试验的加载条件不同。"]


def check(s, **kw):
    return outline.review(outline.markdown(s),**kw)


def numbered(mark="（{}）",end="。",sep="\n"):
    return sep.join([LEAD]+[mark.format(i)+text.replace("。",end,1) for i,text in enumerate(ITEMS,1)])


def cli(root, *args):
    subprocess.run([sys.executable,"-X","utf8",str(ROOT/"scripts/thesis_audit.py"),*args,
                    "--output","report.json"],cwd=root,check=True,capture_output=True)
    return json.loads((root/"report.json").read_text(encoding="utf8"))


class Structures(unittest.TestCase):
    def test_markers_and_title(self):
        for m in ("（{}）","({})","{}、","{}. ","{}）","- "):
            for end in ("。","："):
                with self.subTest(m=m,end=end):
                    a, = check("## 研究现状\n"+numbered(m,end))
                    self.assertEqual((a["类别"],a["行"],a["结束行"],a["条数"]),("outline_list",3,5,3))
                    self.assertEqual(a["优先级"],"优先复核")
        self.assertEqual(check(numbered(sep=""))[0]["条数"],3)
        self.assertTrue(check(numbered("({})", "：", "\n\n")))
        self.assertEqual(len(check(numbered().replace(LEAD,"现有方法的适用范围如下。"))),1)

    def test_unmarked(self):
        for starts in (["一是","二是","三是"],["在精度方面，","在功耗方面，","在稳定性方面，"],
                       ["从精度来看，","从功耗来看，","从稳定性来看，"],["时延：","功耗：","带宽："],
                       ["**时延** ","**功耗** ","**带宽** "],["","",""]):
            a, = check("\n\n".join(t+b for t,b in zip(starts,ITEMS)))
            self.assertEqual(a["类别"],"outline_parallel")
        a, = check("\n".join("### "+t+"\n实测样本较少。" for t in ["数据","样本","工况"]))
        self.assertEqual(a["类别"],"outline_headings")

    def test_single_paragraph_frames_and_wrapped_titles(self):
        text = "在进水方面，两组浓度相同。在出水方面，甲组浓度较低。在能耗方面，甲组耗电量较高。"
        self.assertEqual(check(text)[0]["类别"],"outline_parallel")
        self.assertTrue(check(text,allow_lists=True))
        self.assertTrue(check(numbered("({})","：\\n")))
        self.assertFalse(check("试件在室温下静置。在恒温条件下重复测量。"))

    def test_exceptions(self):
        for title in ["结论与展望","创新点","算法流程","实验步骤","独立研究任务"]:
            self.assertFalse(check(numbered(),section=title))
        self.assertFalse(check("1. 设置输入电压。\n2. 测量电流。\n3. 保存记录。"))
        self.assertFalse(check("首先，设置输入电压。其次，测量电流。最后，保存记录。"))
        self.assertFalse(check(numbered(),allow_lists=True))
        self.assertFalse(check("多组数据均符合式（1）。\n\n图 2 试验结果\n\n试件尺寸为 2.5 mm。"))
        self.assertFalse(check("温度升高时电阻增大。\n\n同一试件在降温过程中表现出相近的变化趋势。"))
        self.assertFalse(check("~~~\n"+numbered()+"\n~~~\n## 参考文献\n"+numbered()))
        self.assertFalse(check("1. 甲。\n## 讨论\n2. 乙。\n3. 丙。"))
        self.assertEqual(len(check("## 结论\n"+numbered()+"\n## 研究背景\n"+numbered())),1)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root/"a.md").write_text(numbered(),encoding="utf8")
            args = ["audit-md","--md","a.md","--section","研究现状"]
            report = cli(root,*args)
            self.assertTrue(report["passed"])
            self.assertEqual(report["editorial_review"]["结构复核"]["组数"],1)
            self.assertEqual(cli(root,*args,"--allow-lists")["editorial_review"]["结构复核"]["组数"],0)
            out = subprocess.check_output([sys.executable,"-X","utf8",str(ROOT/"scripts/corpus_bridge.py"),
                                          "lint","a.md","--section","研究现状"],cwd=root)
            self.assertEqual(json.loads(out)["结构复核"]["组数"],1)

    def test_word_numbering_and_breaks(self):
        w = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
        def para(t,style=""):
            return f'<w:p>{style}<w:r><w:t>{t}</w:t></w:r></w:p>'
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            numbered_style = '<w:pPr><w:numPr><w:numId w:val="4"/></w:numPr></w:pPr>'
            head_style = '<w:pPr><w:pStyle w:val="1"/></w:pPr>'
            block = "".join(para(t,numbered_style) for t in ITEMS)
            manual = para(numbered(sep="</w:t><w:br/><w:t>"))
            xml = para("研究现状",head_style)+block+f"<w:tbl>{block}</w:tbl>"+manual+para("结论",head_style)+block
            with ZipFile(root/"a.docx","w") as z:
                z.writestr("word/styles.xml",f'<w:styles xmlns:w="{w}"><w:style w:styleId="1"><w:name w:val="heading 1"/></w:style></w:styles>')
                z.writestr("word/document.xml",f'<w:document xmlns:w="{w}"><w:body>{xml}</w:body></w:document>')
            r = cli(root,"audit-docx","--docx","a.docx")
            groups = [h for h in r["editorial_review"]["提示"] if h["类别"]=="outline_list"]
            self.assertEqual([(h["段"],h["结束段"]) for h in groups],[(2,4),(8,8)])

    @unittest.skipUnless(shutil.which("pandoc"),"optional Pandoc")
    def test_export(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root/"a.md").write_text("## 现有研究不足\n\n"+numbered(sep="\n\n"),encoding="utf8")
            r=cli(root,"export-docx","--md","a.md","--target","a.docx")
            self.assertTrue(r["success"])
            for out in (r,cli(root,"audit-docx","--docx","a.docx")):
                self.assertEqual(out["editorial_review"]["结构复核"]["组数"],1)


class Windows(unittest.TestCase):
    def test_snapshot(self):
        rows = {r["段号"]:r for r in public.table("paragraphs.csv")}
        spans = list(public.table("discourse.csv"))
        self.assertEqual(len(spans),len(rows))
        self.assertEqual({r["段号"] for r in spans},set(rows))
        for item in spans:
            ids = item["同节连读段号"].split("|")
            mid = item["段号"]
            if not item["同节连读段号"]:
                self.assertFalse(item["论述线索"])
                continue
            self.assertIn(mid,ids)
            self.assertIn(len(ids),(2,3))
            for key in ids:
                self.assertEqual(rows[key]["用途"],"候选")
                for field in ["篇号","标准章节"]:
                    self.assertEqual(rows[key][field],rows[mid][field])
        for tag in discourse.TIPS:
            self.assertGreater(public.search(flow=tag)["匹配段数"],0)
        self.assertFalse(public.search(flow="自然段起笔",ci="Q4",include_readonly=True)["匹配段数"])

    def test_boundaries(self):
        def row(i):
            return dict(id=i,prev=i-1,next=i+1,standard="结果",section="结果",paper="A",blocked="",
                        raw="然而，试验结果表明，现有数据仍难以确定该材料的疲劳寿命。")
        a,b,c=map(row,[1,2,3])
        self.assertEqual(list(discourse.index([a,b,c]))[1][2],[1,2,3])
        for diff in [dict(blocked="评测"),dict(paper="B"),dict(section="方法"),dict(prev=None,next=None)]:
            for r,t,w in discourse.index([a,{**b,**diff},c]):
                self.assertFalse(t)
                self.assertLessEqual(len(w),1)
