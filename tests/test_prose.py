"""Only synthetic examples. No access to user manuscripts or local databases."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from xml.sax.saxutils import escape
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import prose_review as prose


def tags(s):
    return {f["类别"] for f in prose.review(prose.markdown_blocks(s))["提示"]}


def docx(path, paragraphs):
    xml = "".join(f"<w:p><w:r><w:t>{escape(s)}</w:t></w:r></w:p>" for s in paragraphs)
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("word/document.xml",
                   '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                   f'<w:body>{xml}</w:body></w:document>')


class ProseTests(unittest.TestCase):
    def test_comparisons(self):
        for raw, edited in [
            ("独立测试集上的误差为8%。训练集上的误差进一步降至5%。",
             "独立测试集和训练集上的误差分别为8%和5%。"),
            ("仿真时延为12 ms，现场测试时进一步降至9 ms。",
             "两种方法在同一测试集上的误差由8%降至5%。"),
            ("室内试验的损失率为12%，现场测量时进一步降低了3个百分点。",
             "两组在相同的室内条件下测得的损失率分别为12%和9%。"),
        ]:
            self.assertIn("comparison_basis", tags(raw))
            self.assertNotIn("comparison_basis", tags(edited))

    def test_clauses(self):
        for code, raw, edited in [
            ("comparison_object", "加固试件的承载力优于未加固试件。", "加固试件的承载力高于未加固试件的承载力。"),
            ("empty_intro", "通过对各组数据的对比分析可以发现温度上升。", "各组温度均升高。"),
            ("modifier_chain", "分析了装置的传感器的输出信号的频谱。", "分析了传感器输出信号的频谱。"),
            ("fragment", "线路容量有限。它无法满足高峰用电需求。", "受容量限制，线路无法满足高峰用电需求。"),
            ("double_negative", "没有不低于阈值的测点。", "各测点的读数均低于阈值。"),
            ("evidence_scope", "相关性分析证明降水导致了流量增加。", "降水量与流量呈正相关。"),
            ("promotion", "仅增加一层涂层，便使渗透率降低。", "增加一层涂层后，渗透率降低。"),
            ("repeated_start", "本文测量电压。本文记录电流。本文计算功率。", "测量电压和电流，据此计算功率。"),
            ("template", "研究揭示了关键机理。", "粗糙度随进给量增大而增加。"),
            ("ambiguous_reference", "测得厚度和质量。其降至原值的一半。", "厚度降至原值的一半。"),
        ]:
            with self.subTest(code=code):
                self.assertIn(code, tags(raw))
                self.assertNotIn(code, tags(edited))

    def test_paragraph_and_sentence_are_independent(self):
        lines = ["各测点的温度与参考值接近，测点按离入口的距离编号，编号与图中的横坐标依次对应。" for _ in range(9)]
        passage = "结果显示，" + "".join(lines) + "然而，边界条件仍需验证。"
        self.assertIn("paragraph_focus", tags(passage))
        self.assertNotIn("clause_load", tags(passage))
        sentence = "，".join(x.rstrip("。") for x in lines[:3]) + "。"
        self.assertIn("clause_load",tags(sentence))
        self.assertNotIn("paragraph_focus",tags(sentence))

    def test_markdown_exclusions_and_wrapping(self):
        ignore = "仅增加一层涂层，便使渗透率降低。"
        fence = chr(96) * 3
        source = (f"# 结果\n{fence}text\n{ignore}\n{fence}\n|{ignore}|\n"
                  f"$$\n{ignore}\n$$\n\n独立测试集上的误差为8%。\n"
                  f"训练集上的误差进一步降至5%。\n\n## 参考文献\n{ignore}")
        findings = prose.review(prose.markdown_blocks(source))["提示"]
        self.assertNotIn("promotion", tags(source))
        self.assertEqual(next(f["行"] for f in findings if f["类别"]=="comparison_basis"), 10)

    def test_change_signals(self):
        x = "温差可能与厚度有关[1]。测得温差不超过 4 ℃。"
        y = "厚度显著影响温差[2]。平均温差超过 4 %。"
        items = prose.compare(x,y)["需复核"]
        self.assertIn("可能",items["限定与否定"]["原稿多出"])
        self.assertIn("显著",items["推断强度"]["修订稿多出"])
        self.assertIn("平均",items["指标与证据"]["修订稿多出"])
        self.assertIn("4℃",items["数值与单位"]["原稿多出"])
        self.assertIn("[1]",items["引文标记"]["原稿多出"])
        self.assertFalse(prose.compare(x,x.replace("4 ℃","4℃"))["需复核"])

    def test_reordered_results_and_technical_terms(self):
        a = "两组流量分别为 4 L/s 和 6 L/s。"
        b = "两组流量分别为 6 L/s 和 4 L/s。"
        self.assertIn("顺序变化",prose.compare(a,b)["需复核"]["数值与单位"])
        changed = prose.compare("预测未来需求并施加约束。","估计需求。")["需复核"]
        self.assertNotIn("限定与否定",changed)
        self.assertIn("预测",changed["指标与证据"]["原稿多出"])
        self.assertFalse(tags("对试样进行了三点弯曲试验，测量跨中挠度。"))

    def test_lint_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base/"before.md").write_text("时延为 5 ms。",encoding="utf-8")
            (base/"after.md").write_text("平均时延为 5 ms。",encoding="utf-8")
            result = subprocess.check_output(
                [sys.executable,"-X","utf8",str(ROOT/"scripts/corpus_bridge.py"),
                 "lint","after.md","--before","before.md"],cwd=tmp)
            self.assertIn("指标与证据",json.loads(result)["改稿对照"]["需复核"])

    def test_audit_parity(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            sentences = ["计算有限元节点的位移。", "对试样进行了三点弯曲试验。",
                         "试件上表面温度保持不变。", "模型估计了用电需求。",
                         "仅牺牲少量带宽，便使误码率下降。"]
            (base/"sample.md").write_text("\n\n".join(sentences),encoding="utf-8")
            docx(base/"sample.docx",sentences)
            (base/"ban.json").write_text('[{"pattern":"带宽"}]',encoding="utf-8")
            for ext in ("md","docx"):
                for opts in ([],["--strict-style"],["--custom-ban","ban.json"]):
                    with self.subTest(ext=ext,opts=opts):
                        run = subprocess.run([sys.executable,"-X","utf8",str(ROOT/"scripts/thesis_audit.py"),
                            "audit-"+ext,"--"+ext,"sample."+ext,"--output","out.json",*opts],
                            cwd=base,capture_output=True)
                        self.assertEqual(run.returncode,int(bool(opts)),run.stderr)
                        report=json.loads((base/"out.json").read_text(encoding="utf-8"))
                        self.assertEqual(report["passed"],not opts)
                        self.assertIn("promotion",{f["类别"] for f in report["editorial_review"]["提示"]})


if __name__ == "__main__":
    unittest.main()
