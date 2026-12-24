"""Conservative cross-section review: generate pairs for a reader to compare."""
from collections import Counter, defaultdict
import re

if __package__:
    from .natural_chinese_prose import sentences, size
else:
    from natural_chinese_prose import sentences, size

EMPTY = re.compile(
    r"(?:提供|奠定)[了着]?(?:重要|有益|一定|有力|有价值|有意义|坚实|有利|可靠|理论|技术|方法|研究|科学|实践|量化|数据|直接|有效|工程|与|和|及|的){0,6}(?:参考|支撑|基础|依据|保障|借鉴)$|"
    r"具有.{0,16}(?:意义|科学价值|应用价值|广阔前景)$|"
    r"(?:充分|有力)(?:验证|证明|说明)了?.{0,35}(?:优越性|有效性|先进性|可行性|应用潜力)$|"
    r"具备.{0,15}(?:实施|完成)的可行性$")
PAIRED = re.compile(r"(?:一方面.{3,180}另一方面|对于[^，。]{1,18}(?:环节|层面).{2,140}对于[^，。]{1,18}(?:环节|层面))")
PENDING = re.compile(r"(?:规则|模型|参数|指标|版本|阈值|流程|标准|算法|判据).{0,28}(?:尚未|尚需|有待|未能|仍需).{0,6}(?:一致|统一|校准|更新|对齐)")
AGREEMENT = re.compile(r"一致率|符合率|吻合率|一致性系数|一致性达")
VALID = re.compile(r"准确(?:性|率|归类|识别|判定|分类)|正确(?:率|分类|归类|识别)|独立验证")
RECAST = [(re.compile(p),v) for p,v in [
    ("(?:本研究|本课题|本文|本工作|旨在|拟通过|计划|进一步|开展|进行了?|实现了?|系统地|主要|试图|基于|提出了?|构建了?|建立了?)",""),
    ("减少|下降|减小|缩短|降低","降低"), ("提高|增强|改善|提升|增大","提高"),
    ("评估|评价|考察|分析|研究|探究|探讨","分析"), ("预测|预报","预测"),
    ("耗电量|电能消耗|能源消耗|能耗","能耗"), ("条件下|工况下|情况下","条件"),
    ("测试|试验|实验","试验"),("作用规律|影响规律|影响","影响"),
    ("方法|方案|策略","方法"),("多个|不同|各类","不同")]]
LIMIT = re.compile(r"未(?!来|知数)|不(?!同|论|断|锈|仅)|无(?!量纲|线|人机)|难以|尚|仅|只在|可能|或许")
NEW_DATA = re.compile(r"\d+(?:\.\d+)?\s*(?:[%％℃]|[a-zA-Zμ]+|个|次|组|种|颗|倍|项|台)|\[\d+[^]]*\]")
ROLE = [("研究意义|背景|绪论|引言","问题及意义"),("现状|综述|不足","已有证据及缺口"),
        ("创新|贡献","相对已有工作的增量"),("预期|计划","预期结果"),
        ("可行|基础|条件","已具备的依据"),("研究内容|思路|目标","研究问题"),
        ("方法|路线|方案|步骤|设计|实验|试验","实施方法"),("结论|总结","主要发现"),
        ("讨论|结果|统计|分析","具体证据及解释")]


def role(section):
    return next((v for p,v in ROLE if re.search(p,section)),"本节论点")


def features(sentence):
    s = NEW_DATA.sub(" ",sentence)
    for regex, word in RECAST:
        s = regex.sub(word,s)
    return {run[j:j+2] for run in re.findall("[一-鿿]{2,}",s) for j in range(len(run)-1)}


def pairs(blocks, location):
    """Inverted index on normalized bigrams. Avoid comparing every sentence pair."""
    prior, postings, reported = [], defaultdict(list), set()
    for n,section,text in blocks:
        if not section:
            continue
        best = None
        for s in sentences(text):
            if not 14 <= size(s) <= 160:
                continue
            terms = features(s)
            if len(terms)<9:
                continue
            cand = Counter(idx for token in sorted(terms) for idx in postings[token][-90:])
            for idx, shared in cand.most_common(30):
                j, other, prev, keys = prior[idx]
                if other == section or j == n or shared < 8:
                    continue
                if set(NEW_DATA.findall(s)) != set(NEW_DATA.findall(prev)):
                    continue
                score = 2*shared/(len(terms)+len(keys))
                if score < 0.53 or (best and score <= best[0]):
                    continue
                if bool(LIMIT.search(s)) != bool(LIMIT.search(prev)):
                    continue
                best = (score,j,other,prev,s)
            for t in terms:
                postings[t].append(len(prior))
            prior.append((n,section,s,terms))
        if best:
            _, j, other, prev, s = best
            if (other,section) in reported:
                continue
            reported.add((other,section))
            yield {location:n,"章节":section,"对照"+location:j,"对照章节":other,"类别":"section_overlap",
                   "片段":s[:110],"对照片段":prev[:110],"可查":"段落收束",
                   "复核":f"两处用词和动作相近。分别核对“{role(other)}”和“{role(section)}”是否增加信息。保留不同目的、证据或必要概述，不能仅凭术语重合删句。"}


def review(blocks,location):
    pending = [(n,t) for n,_,t in blocks if PENDING.search(t)]
    for n, section, text in blocks:
        parts = sentences(text)
        if not parts:
            continue
        def issue(code,excerpt,note,tag):
            return {location:n,"章节":section,"类别":code,"片段":excerpt[:115],"复核":note,"可查":tag}
        tail = parts[-1]
        if EMPTY.search(tail) and not NEW_DATA.search(tail):
            yield issue("low_increment",tail[-112:],"末句是否交代了新的依据、适用条件或实际用途？若只重复评价，删去评价，保留新增事实。","段落收束")
        if PAIRED.search(text) and len(re.findall("提供|支撑|促进|保障|有助|有利",text))>=2:
            yield issue("parallel_value",text[-110:],"两种价值表述是否指向同一用途？保留真实的对照和不同受益对象，避免重复概括。","句间衔接")
        if AGREEMENT.search(text) and (VALID.search(text) or pending):
            linked = [(j,t) for j,t in pending if j!=n and len(features(text)&features(t))>=4]
            if VALID.search(text) or linked:
                m=AGREEMENT.search(text)
                hit=issue("agreement_scope",text[max(0,m.start()-35):m.end()+45],
                          "核对一致率的参照、独立性和版本。与另一种判断相符，不能单独证明对真实值的准确率。","研究结果表达")
                if linked:
                    j,t=max(linked,key=lambda x:len(features(text)&features(x[1])))
                    hit["对照"+location]=j
                    hit["对照片段"]=PENDING.search(t)[0]
                yield hit
    yield from pairs(blocks,location)
