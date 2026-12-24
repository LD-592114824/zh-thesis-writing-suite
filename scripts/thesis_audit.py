#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""
Reusable CLI toolkit for zh-thesis-writing-suite.

Subcommands:
  - extract-comments : Extract Word (.docx) comments with anchor paragraphs.
  - audit-md         : Audit Markdown thesis/proposal/review against Five-Skill rules.
  - export-docx      : Backup target .docx, export via Pandoc (OMML equations), handle Word lock safely.
  - audit-docx       : Verify exported .docx XML structure, OMML equations, and zero-regression rules.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any

if __package__:
    from . import prose_review, outline_review
else:
    import prose_review, outline_review


BUILTIN_RULES: list[tuple[str, str, str]] = [
    ("B1_first_person_plural", "第一人称复数(我们)", r"我们"),
    ("B2_B25_self_ref_chapter", "禁止表述(本研究/章节X/第X章阿拉伯数字)", r"本研究|章节[一二三四五六七八九]|第\s*[1-9]\s*章"),
    ("A2_ai_fillers", "AI填充过渡词(此外/值得注意的是/需要指出的是/综上所述/由此可见/总而言之)", r"此外|值得注意的是|需要指出的是|综上所述|由此可见|总而言之"),
    ("A3_not_only_but_also", "AI递进模板(不仅……而且/更是……)", r"不仅.{0,30}(?:而且|更是)"),
    ("R4_first_second_last", "机械三段列举(首先/其次/最后连用)", r"首先.{0,120}其次.{0,120}最后"),
    ("R7_vague_verbs", "笼统虚化动词(进行了/开展了/做了分析/做了研究)", r"进行了|开展了|做了分析|做了研究"),
    ("A6_B20_hype_ending", "夸大或空洞升华套话", r"铺平了道路|开创了新范式|革命性的|里程碑|填补.{0,6}空白|奠定了.{0,6}基础|具有重要意义"),
    ("B7_relative_fig_tbl_ref", "相对位置图表引用(上图/下图/上表/下表)", r"上图|下图|上表|下表|如下图所示|如下表所示"),
    ("Arrow_chain", "正文箭头符号(→)", r"→"),
    ("Em_dash", "破折号(——)", r"——"),
    ("Bold_bullets", "AI风格加粗项目符号列表", r"^\s*(?:[-*]|\d+\.)\s+\*\*"),
    ("Non_control_closed_loop", "非控制语境滥用闭环", r"(?:研究|验证|技术|工程|实证)闭环"),
    (
        "Colloquial_speech",
        "日常口语/口水话",
        r"得多|清楚|硬条件|硬性|绕开|做法|压低|外挂|错根|上一拍|留足|最后关口|跑通|就必须|更要|便将|极易爆发|爆发的|暴露出|捷径|尚缺(?!乏)|可以看到|很(?:大|小|高|低|难|易|容易|快|慢|多|少|强|弱)|非常|搞|弄|踩坑|打通|吃掉|兜底|托底|把关|直接把|拿来|几乎|差不多|基本上|补齐|不过，",
    ),
    (
        "Engineering_report_tone",
        "工程汇报/项目书口吻",
        r"详见独立提交|工作范围|考核指标|定版|泛化审计|联调|验收|交付|汇报|本人|攻关|代码包|落地|需求|排期|节点",
    ),
]


def _blocking_rules(strict_style: bool, allow_lists=False):
    """Retain the historical checks on request. User bans always apply separately."""
    for code, desc, pattern in BUILTIN_RULES:
        if not strict_style:
            if allow_lists and code == "Bold_bullets":
                continue
            if code in {"A2_ai_fillers", "A3_not_only_but_also", "R4_first_second_last",
                        "R7_vague_verbs", "Non_control_closed_loop"}:
                continue
            if code == "Engineering_report_tone":
                pattern = r"详见独立提交|定版|泛化审计|汇报|本人|攻关|代码包|排期|阶段验收|项目交付|完成联调|工程落地"
            if code == "Colloquial_speech":
                # Avoid altering technical expressions such as 逼近、几乎处处、硬性约束.
                pattern = r"(?<!获)(?<!取)(?<!测)(?<!求)得多(?!个|组|种|项|条|次|维|层|点|路|通道)|硬条件|留足|最后关口|跑通|更要|便将|极易爆发|爆发的|尚缺(?!乏)|可以看到|很(?:大|小|高|低|难|易|容易|快|慢|多|少|强|弱)|非常(?!规)|搞|弄|踩坑|打通|吃掉|兜底|托底|把关|直接把|拿来|差不多|基本上|不过，"
            if code == "B7_relative_fig_tbl_ref":
                pattern = r"上图(?!像)|下图(?!像)|[上下]表(?!面|层|皮|现|达|征|述)"
        yield code, desc, pattern


def _is_allowed_cn_paren(inner: str) -> bool:
    """Allow only legitimate Chinese-thesis full-width parentheses in prose:
    - explicit template metadata placeholders (待填写 / 学术学位 / 专业学位)
    - pure English terminology or acronym definitions with no Chinese text
      (e.g. 'Magnetorheological Damper, MRD', 'BW-PINN', 'Deep Signature')
    Flag all explanatory/numeric/clause/figure-ref parenthetical stuffing.
    """
    s = inner.strip()
    if s in {"待填写", "学术学位", "专业学位"}:
        return True
    if not re.search(r"[\u4e00-\u9fff]", s):
        cleaned = re.sub(r"\$[^$]*\$", "", s)
        cleaned = re.sub(
            r"\b(?:ms|mm|cm|m|Hz|kHz|MHz|N|A|V|W|s|J|Pa|MPa|m/s|A/s|mm/s)\b",
            "",
            cleaned,
        )
        if re.search(r"[A-Za-z]{2,}", cleaned):
            return True
    return False


def _find_parenthetical_stuffing(lines_with_ids: list[tuple[int, str]], strict=False) -> list[dict[str, Any]]:
    hits: list[dict[str, Any]] = []
    for idx, text in lines_with_ids:
        for m in re.finditer(r"（([^）]+)）", text):
            # Leading numerals belong to structure review. Preserve the legacy check on request.
            if (not strict and re.fullmatch(outline_review.NUM, m[1].strip())
                    and re.search(r"(?:^|[\n。！？；])[\s*]*$", text[:m.start()])):
                continue
            if not _is_allowed_cn_paren(m.group(1)):
                hits.append({"location": idx, "token": m.group(0), "snippet": text.strip()[:140]})
    return hits


def _is_allowed_table_cn_paren(inner: str) -> bool:
    """Allow only compact units or explicit TBD placeholders inside table cells."""
    s = inner.strip()
    if "待填" in s:
        return True
    if s in {"元", "万元", "千元", "个", "条", "组", "次", "项", "%", "N", "A", "V", "W", "Hz", "kHz", "ms", "s", "mm", "m", "m/s", "A/s", "mm/s"}:
        return True
    return False


def _find_table_parenthetical_stuffing(cells_with_ids: list[tuple[Any, str]]) -> list[dict[str, Any]]:
    hits: list[dict[str, Any]] = []
    for loc, text in cells_with_ids:
        for m in re.finditer(r"（([^）]+)）", text):
            if not _is_allowed_table_cn_paren(m.group(1)):
                hits.append({"location": loc, "token": m.group(0), "snippet": text.strip()[:140]})
    return hits


def _write_json(output_path: Path, payload: dict[str, Any]) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _load_custom_ban(path: str | None) -> list[tuple[str, str, str]]:
    if not path:
        return []
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    rules: list[tuple[str, str, str]] = []
    if not isinstance(raw, list):
        raise ValueError("--custom-ban JSON must be a list of {label, pattern, [note]} objects.")
    for idx, item in enumerate(raw, 1):
        label = str(item.get("label") or f"custom_{idx}")
        pattern = str(item["pattern"])
        note = str(item.get("note") or label)
        rules.append((f"Custom_{idx}_{label}", note, pattern))
    return rules


def _split_body_and_refs(text: str, refs_heading: str | None) -> tuple[str, str]:
    if refs_heading:
        idx = text.find(refs_heading)
        if idx != -1:
            return text[:idx], text[idx:]
    m = re.search(r"^#{1,6}\s*(?:\d+\.?\s*)?(?:参考文献|References|Bibliography)\s*$", text, re.M | re.I)
    if m:
        return text[: m.start()], text[m.start() :]
    return text, ""


def cmd_extract_comments(args: argparse.Namespace) -> int:
    docx_path = Path(args.docx)
    out_path = Path(args.output)
    if not docx_path.exists():
        print(f"ERROR: DOCX not found: {docx_path}", file=sys.stderr)
        return 1

    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    with zipfile.ZipFile(docx_path) as zf:
        if "word/comments.xml" not in zf.namelist():
            payload = {"docx": str(docx_path), "comment_count": 0, "comments": []}
            _write_json(out_path, payload)
            print(f"Success! 0 comments found. Report written to: {out_path}")
            return 0
        comments_root = ET.fromstring(zf.read("word/comments.xml"))
        doc_root = ET.fromstring(zf.read("word/document.xml"))

    # Map comment id -> anchor paragraph index, paragraph text, and commented span text
    anchor_map: dict[str, dict[str, Any]] = {}
    for p_idx, p in enumerate(doc_root.findall(".//w:p", ns), 1):
        p_text = "".join(t.text for t in p.findall(".//w:t", ns) if t.text)
        active_ids: set[str] = set()
        spans: dict[str, list[str]] = {}
        for elem in p.iter():
            tag = elem.tag.split("}")[-1]
            cid = elem.attrib.get(f"{{{ns['w']}}}id")
            if tag == "commentRangeStart" and cid is not None:
                active_ids.add(cid)
                spans.setdefault(cid, [])
            elif tag == "commentRangeEnd" and cid is not None:
                active_ids.discard(cid)
            elif tag == "t" and elem.text:
                for aid in active_ids:
                    spans.setdefault(aid, []).append(elem.text)
            elif tag == "commentReference" and cid is not None:
                anchor_map.setdefault(
                    cid,
                    {
                        "paragraph_index": p_idx,
                        "paragraph_text": p_text,
                        "anchored_text": "".join(spans.get(cid, [])),
                    },
                )
        for cid, chunks in spans.items():
            anchor_map.setdefault(
                cid,
                {
                    "paragraph_index": p_idx,
                    "paragraph_text": p_text,
                    "anchored_text": "".join(chunks),
                },
            )

    comments: list[dict[str, Any]] = []
    for c in comments_root.findall(".//w:comment", ns):
        cid = c.attrib.get(f"{{{ns['w']}}}id", "")
        author = c.attrib.get(f"{{{ns['w']}}}author", "")
        date = c.attrib.get(f"{{{ns['w']}}}date", "")
        c_text = "".join(t.text for t in c.findall(".//w:t", ns) if t.text).strip()
        anchor = anchor_map.get(cid, {})
        comments.append(
            {
                "id": cid,
                "author": author,
                "date": date,
                "comment": c_text,
                "paragraph_index": anchor.get("paragraph_index"),
                "anchored_text": anchor.get("anchored_text", ""),
                "paragraph_text": anchor.get("paragraph_text", ""),
            }
        )

    payload = {
        "docx": str(docx_path),
        "comment_count": len(comments),
        "comments": comments,
    }
    _write_json(out_path, payload)
    print(f"Success! Extracted {len(comments)} comment(s). Report written to: {out_path}")
    return 0


def cmd_audit_md(args: argparse.Namespace) -> int:
    md_path = Path(args.md)
    out_path = Path(args.output)
    if not md_path.exists():
        print(f"ERROR: Markdown file not found: {md_path}", file=sys.stderr)
        return 1

    text = md_path.read_text(encoding="utf-8-sig")
    body, refs = _split_body_and_refs(text, args.refs_heading)
    all_rules = list(_blocking_rules(args.strict_style, args.allow_lists)) + _load_custom_ban(args.custom_ban)

    lines = body.splitlines()
    rule_results: list[dict[str, Any]] = []
    blocking_total = 0
    for code, desc, pattern in all_rules:
        hits = []
        for ln, line in enumerate(lines, 1):
            if re.search(pattern, line):
                hits.append({"line": ln, "snippet": line.strip()[:140]})
        blocking_total += len(hits)
        rule_results.append(
            {
                "code": code,
                "description": desc,
                "count": len(hits),
                "hits": hits,
            }
        )

    # Prose parenthetical stuffing audit (ban AI-style explanatory （...） in prose)
    prose_numbered = [
        (ln, line)
        for ln, line in enumerate(lines, 1)
        if line.strip()
        and not line.lstrip().startswith(("#", "|", ">", "$$", "**图", "*Fig", "**表", "*Table", "```", "!["))
        and "\\qquad" not in line
    ]
    paren_hits = _find_parenthetical_stuffing(prose_numbered, args.strict_style)
    blocking_total += len(paren_hits)
    rule_results.append(
        {
            "code": "Prose_parenthetical_stuffing",
            "description": "正文AI风格括号插注(非英文术语/缩略语定义的全角括号补充)",
            "count": len(paren_hits),
            "hits": [{"line": h["location"], "token": h["token"], "snippet": h["snippet"]} for h in paren_hits],
        }
    )

    # Table cell parenthetical stuffing audit (ban AI-style explanatory （...） in Markdown tables)
    tbl_numbered = [
        (ln, line)
        for ln, line in enumerate(lines, 1)
        if line.lstrip().startswith("|") and not re.match(r"^\|\s*[-:|\s]+\|$", line.strip())
    ]
    tbl_paren_hits = _find_table_parenthetical_stuffing(tbl_numbered)
    blocking_total += len(tbl_paren_hits)
    rule_results.append(
        {
            "code": "Table_parenthetical_stuffing",
            "description": "表格单元格AI风格括号补充(非计量单位/待填标记的全角括号)",
            "count": len(tbl_paren_hits),
            "hits": [{"line": h["location"], "token": h["token"], "snippet": h["snippet"]} for h in tbl_paren_hits],
        }
    )

    # Caption punctuation check: allow standard subfigure format "大标题：(a)子标题1；(b)子标题2",
    # flag trailing periods, stray punctuation, and ANY full-width parentheses （...） anywhere in caption
    figs = re.findall(r"^\*\*(图\s*\d+\.\d+)\s+([^\*]+)\*\*", body, re.M)
    tbls = re.findall(r"^\*\*(表\s*\d+\.\d+)\s+([^\*]+)\*\*", body, re.M)
    bad_captions = []
    for k, t in figs + tbls:
        t_strip = t.strip()
        if t_strip.endswith(("。", ".", "；", ";", "，", ",")):
            bad_captions.append({"id": k, "title": t_strip})
        elif re.search(r"[（）]", t_strip):
            bad_captions.append({"id": k, "title": t_strip})
        elif "：(a)" in t_strip:
            main_part = t_strip.split("：(a)", 1)[0]
            if re.search(r"[。，；：]", main_part):
                bad_captions.append({"id": k, "title": t_strip})
        elif re.search(r"[。，；：、()]", t_strip):
            bad_captions.append({"id": k, "title": t_strip})
    blocking_total += len(bad_captions)

    # Equation numbering check (flag \tag{} usage which Pandoc strips in docx)
    pandoc_unsafe_tags = [
        {"line": ln, "snippet": line.strip()[:120]}
        for ln, line in enumerate(lines, 1)
        if r"\tag{" in line
    ]
    blocking_total += len(pandoc_unsafe_tags)
    numbered_eqs = re.findall(r"([,.]?)\s*\\qquad\s*\((\d+\.\d+)\)", body)

    # Sentence length & rhythm diagnostic (PROSE022 style + short/medium/long mix)
    max_len = args.max_sent_len
    prose_lines = [
        l
        for l in lines
        if l.strip()
        and not l.startswith(("#", "|", ">", "-", "$$", "**", "*", "```", "!["))
        and "\\qquad" not in l
        and "\\frac" not in l
        and "\\arg\\min" not in l
        and "\\mathcal" not in l
    ]
    sent_lengths: list[int] = []
    long_sents: list[dict[str, Any]] = []
    for l in prose_lines:
        for s in re.split(r"[。！？]", l):
            s_clean = re.sub(r"\$[^$]+\$|\[\d+[^\]]*\]|\s+", "", s)
            if len(s_clean) >= 5:
                sent_lengths.append(len(s_clean))
                if len(s_clean) >= max_len:
                    long_sents.append({"chars": len(s_clean), "preview": s.strip()[:90]})

    total_s = max(len(sent_lengths), 1)
    short_n = sum(1 for x in sent_lengths if x <= 35)
    med_n = sum(1 for x in sent_lengths if 35 < x <= 65)
    long_n = sum(1 for x in sent_lengths if 65 < x < max_len)
    over_n = len(long_sents)

    cjk_chars = len(re.findall(r"[\u4e00-\u9fff]", body))
    ref_entries = len(re.findall(r"^\[\d+\]\s+", refs, re.M))

    payload = {
        "markdown": str(md_path),
        "strict_style": args.strict_style,
        "editorial_review": outline_review.attach(
            prose_review.review(prose_review.markdown_blocks(body), max_len=max_len),
            outline_review.markdown(body), args),
        "body_cjk_chars": cjk_chars,
        "figures_count": len(figs),
        "tables_count": len(tbls),
        "numbered_equations": [{"punctuation": p, "number": n} for p, n in numbered_eqs],
        "references_count": ref_entries,
        "blocking_total": blocking_total,
        "passed": blocking_total == 0,
        "rules": rule_results,
        "bad_captions": bad_captions,
        "pandoc_unsafe_tag_equations": pandoc_unsafe_tags,
        "sentence_length_diagnostics": {
            "threshold_chars": max_len,
            "total_sentences": len(sent_lengths),
            "avg_chars": round(sum(sent_lengths) / total_s, 1),
            "rhythm_distribution": {
                "short_le_35": {"count": short_n, "pct": round(100 * short_n / total_s, 1)},
                "medium_36_65": {"count": med_n, "pct": round(100 * med_n / total_s, 1)},
                "long_66_84": {"count": long_n, "pct": round(100 * long_n / total_s, 1)},
                "over_threshold": {"count": over_n, "pct": round(100 * over_n / total_s, 1)},
            },
            "over_threshold_count": over_n,
            "over_threshold_samples": long_sents,
        },
    }
    _write_json(out_path, payload)
    status = "PASS" if blocking_total == 0 else f"FAIL ({blocking_total} blocking hits)"
    print(
        f"Audit {status} | CJK={cjk_chars} | Figs={len(figs)} | Tbls={len(tbls)} | "
        f"Eqs={len(numbered_eqs)} | Refs={ref_entries} | Report: {out_path}"
    )
    print(f"Editorial review: {payload['editorial_review']['提示数']} advisory findings (not blocking).")
    if blocking_total > 0 and not args.no_fail:
        return 1
    return 0


def _find_pandoc(explicit: str | None) -> str | None:
    if explicit and Path(explicit).exists():
        return explicit
    found = shutil.which("pandoc")
    if found:
        return found
    win_default = Path.home() / "AppData" / "Local" / "Pandoc" / "pandoc.exe"
    if win_default.exists():
        return str(win_default)
    return None


def cmd_export_docx(args: argparse.Namespace) -> int:
    md_path = Path(args.md)
    target_path = Path(args.target)
    out_path = Path(args.output)
    if not md_path.exists():
        print(f"ERROR: Markdown file not found: {md_path}", file=sys.stderr)
        return 1

    pandoc_exe = _find_pandoc(args.pandoc)
    if not pandoc_exe:
        print("ERROR: pandoc executable not found. Pass --pandoc or install Pandoc.", file=sys.stderr)
        return 1

    backup_path: str | None = None
    if target_path.exists() and args.backup_dir:
        bdir = Path(args.backup_dir)
        bdir.mkdir(parents=True, exist_ok=True)
        stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
        bfile = bdir / f"{target_path.stem}_backup_{stamp}{target_path.suffix}"
        shutil.copy2(target_path, bfile)
        backup_path = str(bfile)

    body = md_path.read_text(encoding="utf-8-sig")
    target_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_docx = Path(tmpdir) / "export.docx"
        cmd = [
            pandoc_exe,
            str(md_path),
            "-o",
            str(tmp_docx),
            "--from",
            "markdown+tex_math_dollars",
            "--standalone",
        ]
        if args.reference_doc:
            cmd.extend(["--reference-doc", str(args.reference_doc)])
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if proc.returncode != 0:
            payload = {
                "success": False,
                "pandoc": pandoc_exe,
                "returncode": proc.returncode,
                "stderr": proc.stderr,
            }
            _write_json(out_path, payload)
            print(f"ERROR: Pandoc failed (code {proc.returncode}). Details: {out_path}", file=sys.stderr)
            return 1

        locked_fallback = False
        lock_error = None
        written_path = target_path
        try:
            shutil.copy2(tmp_docx, target_path)
        except PermissionError as exc:
            locked_fallback = True
            lock_error = str(exc)
            written_path = target_path.with_name(f"{target_path.stem}_精修版{target_path.suffix}")
            shutil.copy2(tmp_docx, written_path)

    payload = {
        "success": True,
        "markdown": str(md_path),
        "editorial_review": outline_review.attach(
            prose_review.review(prose_review.markdown_blocks(body)),
            outline_review.markdown(body), args),
        "target_requested": str(target_path),
        "written_path": str(written_path),
        "size_bytes": written_path.stat().st_size,
        "backup_path": backup_path,
        "locked_fallback": locked_fallback,
        "lock_error": lock_error,
        "pandoc": pandoc_exe,
    }
    _write_json(out_path, payload)
    mode_msg = "WRITTEN_FALLBACK (target locked by Word)" if locked_fallback else "OVERWRITTEN"
    print(f"Success! {mode_msg}: {written_path} ({written_path.stat().st_size} bytes). Report: {out_path}")
    return 0


def cmd_audit_docx(args: argparse.Namespace) -> int:
    docx_path = Path(args.docx)
    out_path = Path(args.output)
    if not docx_path.exists():
        print(f"ERROR: DOCX file not found: {docx_path}", file=sys.stderr)
        return 1

    ns = {
        "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
        "m": "http://schemas.openxmlformats.org/officeDocument/2006/math",
    }
    with zipfile.ZipFile(docx_path) as zf:
        root = ET.fromstring(zf.read("word/document.xml"))
        styles = {}
        if "word/styles.xml" in zf.namelist():
            w = "{"+ns["w"]+"}"
            for st in ET.fromstring(zf.read("word/styles.xml")).findall("w:style", ns):
                key = st.get(w+"styleId","")
                name, num = st.find("w:name",ns), st.find("w:pPr/w:numPr/w:numId",ns)
                styles[key] = (name.get(w+"val",key) if name is not None else key,
                               num is not None and num.get(w+"val")!="0")

    paras: list[tuple[str, str]] = []
    for p in root.findall(".//w:p", ns):
        texts = [t.text for t in p.findall(".//w:t", ns) if t.text]
        mtexts = [t.text for t in p.findall(".//m:t", ns) if t.text]
        paras.append(("".join(texts), "".join(mtexts)))

    # Locate the actual bibliography heading (last matching heading followed by [1], never TOC entry)
    ref_start_idx: int | None = None
    for idx, (t, _) in enumerate(paras):
        if re.match(r"^(?:\d+\s+)?参考文献$", t.strip()):
            lookahead = [paras[j][0].strip() for j in range(idx + 1, min(idx + 5, len(paras)))]
            if any(re.match(r"^\[1\]\s+", line) for line in lookahead):
                ref_start_idx = idx

    if ref_start_idx is None:
        # Also handle author-year bibliographies. Prefer the last heading over a TOC entry.
        for idx, (t, _) in enumerate(paras):
            if prose_review.BIB.fullmatch(t.strip()):
                ref_start_idx = idx
    if ref_start_idx is not None:
        body_paras = paras[:ref_start_idx]
        ref_paras = [t.strip() for t, _ in paras[ref_start_idx + 1 :] if re.match(r"^\[\d+\]\s+", t.strip())]
    else:
        body_paras = paras
        ref_paras = [t.strip() for t, _ in paras if re.match(r"^\[\d+\]\s+", t.strip())]

    body_text = "\n".join(t for t, _ in body_paras)
    omml_numbered = [
        mt.strip()
        for _, mt in body_paras
        if mt.strip() and re.search(r"\(\d+\.\d+\)", mt)
    ]
    tbl_nodes = root.findall(".//w:tbl", ns)
    fig_caps = [t.strip() for t, _ in body_paras if re.match(r"^图\s*\d+\.\d+\s+", t.strip())]
    tbl_caps = [t.strip() for t, _ in body_paras if re.match(r"^表\s*\d+\.\d+\s+", t.strip())]

    # Check key regression rules on DOCX body paragraphs
    docx_rules = [r for r in _blocking_rules(args.strict_style, args.allow_lists) if r[0] != "Bold_bullets"] + _load_custom_ban(args.custom_ban)
    rule_hits: list[dict[str, Any]] = []
    blocking_total = 0
    for code, desc, pattern in docx_rules:
        matches = []
        for idx, (t, _) in enumerate(body_paras, 1):
            if re.search(pattern, t):
                matches.append({"paragraph": idx, "snippet": t.strip()[:140]})
        blocking_total += len(matches)
        if matches:
            rule_hits.append({"code": code, "description": desc, "count": len(matches), "hits": matches})

    # Prose parenthetical stuffing audit on top-level DOCX body prose paragraphs (skip tables, captions, placeholders, cover)
    tbl_p_ids = {id(p) for tbl in tbl_nodes for p in tbl.findall(".//w:p", ns)}
    all_p_elems = root.findall(".//w:p", ns)
    body_p_elems = all_p_elems[:ref_start_idx] if ref_start_idx is not None else all_p_elems
    docx_prose_numbered: list[tuple[int, str]] = []
    for idx, p_el in enumerate(body_p_elems, 1):
        if id(p_el) in tbl_p_ids:
            continue
        w_uri = "{" + ns["w"] + "}"
        t = "".join(x.text or "" if x.tag == w_uri+"t" else "\n"
                    for x in p_el.iter() if x.tag in (w_uri+"t",w_uri+"br",w_uri+"cr")).strip()
        if not t or idx <= 3:
            continue
        if re.match(r"^(?:图|表|Fig\.|Table)\s*\d+", t) or t.startswith("[插图占位"):
            continue
        docx_prose_numbered.append((idx, t))
    docx_paren_hits = _find_parenthetical_stuffing(docx_prose_numbered, args.strict_style)
    blocking_total += len(docx_paren_hits)
    if docx_paren_hits:
        rule_hits.append(
            {
                "code": "Prose_parenthetical_stuffing",
                "description": "正文AI风格括号插注(非英文术语/缩略语定义的全角括号补充)",
                "count": len(docx_paren_hits),
                "hits": [{"paragraph": h["location"], "token": h["token"], "snippet": h["snippet"]} for h in docx_paren_hits],
            }
        )

    # Table cell parenthetical stuffing audit on DOCX XML tables
    docx_tbl_cells: list[tuple[str, str]] = []
    for ti, tbl in enumerate(tbl_nodes, 1):
        for ri, tr in enumerate(tbl.findall("w:tr", ns), 1):
            for ci, tc in enumerate(tr.findall("w:tc", ns), 1):
                cell_txt = "".join(x.text for x in tc.findall(".//w:t", ns) if x.text).strip()
                if cell_txt:
                    docx_tbl_cells.append((f"T{ti}R{ri}C{ci}", cell_txt))
    docx_tbl_paren_hits = _find_table_parenthetical_stuffing(docx_tbl_cells)
    blocking_total += len(docx_tbl_paren_hits)
    if docx_tbl_paren_hits:
        rule_hits.append(
            {
                "code": "Table_parenthetical_stuffing",
                "description": "表格单元格AI风格括号补充(非计量单位/待填标记的全角括号)",
                "count": len(docx_tbl_paren_hits),
                "hits": [{"cell": h["location"], "token": h["token"], "snippet": h["snippet"]} for h in docx_tbl_paren_hits],
            }
        )

    # Caption full-width parentheses audit on DOCX figure/table captions
    bad_docx_caps = [
        {"caption": c[:120]}
        for c in fig_caps + tbl_caps
        if re.search(r"[（）]", c)
    ]
    blocking_total += len(bad_docx_caps)
    if bad_docx_caps:
        rule_hits.append(
            {
                "code": "Caption_fullwidth_parens",
                "description": "图表标题中禁止出现全角括号(含子标题内部)",
                "count": len(bad_docx_caps),
                "hits": bad_docx_caps,
            }
        )

    expectation_errors: list[str] = []
    if args.expect_figs is not None and len(fig_caps) != args.expect_figs:
        expectation_errors.append(f"Expected {args.expect_figs} figure captions, got {len(fig_caps)}")
    if args.expect_tables is not None and len(tbl_nodes) != args.expect_tables:
        expectation_errors.append(f"Expected {args.expect_tables} tables, got {len(tbl_nodes)}")
    if args.expect_eqs is not None and len(omml_numbered) != args.expect_eqs:
        expectation_errors.append(f"Expected {args.expect_eqs} numbered OMML equations, got {len(omml_numbered)}")
    if args.expect_refs is not None and len(ref_paras) != args.expect_refs:
        expectation_errors.append(f"Expected {args.expect_refs} references, got {len(ref_paras)}")
    blocking_total += len(expectation_errors)

    payload = {
        "docx": str(docx_path),
        "size_bytes": docx_path.stat().st_size,
        "strict_style": args.strict_style,
        "editorial_review": outline_review.attach(
            prose_review.review(prose_review.word_blocks(body_p_elems, tbl_p_ids, ns), location="段"),
            outline_review.word(body_p_elems, tbl_p_ids, ns, styles), args, "段"),
        "tables_xml_count": len(tbl_nodes),
        "table_captions_count": len(tbl_caps),
        "figure_captions_count": len(fig_caps),
        "numbered_omml_equations_count": len(omml_numbered),
        "numbered_omml_equations": [eq[:100] for eq in omml_numbered],
        "references_count": len(ref_paras),
        "blocking_total": blocking_total,
        "passed": blocking_total == 0,
        "expectation_errors": expectation_errors,
        "failed_rules": rule_hits,
    }
    _write_json(out_path, payload)
    status = "PASS" if blocking_total == 0 else f"FAIL ({blocking_total} issues)"
    print(
        f"DOCX Audit {status} | Tbls={len(tbl_nodes)} | Figs={len(fig_caps)} | "
        f"OMML_Eqs={len(omml_numbered)} | Refs={len(ref_paras)} | Report: {out_path}"
    )
    print(f"Editorial review: {payload['editorial_review']['提示数']} advisory findings (not blocking).")
    if blocking_total > 0 and not args.no_fail:
        return 1
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="thesis_audit",
        description="Automated audit and safe Word export CLI for zh-thesis-writing-suite.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_ext = sub.add_parser("extract-comments", help="Extract Word comments and anchor paragraphs to JSON.")
    p_ext.add_argument("--docx", required=True, help="Path to source .docx file.")
    p_ext.add_argument("--output", required=True, help="Path to output JSON file.")
    p_ext.set_defaults(func=cmd_extract_comments)

    p_md = sub.add_parser("audit-md", help="Audit Markdown thesis draft against Five-Skill rules.")
    p_md.add_argument("--md", required=True, help="Path to compiled Markdown draft.")
    p_md.add_argument("--output", required=True, help="Path to output JSON report.")
    p_md.add_argument("--refs-heading", default=None, help="Explicit bibliography heading to split body/refs.")
    p_md.add_argument("--custom-ban", default=None, help="Optional JSON file of project-specific regex ban rules.")
    p_md.add_argument("--max-sent-len", type=int, default=85, help="CJK character threshold for long-sentence diagnostics.")
    p_md.add_argument("--no-fail", action="store_true", help="Return exit code 0 even when blocking hits exist.")
    p_md.set_defaults(func=cmd_audit_md)

    p_exp = sub.add_parser("export-docx", help="Backup target and export Markdown to Word via Pandoc.")
    p_exp.add_argument("--md", required=True, help="Path to source Markdown file.")
    p_exp.add_argument("--target", required=True, help="Destination .docx path.")
    p_exp.add_argument("--output", required=True, help="Path to export report JSON.")
    p_exp.add_argument("--backup-dir", default=None, help="Directory to store timestamped backup before overwriting.")
    p_exp.add_argument("--pandoc", default=None, help="Explicit path to pandoc executable.")
    p_exp.add_argument("--reference-doc", default=None, help="Optional Pandoc reference .docx style template.")
    outline_review.options(p_exp)
    p_exp.set_defaults(func=cmd_export_docx)

    p_dx = sub.add_parser("audit-docx", help="Inspect exported .docx XML for tables, figures, OMML equations, and regressions.")
    p_dx.add_argument("--docx", required=True, help="Path to exported .docx file.")
    p_dx.add_argument("--output", required=True, help="Path to audit report JSON.")
    p_dx.add_argument("--custom-ban", default=None, help="Optional JSON file of project-specific regex ban rules.")
    p_dx.add_argument("--expect-figs", type=int, default=None, help="Assert exact figure caption count.")
    p_dx.add_argument("--expect-tables", type=int, default=None, help="Assert exact XML table count.")
    p_dx.add_argument("--expect-eqs", type=int, default=None, help="Assert exact numbered OMML equation count.")
    p_dx.add_argument("--expect-refs", type=int, default=None, help="Assert exact bibliography item count.")
    p_dx.add_argument("--no-fail", action="store_true", help="Return exit code 0 even when issues exist.")
    for subparser in (p_md, p_dx):
        outline_review.options(subparser)
        subparser.add_argument("--strict-style", action="store_true",
                               help="Apply legacy blocking rules for contextual language.")
    p_dx.set_defaults(func=cmd_audit_docx)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
