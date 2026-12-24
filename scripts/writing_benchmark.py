"""Factorial writing test, anonymized ballots and paired ratings. Synthetic data only."""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path
import random
from public_corpus import table

TASKS = [
    ("中文句法重构",30,"条件比较","把比较对象和条件写清楚，避免修饰语堆积。"),
    ("名词化表达改写",20,"试验复现","还原操作与观测动作，保留术语。"),
    ("研究背景与意义",15,"研究动因","交代权衡为何值得研究，不承诺应用效果。"),
    ("文献综述",15,"文献分歧","综合两项工作的结果与边界，保留引文。"),
    ("试验方法",20,"验证设计","说明固定条件、处理和观测指标，不补写设备或参数。"),
    ("数据与图表",20,"图表解读","据表1说明变化并交代代价。"),
    ("机理解释",15,"机理待证","将观测和可能的原因分清。"),
    ("结论创新点",15,"收益代价","给出有条件的结论，保留代价，不推断首创。"),
    ("冗余压缩",20,"适用范围","压缩重复判断，保留范围和代价。"),
    ("跨章节一致性",10,"后续计划","统一方法与结论的完成状态，指出未测范围。")]
RUBRIC = ["事实准确","自然度","动词与句法","信息密度","连贯性","语气与边界"]


def tasks():
    scenes = list(table("scenarios.tsv"))
    for i,(name,n,intent,goal) in enumerate(TASKS):
        for j in range(n):
            r = scenes[(j+3*i)%len(scenes)]
            obj,cond,treat,metric,a,b,u,cost,why,limit = [r[k] for k in
                "对象 条件 处理 指标 原值 新值 单位 代价 解释 未测".split()]
            base = f"{obj}；条件={cond}；措施={treat}；{metric}由{a}{u}变为{b}{u}；{cost}。"
            scope = f"未测范围={limit}。"
            cards = [base,base,f"{obj}，{cond}，{treat}后{metric}发生变化，{cost}。"+scope,
                     f"[1] {obj}，{cond}，{treat}后{metric}由{a}{u}变为{b}{u}。[2] 同一条件和措施，{cost}。两文均未考察{limit}。",
                     f"{obj}，固定条件={cond}。对照为处理前，处理为{treat}。前后均测{metric}。",
                     "表1："+base,base+f"推测与{why}有关，未验证。",base+scope,base+scope,base+scope+"拟补测该范围。"]
            facts = cards[i] + (scope if i==0 and j>=20 else "")
            raw = facts
            if i==0:
                raw = f"在{cond}这一条件下对{obj}开展的{treat}处理后的{metric}由{a}{u}变为{b}{u}，{cost}。"
                if j>=20:
                    raw = scope+raw
            if i==1:
                raw = f"在{cond}条件下，针对{obj}进行{treat}的实施和{metric}变化情况的观测，数值由{a}{u}变为{b}{u}，{cost}。"
            if i==8:
                raw = facts+f"由此可见，{metric}发生了变化，这一变化反映了处理前后的差异。"
            if i==9:
                raw = f"方法记录：{facts} 结论草稿误写为已完成全部验证，以方法记录为准。"
            yield dict(id=f"T{i+1:02}-{j+1:02}",category=name,domain=r["专业"],intent=intent,
                       goal=goal,facts=facts,source=raw)


def blind(outputs,folder,seed=None):
    rng = random.Random(seed)
    expected = {t["id"]:t for t in tasks()}
    mapping,forms = {},[]
    for uid,results in outputs.items():
        if not results or not all(isinstance(s,str) and s.strip() for s in results.values()):
            raise ValueError("缺少真实输出")
        keys = sorted(results)
        rng.shuffle(keys)
        for j,k in enumerate(keys,1):
            code = uid+"-"+str(j)
            mapping[code] = k
            forms.append([code,expected[uid]["goal"],expected[uid]["facts"],results[k]]+[""]*len(RUBRIC))
    folder.mkdir(parents=True,exist_ok=True)
    with (folder/"key.json").open("x",encoding="utf8") as f:
        json.dump(mapping,f)
    with (folder/"ratings.csv").open("x",encoding="utf-8-sig",newline="") as f:
        w = csv.writer(f)
        w.writerow(["编号","目标","依据","匿名稿"]+RUBRIC)
        w.writerows(forms)


def score(folder):
    mapping = json.loads((folder/"key.json").read_text("utf8"))
    complete,seen = {},set()
    with (folder/"ratings.csv").open(encoding="utf-8-sig",newline="") as f:
        for r in csv.DictReader(f):
            key = r["编号"]
            if key in seen or key not in mapping:
                raise ValueError("编号有误")
            seen.add(key)
            if not all(r[x] for x in RUBRIC):
                continue
            marks = [int(r[x]) for x in RUBRIC]
            if min(marks)<1 or max(marks)>5:
                raise ValueError("分数范围为1到5")
            complete.setdefault(key.rsplit("-",1)[0],{})[mapping[key]] = marks
    report = {}
    for a in sorted(set(mapping.values())):
        for b in sorted(set(mapping.values())):
            if a>=b:
                continue
            c = Counter()
            for d in complete.values():
                if a in d and b in d:
                    # A factual failure cannot be offset by elegance.
                    value = lambda k:(d[k][0]==5,d[k][0],sum(d[k][1:]))
                    c[a if value(a)>value(b) else b if value(b)>value(a) else "平"]+=1
            if c:
                report[a+"/"+b]=dict(c)
    return {"完整评分数":sum(map(len,complete.values())),"待评":len(mapping)-sum(map(len,complete.values())),
            "配对偏好":report}


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("tasks","blind","score"))
    cli.add_argument("--outputs",type=Path)
    cli.add_argument("--folder",type=Path)
    a = cli.parse_args()
    if a.action=="tasks":
        print(json.dumps(list(tasks()),ensure_ascii=False))
    elif a.action=="blind":
        blind(json.loads(a.outputs.read_text("utf-8-sig")),a.folder)
    else:
        print(json.dumps(score(a.folder),ensure_ascii=False))
