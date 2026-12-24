"""Find possible editing sites in Chinese engineering prose, never rewrite facts."""
import re
from collections import Counter

ACTION = re.compile(r"分析|检测|识别|评价|评估|验证|确定|提升|改进|提高|控制|表征|提取|测试|统计|计算|优化|获取|构建|校准|测量|比较|预测|设计|分配|筛选|调控|研究|建模|模拟|监测|测定|估计|降低|增加|减小|采用|选取|建立|提出|发现")
NOUN = re.compile(r"(?:的|性|方法|技术|特征|性能|水平|精度|能力|参数|条件|效率|指标|规律|结果|过程|方案|阈值|分布|误差|尺度|特性|范围|响应|状态|关系|质量|[值量率比度])"
                  r"(?:进一步|定量|准确|有效|稳健|合理|综合|系统|深入|动态|稳定|精确|统一|可靠|高效|快速|化|的){0,3}"
                  r"(?:分析|检测|监测|识别|评价|评估|验证|确定|提升|改进|提高|控制|表征|提取|优化|筛选|预测|研究|调节|测量)")
FRAME = re.compile(r"^(?:从|在|就|对于|针对)[^，。；！？]{1,28}?(?:方面|层面|环节|维度|角度|来看|而言)(?:上|看|而言)?[，,]")
EVAL = re.compile(r"显著|充分|全面|极大|明显|有效(?:地|提高|改善)|优异|重要意义|可靠地|有力|卓越|扎实|完备")
RESULT = re.compile(r"高于|低于|相差|降至|增加|下降|降低|提高|分别为|升至|差异|呈现|减小|增大|趋于|保持|小于|大于")
FUNCTION = re.compile(r"由于|随着|从而|因此|其中|但|则|而|为|对|由|将|其|所|于")
MANAGEMENT = re.compile(
    r"(?:统筹|有序|协同|依次|全面|稳步|扎实)(?:开展|推进|落实)|"
    r"(?:支路|分支|模块|环节)(?:汇入|融入|接入)[^，。；]{0,16}(?:分析|评价|论证|研究)|"
    r"(?:补足|补齐|落实)(?:专项|相关|配套|必要)?(?:工作|条件|保障|短板)|"
    r"承上启下的(?:作用|位置)|(?:反向|闭环)(?:完善|优化)(?:评价|分类|指标|研究|技术)?(?:体系|框架|路线)|"
    r"(?:全面|直接|有效)支撑[^。；]{1,36}(?:全部|各项|顺利|拓展)|"
    r"(?:提供|形成)(?:持续|有力|坚实|全面|可靠)(?:的)?(?:支持|保障|支撑)|"
    r"(?:明确|清晰)[，、]工作量合理|(?:进度|资源|试验|实验|研究)(?:安排|推进|计划)的(?:协调|落实)")
DEFENSIVE = re.compile(r"遗憾的是|令人失望的是|不足之处在于[^。]{0,20}仅|(?:因此|故|因而)[^。]{0,15}(?:应用价值|实用性|研究价值)(?:较低|有限|不大|十分有限)")
QUANTITY = re.compile(r"(?:不少于|至少|不超过|至多|不低于|不高于)\s*(?:采集|测量|选取|检测|抽取|记录|使用|完成|测试|设置|开展|重复)?\s*\d+(?:\.\d+)?\s*(?:至|到|[~～–])\s*\d+(?:\.\d+)?(?![\d.]|\s*(?:之间|范围内))")
PREDICATE = re.compile(r"采用|观察到|测得|考察|研究了|确定了|比较了|发现|提出|选用|利用|通过|建立|获得|结果表明|将其|可用于|开展了|能够|分为|配备|配置了|具备|制定了|选取|检验了|测定了|统计了|分析了|综述了|依赖|停留在|提出了|完成了|已完成|构建了|结合|^测定|^检验|^确定|^构建|^为兼顾|^突破|^建有")
LINK = re.compile(r"^(?:因此|据此|然而|在此基础上|相比之下|为此|进一步|上述|考虑到|由此|同时|此外|其中|但|随之|对此|该|这)")
SENTENCE = re.compile(r"[^。！？\n]+")
CLAUSE = re.compile(r"[^，,；;。！？\n]+")


def sentences(text):
    return [s.strip() for s in SENTENCE.findall(text) if re.search("[一-鿿]",s)]


def size(text):
    return len(re.findall(r"[一-鿿]|[a-zA-Z0-9]+",text))


def dense(clause):
    """Require several signals. A long technical name alone is insufficient."""
    clause = re.sub(r"^(?:[（(]\d+[)）]|\d+[、.])\s*", "",clause.strip())
    n = size(clause)
    if n < 16:
        return False
    if re.search(r"《[^》]+》|(?:GB|ISO|IEC|ASTM|JB)[ /-]*\d",clause):
        return False
    head = re.split(r"尚需|有待|需要|可以|能够|仍需|必须|难以|尚待|亟待|亦需",clause)[0]
    if PREDICATE.search(head):
        return False
    cues = len(ACTION.findall(head)) + len(NOUN.findall(head))
    return bool(n >= 24 and (cues >= 4 or (cues >= 3 and head.count("的") >= 1))
            or n >= 18 and head.count("的") >= 3
            or n >= 20 and re.search(r"(?:的|与|及).{4,}(?:表征|验证|评估|监测|预测|评价|测定|检验|确定|识别|分析)$",head)
            and re.search(r"尚需|需要|有待|仍需|尚待|亟待",clause))


def review(blocks, location):
    for n, section, text in blocks:
        seen = set()
        def add(code, excerpt, note, style):
            if code not in seen:
                seen.add(code)
                yield {location:n,"章节":section,"类别":code,"片段":excerpt[:108],
                       "复核":note,"可查":style}
        for pattern, code, note, tag in [
            (MANAGEMENT,"project_register","核对是否在复述流程图或工作安排。论文正文可直接写对象和研究动作，计划表及真实技术术语可保留。","动词使用"),
            (DEFENSIVE,"self_assessment","保留不利结果、适用条件和未完成的验证。只删除无证据的自我贬低或歉意。","评价性措辞"),
            (QUANTITY,"ambiguous_range","确认这里是单个上下限、分组限值还是计划区间。不得自行确定数值。","研究结果表达")]:
            hit = max(pattern.finditer(text), key=lambda m:len(m[0]), default=None)
            if hit:
                yield from add(code,hit[0],note,tag)
        for clause in CLAUSE.findall(text):
            if re.search(r"\[\d+(?:[,，–\-]\d+)*\]",clause):
                continue
            if dense(clause):
                yield from add("dense_modifiers",clause,"先读中心词及其谓语，再把动作、目的或条件移出长定语。不要拆分标准名称和固定术语。","定语层次")
            elif size(clause)>=13 and (
                re.search(r"(?:进行|实现|开展|完成|围绕|推动|加强|针对|用于|对).{5,}(?:的|性|能力).{0,8}(?:分析|验证|提升|研究|评估|表征)(?:工作|研究|任务)?$",clause)
                or re.search(r"的(?:进一步|稳健|准确|合理|有效|可靠|系统)(?:化)?(?:确定|提高|提升|分析|验证|控制)",clause)):
                yield from add("action_to_noun",clause,"试把名词化的研究动作还原成动词，保留方法名、参数名和必要的条件。","名词化程度")


def recurrence(parts):
    """Repeated four-character units across sentences, without storing their contents."""
    counts = Counter()
    for part in parts:
        counts.update({s[j:j+4] for s in re.findall(r"[一-鿿]{4,}",part) for j in range(len(s)-3)})
    return sum(v>1 for v in counts.values())
