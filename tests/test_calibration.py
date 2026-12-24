"""Synthetic engineering prose only. No private manuscripts or external services."""
from pathlib import Path
from types import SimpleNamespace
import json
import sys
import subprocess
import tempfile
import unittest
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import outline_review as outline
import prose_review as prose
import academic_prose_calibration as cal
import public_corpus as public
import natural_chinese_prose as zh


def scan(s,section="",allow=False):
    return outline.attach(prose.review(prose.markdown_blocks(s)), outline.markdown(s),
                          SimpleNamespace(section=section,allow_lists=allow))


def codes(s,**kw):
    return {h["类别"] for h in scan(s,**kw)["提示"]}


class Editing(unittest.TestCase):
    def test_syntax(self):
        for s,code in [
            ("多负荷水平下输配电系统末端节点电压偏差的动态监测与评价仍需调整。","dense_modifiers"),
            ("开展高温复合材料耐磨性能的系统分析工作。","action_to_noun"),
            ("拟统筹推进水处理设备的试运行。","project_register"),
            ("将电源诊断作为辅助分支汇入性能评价。","project_register"),
            ("遗憾的是，仅在低流量下测得稳定信号。","self_assessment"),
            ("至少采集 15 至 30 组声压数据。","ambiguous_range"),
            ("加入缓冲层后，峰值下降。该结果为后续研究提供了重要的理论依据。","low_increment")]:
            with self.subTest(s=s):
                self.assertIn(code,codes(s))

    def test_parallel(self):
        for s in [
            "首先是调度精度问题。其次是系统时延问题。再次是兼容问题。",
            "在理论层面，阐明流动机理。\n\n在应用层面，优化管路布置。",
            "在供电环节，采集电压。\n\n在用电环节，分析损耗。"]:
            self.assertIn("outline_parallel",codes(s))
        self.assertNotIn("outline_parallel",codes("首先，设置流量。其次，记录读数。再次，重复测量。"))

    def test_preserve(self):
        for s in [
            "采用高效液相色谱串联质谱法测定样品浓度。",
            "通过控制支路电流，抑制母线电压波动。",
            "该结论仅在低压区成立。模型未通过高温试验。",
            "甲组和乙组的热效率分别为 74% 和 76%，相差 2 个百分点。",
            "供电支路汇入母线。跨接线连接两个节点。",
            "计算一阶导数。再次测量同一样品。"]:
            with self.subTest(s=s):
                self.assertEqual(list(zh.review([(1,"",s)],"行")),[])
        self.assertFalse(scan("## 预期研究成果\n（1）算法。\n（2）程序。\n（3）数据集。")["结构复核"]["组数"])
        self.assertFalse(scan("## 试验步骤\n1. 加载。\n2. 读数。\n3. 卸载。")["结构复核"]["组数"])

    def test_section_pairs(self):
        a="## 研究内容\n分析不同工况下冷水机组的能耗变化规律。"
        b="## 创新点\n探究不同条件下冷水机组的耗电量变化规律。"
        r=scan(a+"\n"+b)
        pair,=[h for h in r["提示"] if h["类别"]=="section_overlap"]
        self.assertEqual((pair["对照行"],pair["行"]),(2,4))
        for other in [b.replace("创新点","研究内容"),b.replace("变化规律","下降了 6%"),
                      b.replace("探究","未探究"),"## 结论\n根据冷水机组试验结果更新换热器设计参数。"]:
            self.assertNotIn("section_overlap",codes(a+"\n"+other))

    def test_evidence(self):
        s="人工标注与自动识别结果的一致率为 93%。\n\n识别规则尚未统一，拟重新核对人工标注与自动识别结果。"
        self.assertIn("agreement_scope",codes(s))
        self.assertNotIn("agreement_scope",codes(s.splitlines()[0]))
        self.assertIn("agreement_scope",codes("标注一致率达95%，证明了模型准确性。"))
        self.assertNotIn("agreement_scope",codes("相同配置下两台仪表的一致率为98%。\n\n接口标准尚未统一。"))

    def test_exclusions(self):
        s="拟统筹推进云平台建设。"
        text=f"~~~\n{s}\n~~~\n|{s}|\n> {s}\n## 参考文献\n{s}"
        self.assertNotIn("project_register",codes(text))

    def test_docx(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)
            w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xml='<w:p><w:pPr><w:outlineLvl w:val="1"/></w:pPr><w:r><w:t>结果与讨论</w:t></w:r></w:p>'
            xml+='<w:p><w:r><w:t>首先是材料。其次是设备。再次是工艺。</w:t></w:r></w:p>'
            xml+='<w:p><w:r><w:t>后续统筹推进车间试验。</w:t></w:r></w:p>'
            with ZipFile(path/"draft.docx","w") as z:
                z.writestr("word/document.xml",f'<w:document xmlns:w="{w}"><w:body>{xml}</w:body></w:document>')
            subprocess.run([sys.executable,"-X","utf8",str(ROOT/"scripts/thesis_audit.py"),"audit-docx",
                            "--docx","draft.docx","--output","report.json"],check=True,cwd=d,capture_output=True)
            report=json.loads((path/"report.json").read_text(encoding="utf8"))["editorial_review"]
            self.assertTrue(report["语体校准"]["章节"]["结果与讨论"]["参考篇数"])
            self.assertIn(("outline_parallel",2),[(h["类别"],h["段"]) for h in report["提示"]])
            self.assertIn(("project_register",3),[(h["类别"],h["段"]) for h in report["提示"]])


class Profiles(unittest.TestCase):
    def test_public(self):
        rows=cal.public()
        permitted={r["段号"] for r in public.table("paragraphs.csv") if r["用途"]=="候选"}
        self.assertEqual({r["段号"] for r in rows},permitted)
        self.assertEqual(len(rows),len(permitted))
        self.assertEqual(len(cal.TIPS),12)
        for k in cal.TIPS:
            self.assertTrue(public.search(style=k)["匹配段数"])
        self.assertFalse(public.search(style="动词使用",ci="Q3",include_readonly=True)["匹配段数"])

    def test_sample_size_and_sections(self):
        self.assertNotIn("优先对照",cal.compare(["测量声压。"],cal.public()))
        self.assertNotIn("章节",scan("## 经费预算\n采购仪器。")["语体校准"])
        self.assertIn("结果与讨论",scan("## 结果与讨论\n电流逐渐减小。")["语体校准"]["章节"])

    def test_local(self):
        def row(i):
            return dict(id=i,prev=i-1,next=i+1,standard="结果",section="结果",paper="P",ci="Q1",blocked="",
                        raw="测量墙体温度。墙体温度随日照时间增加而升高。")
        rows=[row(1),row(2),dict(row(3),blocked="只读"),dict(row(4),section="结论",standard="结论")]
        args=SimpleNamespace(section="结果",style="动词使用",q1=True,text=False,limit=3)
        result=cal.reference(rows,args,[])
        self.assertEqual(result["参考"]["段数"],2)
        self.assertNotIn("原段",result["仅定位"][0])
        args.text=True
        self.assertEqual(len(cal.reference(rows,args,[])["本地原段"][0]["原段"]),2)
        args.style="评价性措辞"
        r=cal.reference(rows,args,[])
        self.assertEqual((r["命中段数"],r["参考"]["段数"]),(0,2))
