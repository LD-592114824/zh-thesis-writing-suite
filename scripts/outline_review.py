"""Non-blocking outline review. Keep item markers, section headings and hard breaks."""
import re

if __package__:
    from .prose_review import BIB, CAPTION, INLINE
else:
    from prose_review import BIB, CAPTION, INLINE

NUM = r"(?:\d{1,3}|[一二三四五六七八九十百]{1,4})"
INDEX = re.compile(rf"^(?:[（(]\s*{NUM}\s*[）)]|{NUM}(?:[、)）]|[.．](?!\d))|[①-⑳]|[-+*]\s+)\s*")
IMPLICIT = re.compile(r"^(一是|二是|三是|[四五六七八九十]是|首先|其次|再次|最后|其[一二三四五六七八九十]|"
                      r"在[^，。；！？]{1,26}?(?:方面|层面|维度|角度|环节)|从[^，。；！？]{1,26}?(?:来看|而言|考虑|出发))")
TITLE = re.compile(r"^[^。！？：:；\n]{2,65}[：:。]\s*\S")
INTRO = re.compile(r"以下|如下|下列|分为|主要包括|[一二三四五六七八九十\d几]+(?:个)?(?:方面|点|类|项|部分|阶段|问题)")
ALLOW = re.compile(r"预期(?:取得的?)?(?:研究)?(?:成果|产出)|结论|结语|总结与展望|创新点|创新之处|算法步骤|算法流程|操作规程|操作步骤|操作流程|"
                   r"(?:实验|试验|测试|计算|求解|实施|处理)(?:步骤|流程)|主要贡献|推导步骤|研究任务")
NARRATIVE = re.compile(r"摘要|背景|研究意义|引言|绪论|现状|不足|局限|问题|综述|理论分析|讨论|结果分析|可行性")
HEADING = re.compile(r"^(?:第[一二三四五六七八九十\d]+[章节]\s*|\d+(?:\.\d+)*\s+)?"
                     r"(?:摘要|绪论|引言|研究背景|研究意义|研究现状|现有研究不足|结果与讨论|分析与讨论|"
                     r"研究内容|研究方法|试验步骤|实验步骤|算法流程|主要结论|结论与展望|结论|创新点)$")
STEP = re.compile(r"^(?:步骤\s*[一二三四五六七八九十\d]+|将|取出|放入|设定|设置|输入|输出|初始化|记录|启动|"
                  r"关闭|采集|测量|读取|计算|更新|重复|执行|返回|求解|连接|安装|加入|称取|打开|保存|检查|加载|调整|施加|取样|标定)")
PARALLEL = re.compile(r"^(?:\*\*[^*]{2,40}\*\*|[^，。！？：:；\n]{2,30}[：:])\s*\S")
SUBTITLE = re.compile(r"^[^，。！？：:；\n]{2,20}(?:不足|有限|较低|较高|困难|不充分|不稳定|性差|问题|局限|不一致)。\s*\S")


def markdown(text):
    fence = ""
    for n, line in enumerate(text.splitlines(), 1):
        s = line.strip()
        if fence:
            if s.startswith(fence):
                fence = ""
            continue
        m = re.match(r"^(\x60{3,}|~{3,}|\$\$|\\\[)", s)
        if m:
            close = r"\]" if m[0] == r"\[" else m[0]
            if close not in s[len(m[0]):]:
                fence = close
            yield n, "", "break"
            continue
        if BIB.fullmatch(s):
            break
        if s.startswith((">", "|", "![", "[插图占位")) or CAPTION.fullmatch(s.strip("*")):
            yield n, "", "break"
        elif s.startswith("#"):
            yield n, s.lstrip("# ").strip("* "), "heading"
        elif s:
            yield n, INLINE.sub(" ", s).strip(), ""


def word(elements, tables, ns, styles=None):
    w = "{" + ns["w"] + "}"
    for n, p in enumerate(elements, 1):
        st = p.find("w:pPr/w:pStyle", ns)
        key = st.get(w+"val", "") if st is not None else ""
        style, numbered = (styles or {}).get(key, (key, False))
        if id(p) in tables or re.match(r"TOC|Caption|目录|题注|Code|Source Code", style, re.I):
            yield n, "", "break"
            continue
        text = "".join("\n" if e.tag in (w+"br", w+"cr") else (e.text or "")
                       for e in p.iter() if e.tag in (w+"t", w+"br", w+"cr")).strip()
        num = p.find("w:pPr/w:numPr/w:numId", ns)
        if num is not None:
            numbered = num.get(w+"val") != "0"
        if re.match(r"Heading|标题", style, re.I) or p.find("w:pPr/w:outlineLvl",ns) is not None:
            yield n, text, "heading"
        elif CAPTION.fullmatch(text) or text.startswith("[插图占位"):
            yield n, "", "break"
        else:
            for j, part in enumerate(text.splitlines()):
                if part.strip():
                    yield n, part.strip(), "auto" if (numbered or re.match(r"List (Number|Bullet)",style,re.I)) and not j else ""


def classify(raw, kind):
    text = raw.replace("**", "").strip()
    mark = INDEX.match(text)
    if mark or kind == "auto":
        body = text[mark.end():] if mark else text
        return "explicit", body
    m = IMPLICIT.match(text)
    if m:
        return ("frame" if m[0].startswith(("在","从")) else "ordinal"), text
    if PARALLEL.match(raw) or SUBTITLE.match(raw):
        return "label", text
    return "", text


# Multiple entries may share a Word paragraph or Markdown source line.
# A compact enumeration separated only by commas is not an outline.
INLINE_ITEMS = re.compile(r"(?<=[。！？；])\s*(?=[（(]\s*"+NUM+r"\s*[）)]|[①-⑳]|[一二三四五六七八九十]是|首先|其次|再次|最后|在[^，。；！？]{1,26}?(?:方面|层面|维度|角度|环节)|从[^，。；！？]{1,26}?(?:来看|而言|考虑|出发))")


def units(events):
    for n, raw, kind in events:
        if not kind and re.search(r"[（(①-⑳]|一是|首先|其次|再次|方面|环节|层面|维度|角度|来看|而言|考虑|出发",raw):
            parts = INLINE_ITEMS.split(raw)
            if len(parts)>1 and sum(bool(INDEX.match(t) or IMPLICIT.match(t)) for t in parts)>=2:
                for part in parts:
                    yield n, part, kind
                continue
        yield n,raw,kind


def review(events, location="行", section="", allow_lists=False):
    """One finding per run. Section transitions and excluded blocks end a run."""
    hits, group = [], []
    family = last = intro = ""

    def flush():
        count = len(group)
        if count < 2:
            return
        heads = sum(bool(TITLE.match(t)) for _, t in group)
        lead = bool(INTRO.search(intro))
        if family == "explicit":
            if allow_lists or (ALLOW.search(section) and not NARRATIVE.search(section)):
                return
            if re.search(r"(?:步骤|流程|算法|操作规程|创新点|主要结论|独立任务)(?:如下|包括|为|分为|有|是|可分为|主要包括)?[：:。]?$",intro):
                return
            if all(STEP.match(t) for _, t in group) and not any("：" in t for _,t in group):
                return
            if count < 3 and not (lead or heads >= 2):
                return
            code = "outline_list"
            reason = ("总起句后" if lead else "") + ("连续编号并以小标题展开" if heads>=2 else "连续列项")
        else:
            repeated = (family=="frame" and all(re.match(r"^(?:在|从).{1,28}(?:环节|层面|方面|维度|角度|来看|而言)[，,]",s) for _,s in group)
                        and (NARRATIVE.search(section) or all(re.search("环节|层面",s[:32]) for _,s in group)))
            if count < 3 and not repeated and not (lead and family == "label"):
                return
            if allow_lists and family in ("ordinal", "label"):
                return
            if ALLOW.search(section) and not NARRATIVE.search(section):
                return
            if family == "ordinal" and (re.search(r"步骤|流程|顺序",intro) or
                    all(STEP.match(IMPLICIT.sub("",t).lstrip("，,、 ")) for _,t in group)):
                return
            code = "outline_parallel"
            reason = "连续用相似的段首标签或序词组织论述"
        priority = "优先复核" if NARRATIVE.search(section) or lead and heads>=2 else "结合章节复核"
        hits.append({location:group[0][0],"结束"+location:group[-1][0],"类别":code,
                     "章节":section,"条数":count,"优先级":priority,
                     "片段":" / ".join(t[:22] for _,t in group[:3]),
                     "复核":reason+"。各项能否由同一对象、条件或证据自然承接？保留独立任务、必要顺序和模板列项。勿强并或补造因果。",
                     "可查":"段落间承接" if family!="explicit" else "多因素论述"})

    last_heading = None
    small_sections = []
    body_count = 0

    def check_headings():
        if len(small_sections) >= 3 and not allow_lists and not any(ALLOW.search(s) for _,s in small_sections):
            hits.append({location:small_sections[0][0],"结束"+location:small_sections[-1][0],
                         "类别":"outline_headings","条数":len(small_sections),"优先级":"结合章节复核",
                         "片段":" / ".join(t[:24] for _,t in small_sections[:3]),
                         "复核":"连续多个小标题下仅有一小段。是否各有独立论题或模板要求？保留必要层次，勿按长度机械合并。",
                         "可查":"章节组织"})
        small_sections.clear()

    def finish_heading():
        if last_heading and body_count == 1:
            small_sections.append(last_heading)
        else:
            check_headings()

    for n, raw, kind in units(events):
        if kind == "heading":
            finish_heading()
            body_count = 0
            last_heading = (n,raw)
        elif kind == "break" or HEADING.fullmatch(raw):
            last_heading = None
            check_headings()
        else:
            body_count += 1 if len(raw)<=110 else 2
        if kind in ("heading","break") or HEADING.fullmatch(raw):
            flush()
            group.clear()
            if kind != "break":
                section = raw
            family = last = ""
            continue
        current, body = classify(raw,kind)
        if not current and group and not re.search(r"[。；！？]$", group[-1][1]) and kind == "":
            idx, prev = group[-1]
            group[-1] = (idx,prev+raw)
            continue
        if current != family or not current:
            flush()
            group.clear()
            family, intro = current, last
        if current:
            group.append((n,body))
        last = raw
    flush()
    finish_heading()
    check_headings()
    return hits


def attach(report, events, args, location="行"):
    if __package__:
        from . import natural_chinese_prose as zh, semantic_redundancy_review as info, academic_prose_calibration as cal
    else:
        import natural_chinese_prose as zh, semantic_redundancy_review as info, academic_prose_calibration as cal
    events = list(events)
    hits = review(events, location, args.section, args.allow_lists)
    # The outline detector keeps line events. Rejoin soft-wrapped lines for prose.
    blocks, section = [], args.section
    boundary = True
    for n, raw, kind in events:
        if kind == "heading" or HEADING.fullmatch(raw):
            section, boundary = raw, True
        elif kind == "break":
            boundary = True
        elif re.search(r"[一-鿿]",raw):
            if (location=="行" and not boundary and blocks and n==last_line+1
                    and not INDEX.match(raw) and not IMPLICIT.match(raw)
                    and not re.search(r"[。！？；]$",blocks[-1][2])):
                first,_,previous = blocks[-1]
                blocks[-1] = (first,section,previous+raw)
            else:
                blocks.append((n,section,raw))
            last_line, boundary = n, False
    language = list(zh.review(blocks,location))
    semantic = list(info.review(blocks,location))
    report["语言与信息复核"] = {"自然表达":len(language),"信息与证据":len(semantic)}
    report["提示"].extend(language+semantic)
    report["语体校准"] = cal.calibrate(blocks)
    report["提示"].extend(hits)
    report["提示数"] = len(report["提示"])
    report["结构复核"] = {"组数":len(hits),"允许列项":args.allow_lists,"初始章节":args.section}
    return report


def options(parser):
    parser.add_argument("--section", default="", help="片段所属章节，后续标题可切换章节")
    parser.add_argument("--allow-lists", action="store_true", help="模板要求列项时跳过编号与条目式提示，仍检查重复框架")
