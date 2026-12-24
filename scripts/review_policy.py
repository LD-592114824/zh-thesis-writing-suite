"""Only anchored, in-scope diagnostics may reach the suite's writer."""
import json

# Lower ranks take precedence only on overlapping spans.
RULES = {
    "researchwrite":{
        "事实出入":(0,"对照材料核实数值、方向、否定与未完成状态，保留例外及代价。"),
        "遗漏依据":(0,"检查此处缺少的适用条件、必要事实或引文，按核准材料补回。"),
        "推断过度":(0,"区分观察、解释与验证。证据不能支持时撤回推断。")},
    "academic-writing-skills-zh-cn":{
        "术语引文":(0,"核对术语、符号和引文指向，不因重复替换专名。"),
        "指代不清":(1,"确认前后主体是否相同，只在可能误读处补出对象。")},
    "sci-introduction":{
        "文献不可比":(1,"核对文献间可比较的对象与条件，材料未显示分歧时不制造转折。")},
    "dissertation-polisher-zh":{
        "格式不符":(1,"仅按明确提供的模板处理格式，保留必要编号。"),
        "语域不当":(2,"核对专业语境与读者，优先保留清楚自然的常用表达。")},
    "humanizer-zh":{
        "动作隐没":(2,"找出实际执行操作的对象与谓语，检查抽象名词是否遮住了动作。"),
        "提纲复述":(2,"检验题头与后句是否重复，按技术对象或证据关系衔接。保留独立列项。"),
        "重复判断":(2,"检查是否只是重说前句，保留限定、必要回指或新的判断。"),
        "节奏雷同":(2,"看下一句从哪个已知量进入新信息，保留便于对读的平行句。")},
    "anti-defensive-writing":{
        "无据自评":(2,"核实自我辩解或拔高是否有据，保留真实不足与负向结果。")},
    "paper-review-zh-cn":{
        "证据疑问":(0,"交作者回查原始依据，不得为回应疑问而编造结果。")}
}


def active(section="",anti=False,peer=False):
    roles = dict(RULES)
    if section not in ("引言","文献综述","研究现状","相关工作","绪论"):
        roles.pop("sci-introduction")
    if not anti:
        roles.pop("anti-defensive-writing")
    if not peer:
        roles.pop("paper-review-zh-cn")
    return {role:list(items) for role,items in roles.items()}


def resolve(draft,items,allowed):
    if not isinstance(items,list):
        raise ValueError("审读结果须为 JSON 数组")
    queue, rejected, accepted = [],[],[]
    for i,it in enumerate(items,1):
        if not isinstance(it,dict) or it.keys()!={"角色","问题","原句"} or not all(
                isinstance(s,str) and s.strip() for s in it.values()):
            rejected.append([i,"格式错误或夹带改写"])
            continue
        role,key,span = it["角色"],it["问题"],it["原句"]
        pos = draft.find(span)
        if key not in allowed.get(role,[]):
            rejected.append([i,"未启用或越权"])
        elif pos<0 or draft.find(span,pos+1)>=0:
            rejected.append([i,"请给出能唯一定位的连续原文"])
        else:
            rank,tip = RULES[role][key]
            queue.append((rank,i,pos,pos+len(span),key,tip))
    for rank,i,start,end,key,tip in sorted(queue):
        overlaps = [a for a in accepted if start<a["止"] and a["起"]<end]
        if any(a["优先级"]<rank or a["问题"]==key for a in overlaps):
            rejected.append([i,"重复或与更高优先级意见重叠，待回查"])
            continue
        accepted.append({"起":start,"止":end,"优先级":rank,"问题":key,"复核方向":tip})
    return {"待裁决":accepted,"未采纳":rejected}


def master(handoff,decision):
    from exemplar_guided_writing import grounded,render
    facts = handoff["证据"]
    if not decision["待裁决"]:
        return ""
    notes = json.dumps(decision["待裁决"],ensure_ascii=False)
    return grounded(render(facts) if isinstance(facts,list) else facts,handoff["问题"],
                    original=handoff["待审稿"],
                    mode="你是唯一执笔人。按原稿字符位置（从零起，止位不含）局部核实下列疑点。"
                    "意见没有证据效力。核实后只改确有问题的地方，其余照录。无法确定时保留原句交回复核。"+notes)
