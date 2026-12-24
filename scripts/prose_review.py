"""Advisory checks for Chinese engineering prose. Never rewrites a document."""
from collections import Counter
import re
from statistics import median

# Existing expression checks and new checks share the public corpus vocabulary.
CHECKS = [
    (r"此外|值得注意的是|不难发现|毋庸置疑|众所周知|显而易见|可以清晰地看出|综上所述|总而言之", "删去提示语后检查实义是否完整", "观测判断"),
    (r"对[^，。；\n]{1,34}进行(?:了)?(?:深入|全面|详细|系统|进一步|相关|相应|定量|定性|对比)*(?:的)?(?:分析|比较|研究|探讨|验证|计算|讨论|测量|考察)", "试用动词直接带宾语，保留有实际含义的修饰语", "直接动词"),
    (r"通过[^。；\n]{1,42}[，,]\s*使(?:得)?|基于[^，。；\n]{1,20}通过|通过对[^。；，]{1,32}的(?:对比)?(?:分析|研究)[，,]?可以", "核对主语及介词层级，明确什么发生变化", "介词与主语"),
    (r"呈现出?了?[^，。；\n]{1,12}(?:的趋势|的态势|的变化趋势)|有着?一定(?:程度)?的(?:提高|下降|改善)|实现了[^，。；\n]{1,12}(?:提升|降低|提高|缩短)|出现了(?:增加|下降|降低)", "可否用具体量作主语并直接写变化方向", "随量变化"),
    (r"是因为[^。；，]{1,40}导致的|原因(?:可能|主要)?是由于|之所以[^。；\n]{1,30}的原因|可能是因为[^，。；\n]{1,20}所致", "检查重复因果标记，保留原有不确定性", "原因语气"),
    (r"奠定了.{0,10}基础|提供了.{0,10}支撑|具有.{0,12}意义|充分(?:验证|证明)|显著(?:提升|增强|改善|优于|提高|降低|减小|增加|下降)|极大地|有效地提升", "确认有相应证据，避免自行加强因果、显著性或适用范围", "转折限定"),
    (r"由[图表]\s*[\d.]+可[知见][，,]?(?:结果表明|可以看出)|如图[^，。；\n]{1,10}所示[，,]可以看出", "同一处保留一次图表定位即可", "引图述表"),
    (r"(?:提高|降低|下降|增加|减小)(?:了|至)?\s*\d+(?:\.\d+)?[%％]", "核对终值、相对变化与百分点，勿自动替换", "变化量"),
]

EDITORIAL = [
    ("comparison_object", r"的(?:精度|效率|强度|承载力|性能|时延|误差|能耗|寿命|功率)(?:明显|显著)?"
     r"(?:优于|高于|低于|小于|大于)[^，。；]{0,12}(?:试件|样品|设备|系统|方法|算法|方案|模型|试样)(?=$|[，。；])",
     "核对比较双方。指标与指标比较，方法与方法比较。只有对象一致时才省略已知成分。", "比较基准"),
    ("verb_choice", r"(?:对[^，。；]{1,24}的方式|在[^，。；]{1,18}方面)[，,]?[^。；]{0,18}进行了|"
     r"为了?达到[^，。；]{1,20}的目的|在进行[^，。；]{1,14}的过程中|"
     r"(?:在|就)[^，。；]{1,14}方面的数值|(?:具有|有)了?一定的(?:差异|区别|提升)|"
     r"对其进行了|以[^，。；]{1,15}的方式进行了|(?:的)?影响考虑在内",
     "找出动作及其对象，试读直接使用动词的版本。若只知存在差异，不自行补出方向或幅度。", "直接动词"),
    ("empty_intro", r"通过对[^，。；]{1,28}?(?:分析|对比|比较|观察)(?:可|可以)(?:发现|得知|看出)|"
     r"如图[^。；]{1,12}所示[，,]可以从图[^，。；]{1,10}中看出|(?:仅仅在|只有在)[^，。；]{1,25}这一条件得到满足",
     "能否让指标或对象直接作主语？若方法、图号或必要条件有实义，保留并只交代一次。", "观测判断"),
    ("modifier_chain", r"(?:[\u4e00-\u9fffA-Za-z]{2,12}的){3,}[\u4e00-\u9fff]{2,}|"
     r"(?:基于|面向|融合|构建了|提出了)[\u4e00-\u9fffA-Za-z]{22,65}(?:方法|模型|策略|体系|框架|系统|技术)",
     "找出中心词和各层修饰关系。保留固定术语，把输入、操作或目的移到谓语位置。", "方法与对象"),
    ("stacked_actions", r"(?:用于|实现|完成|进行)(?:[\u4e00-\u9fff]{1,7}?(?:提取|识别|测量|重建|估计|处理|检测|预测|优化|分析|评估)){3,}",
     "多个动作连写，说明各步处理什么，以及上一步的输出如何使用。", "直接动词"),
    ("template", r"(?:从|在)[^。！？；，]{1,12}(?:层面上看|层面来看|维度来看)|"
     r"(?:揭示|明确|指明)了?[^，。！？]{0,16}(?:关键机理|深化方向|重要价值|核心规律)|"
     r"(?:形成|构建|建立)了?[^，。！？]{0,10}(?:完整闭环|有机整体)|(?:多层次|多维度|全方位)的?(?:系统性|综合性|协同性)",
     "试把空泛概括换成可核对的发现、约束或尚未回答的问题。无证据时不要补写。", "观测判断"),
    ("promotion", r"(?:仅|只)(?:需|付出|以|增加|牺牲|耗费)[^。！？]{0,42}?(?:便|即可|就能|就使)|"
     r"(?:高达|低至|降幅达|增幅达|降幅高达|增幅高达)\s*\d|(?:大幅度?|极大地|全面)(?:提升|优于|领先|改善)",
     "把收益和代价并列呈现。对照基准、量值和单位写清后，再判断程度词是否有依据。", "比较基准"),
    ("double_negative", r"(?:无|未出现|不存在|没有)(?:任何)?(?:不低于|不高于|不超过|不少于|不大于|不小于|不满足)",
     "逐项核对否定范围和等号。可改用明确的不等关系，切勿改变阈值或量词。", "范围界限"),
    ("ambiguous_reference", r"(?:其|该参数|该指标|该值)(?:最终|稳态|逐渐|稳定)?(?:收敛至|降至|升至|减小到|提高至)",
     "若上文有多个候选量，直接点明发生变化的量。指代唯一时保留原句。", "衔接与指代"),
    ("evidence_scope", r"(?:相关性?|相关关系|拟合结果|仿真结果|模拟结果)[^。！？]{0,35}?"
     r"(?:充分证明|证实了?[^，。]{0,12}因果|证明了?[^，。]{0,15}(?:导致|实际|实测|必然))",
     "核对证据类型。相关关系不单独支持因果推断，模拟和拟合结果不能代替独立实测。", "原因语气"),
    ("context_style", r"不仅[^。！？]{1,30}(?:而且|更是)|首先[^。！？]{1,45}其次[^。！？]{1,45}最后|"
     r"需要指出的是|由此可见|(?:开展了|做了)(?:相关|深入|系统)?(?:研究|分析|探讨)|"
     r"(?:工作|项目|阶段|进度|时间)节点|(?:研究|验证|技术|工程|实证)闭环",
     "判断连接、列举或过程说明有无实义。保留真实的递进、操作顺序及专业术语。", "并列与递进"),
]

BIB = re.compile(r"^(?:#{1,6}\s*)?(?:\d+\.?\s*)?(?:参考文献|References|Bibliography)\s*[:：]?$", re.I)
CAPTION = re.compile(r"^(?:图|表|Fig\.?|Table)\s*\d+(?:[.-]\d+)*\s+[^。！？]*$", re.I)
INLINE = re.compile(r"\x60[^\x60]*\x60|\$[^$\n]*\$|\\\(.*?\\\)|!\[.*?\]\(.*?\)")
CITE = re.compile(r"[\[［]\s*\d+(?:[\d,，、\s–\-]*\d)?\s*[\]］]")


def markdown_blocks(text):
    """Yield (first line, paragraph). Markdown soft wraps are not sentence boundaries."""
    buf, start, fence = [], 0, ""
    for i, line in enumerate(text.splitlines() + [""], 1):
        s = line.strip()
        if fence:
            if s.startswith(fence):
                fence = ""
            continue
        marker = re.match(r"^(\x60{3,}|~{3,}|\$\$|\\\[)", s)
        if marker:
            token = marker.group()
            close = r"\]" if token == r"\[" else token
            if close not in s[len(token):]:
                fence = close
        if BIB.fullmatch(s):
            if buf:
                yield start, "".join(buf)
            break
        if (marker or not s or s.startswith(("#", ">", "|", "![", "[插图占位"))
                or CAPTION.fullmatch(s.strip("*"))):
            if buf:
                yield start, "".join(buf)
                buf = []
            continue
        if not buf:
            start = i
        buf.append(s)
        if line.endswith("  "):
            yield start, "".join(buf)
            buf = []


def word_blocks(elements, table_ids, ns):
    """Use document paragraph numbers, preserving the order of inline math and runs."""
    w, m = ns["w"], ns["m"]
    for i, p in enumerate(elements, 1):
        if id(p) in table_ids:
            continue
        style = p.find("w:pPr/w:pStyle", ns)
        if style is not None and re.match(r"TOC|Heading|Caption|目录|标题|题注", style.get("{"+w+"}val",""), re.I):
            continue
        text = "".join(e.text or "" for e in p.iter()
                       if e.tag in ("{"+w+"}t", "{"+m+"}t")).strip()
        if text and not CAPTION.fullmatch(text) and not text.startswith("[插图占位"):
            yield i, text


# Look for *changes* in evaluation protocol, not merely two named methods.
CONDITIONS = [
    (r"训练集|拟合(?:集|数据|阶段|误差)|标定集", r"测试集|留出|独立验证|外部验证|盲测"),
    (r"仿真|模拟值|模拟结果|数值计算", r"实测|现场试验|现场测试|实物试验|实机"),
    (r"实验室|室内试验", r"现场|室外试验|外场"),
    (r"平均值|均值|平均误差", r"最大值|峰值|最大误差|中位数"),
]
PROGRESS = re.compile(r"进一步(?:降低|提高|下降|减小|增大|降至|升至|改善)|"
                      r"由\s*[\d.]+[^。，；]{0,12}?(?:提高至|降低至|降至|升至)|"
                      r"相比[^。；]{0,35}?(?:提升|提高|下降|降低|改善)|"
                      r"(?:提升|降低|提高|下降)了?\s*\d+(?:\.\d+)?[%％]")
OPENING = re.compile(r"本文|本研究|通过|基于|结果表明|此外|同时|由图|由表|为了|可以看出|如图|针对")
SHIFTS = re.compile(r"结果表明|结果显示|可能与|原因在于|然而|受限于|仍需|另一方面|为此|为验证|相比之下")


def review(blocks, location="行", max_len=85):
    findings, lengths, size = [], [], []
    for number, raw in blocks:
        text = INLINE.sub(" ",raw)
        if not re.search(r"[\u4e00-\u9fff]", text):
            continue
        def add(code, excerpt, note, kind):
            findings.append({location:number, "类别":code, "片段":excerpt[:110], "复核":note, "可查":kind})

        for code, pattern, note, kind in EDITORIAL:
            match = re.search(pattern, text)
            if match:
                add(code, match.group(), note, kind)
        for pattern, note, kind in CHECKS:
            for match in re.finditer(pattern, text):
                add("expression", match.group(), note, kind)
        sentences = [s.strip() for s in re.split(r"[。！？]", text) if s.strip()]
        size.append(len(re.sub(r"\s+", "", text)))
        if size[-1] >= 300 and len(sentences) >= 4 and len(SHIFTS.findall(text))>=2:
            add("paragraph_focus", text, "段内多次转换论述任务。考虑在方法、观察、解释或局限之间另起一段，保留同一对照。", "衔接与指代")
        recent = []
        previous = ""
        for s in sentences:
            length = len(re.sub(r"\s+", "", CITE.sub("",s)))
            if length:
                lengths.append(length)
            if length >= max_len and len(re.findall(r"[，；,;]", s))>=3:
                add("clause_load", s, "先找主谓宾。若一句同时承担多项判断，可在判断完成处断句。不要拆散条件与结论。", "衔接与指代")
            if (previous and len(previous)<=26 and length<=24 and
                    re.match(r"它(?:们)?(?:还|也|可|能|难以|无法|不能|具有|用于|需|会)",s)):
                add("fragment", previous+"。"+s, "若两句同一主语且语义紧密，试共用主语。换对象时明确点名。", "衔接与指代")
            context = previous+"。"+s if previous else s
            if PROGRESS.search(s) and any(re.search(a,context) and re.search(b,context) for a,b in CONDITIONS):
                add("comparison_basis",context[-110:], "比较条件或统计量可能不同。核对样本、测量方法、工况和基准。不可比时分别报告，勿推断性能改善。", "比较基准")
            match = OPENING.match(s)
            key = match.group() if match else ""
            if key and recent[-2:]==[key,key]:
                add("repeated_start",key,"连续三句同一起笔。可否承接前句主语或直接陈述指标？", "衔接与指代")
            recent.append(key)
            previous = s
    return {"性质":"编辑提示，需结合上下文判断。不得为清零改动事实。",
            "统计":{"段数":len(size),"句数":len(lengths),"段长中位数":median(size) if size else None,
                  "长句参考值":max_len,"达到参考值的句数":sum(n>=max_len for n in lengths)},
            "提示数":len(findings),"提示":findings}


TOKENS = {
    "数值与单位":re.compile(r"(?<![A-Za-z0-9])(?:[+−-]?\d+(?:\.\d+)?(?:[eE][+−-]?\d+)?)"
                       r"(?:[ \t]*(?:个百分点|[%％‰℃°]|[a-zA-ZμµΩ°]+(?:[/·][a-zA-ZμµΩ]+)*[²³]?))?"),
    "限定与否定":re.compile(r"不超过|不低于|不小于|不高于|不大于|超过|至少|至多|大于|小于|高于|低于|仅在|仅限|仅|约(?=\s*[\d一二三四五六七八九十])|可能|尚未|未能|未(?!来)|不能|无法|没有|[≤≥<>]"),
    "推断强度":re.compile(r"显著|证明|证实|导致|引起|归因于|相关|推测|拟开展|计划|预计|已完成"),
    "指标与证据":re.compile(r"平均|中位数|峰值|最大|最小|均值|仿真|实测|拟合|测试集|训练集|验证集|留出|预测"),
    "变化方向":re.compile(r"升高|降低|提高|下降|增大|减小|增加|减少|降至|升至"),
    "引文标记":CITE,
}


def compare(before, after):
    """Compare counts and order. Equality cannot verify assignment or meaning."""
    def tokens(text, name, rx):
        values = []
        for _, line in markdown_blocks(text):
            if name!="引文标记":
                line = CITE.sub("",line)
            line = INLINE.sub(" ",line)
            values.extend(re.sub(r"\s+","",t).replace("％","%").replace("−","-")
                          for t in rx.findall(line))
        return values
    result = {}
    for name,rx in TOKENS.items():
        old, new = tokens(before,name,rx), tokens(after,name,rx)
        a,b = Counter(old), Counter(new)
        if a == b and old != new and name in ("数值与单位","引文标记"):
            result[name] = {"顺序变化":"内容计数相同，核对每项数值或引文仍属于原对象。"}
        if a!=b:
            result[name]={"原稿多出":dict(a-b),"修订稿多出":dict(b-a)}
    return {"需复核":result,"说明":"正文词项计数及数值、引文顺序提示，不能核实对象、条件或引文归属。表格、公式与单位换算另核。"}
