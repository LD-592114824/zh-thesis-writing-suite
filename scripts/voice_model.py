"""Build a private, sentence-aligned index and portable distribution summaries."""
import argparse
from collections import Counter, defaultdict
from contextlib import closing
import csv
from hashlib import sha256
import json
from pathlib import Path
import re
import sqlite3
from statistics import median, quantiles

import read_book
import syntax_examples as sx
import writing_intent_retrieval as ir

NAMES = {"主谓":"主语与动作","动宾":"直接动宾","状谓":"状语与谓语"}
LEX = re.compile(r"[\u4e00-\u9fff]{2,8}")
MEASURES = ("句长","逗号数","的字数","数字组数","谓词数","主谓联系","动宾联系","并列谓语","前置从句")
VERSION = "4.0"


def align(raw, sentences):
    """Only exact non-whitespace token sequences can point back to a source."""
    idx = [i for i,ch in enumerate(raw) if not ch.isspace()]
    flat = "".join(raw[i] for i in idx)
    offset = 0
    for order,words in enumerate(sentences,1):
        value = "".join("".join(w[0].split()) for w in words)
        if not value:
            continue
        start = flat.find(value,offset)
        if start == -1:
            continue
        offset = start+len(value)
        yield order,idx[start],idx[offset-1]+1,words


def relations(words):
    pairs,frames = [],[]
    roles = {"nsubj":"主语","obj":"宾语","obl":"状语","advcl":"状语从句",
             "xcomp":"补语","conj":"并列谓语","advmod":"副词"}
    children = defaultdict(list)
    for i,(word,pos,head,dep) in enumerate(words,1):
        rel = dep.split(":")[0]
        if head<=0 or head>len(words) or rel not in roles:
            continue
        verb,vpos,_,_ = words[head-1]
        if vpos!="VERB" or (rel=="conj" and pos!="VERB"):
            continue
        children[head].append((i,roles[rel]))
        if not (LEX.fullmatch(word) and LEX.fullmatch(verb)):
            continue
        if rel in ("nsubj","obj") and pos in ("NOUN","PROPN"):
            pairs.append(["主谓",word,verb] if rel=="nsubj" else ["动宾",verb,word])
        if rel=="advmod" and pos=="ADV":
            pairs.append(["状谓",word,verb])
    for head,parts in sorted(children.items(),key=lambda a:(words[a[0]-1][2]!=0,-len(a[1]),a[0])):
        if not any(t in ("主语","宾语","并列谓语","补语","状语从句") for _,t in parts):
            continue
        frame = " → ".join(t for _,t in sorted(parts+[(head,"谓语")]))
        frames.append([words[head-1][0],frame])
    return pairs,frames


def metrics(s):
    return [len(re.sub(r"\s","",s)),s.count("，")+s.count(","),s.count("的"),
            len(re.findall(r"\d+(?:\.\d+)?",s))]


def features(raw,edges):
    result = []
    for no,left,right,words in align(raw,edges):
        s = raw[left:right]
        pairs,frames = relations(words)
        tags = sx.classify([words])
        vals = metrics(s)+[sum(w[1]=="VERB" for w in words)]+[
            int(k in tags) for k in ("主语与动作","直接动宾","并列谓语","前置状语从句")]
        # No paragraph-level task tag is allowed to promote an unrelated sentence.
        intents = ir.infer({"raw":s,"task":""})
        valid = (16<=vals[0]<=112 and s.endswith("。") and
                 not re.search(r"[{}^_�<>]|https?://|[=∑∫]|[\r\n]",s)
                 and len(re.findall("[一-鿿]",s))>=12 and bool(frames))
        result.append(dict(n=no,l=left,r=right,pairs=pairs,frames=frames,tags=tags,
                           intents=intents,values=vals,ok=valid))
    return result


def build(rows,cache):
    allowed = {r["id"]:r for r in rows if not r["blocked"]}
    result = []
    with closing(sqlite3.connect(cache.resolve(strict=True).as_uri()+"?mode=ro",uri=True)) as db:
        for k,d,e in db.execute("select id,sha,edges from deps order by id"):
            if k in allowed and sx.digest(allowed[k])==d:
                row = allowed[k]
                edges = json.loads(e)
                items = features(row["raw"],edges)
                if len(edges)!=len(items):
                    raise ValueError("句子无法逐一定位，请重新解析 "+k)
                result.append((k,d,json.dumps(items,ensure_ascii=False,separators=(",",":"))))
    if not allowed or len(result)!=len(allowed):
        raise ValueError("缺少合格语料的句法缓存，请更新后重试")
    return result


def install(c,data):
    c.execute("create table if not exists sentence_v31(id text primary key,sha text,items text)")
    c.execute("delete from sentence_v31")
    c.executemany("insert into sentence_v31 values(?,?,?)",data)


def unpack(rows,data,exclude=(),q1=False,benchmark=False):
    items = []
    allowed = {r["id"]:r for r in rows if not r["blocked"] and r["paper"] not in exclude
               and (not q1 or r["ci"]=="Q1") and (not benchmark or
               int(sha256(r["paper"].encode()).hexdigest(),16)%10!=0)}
    for k,d,body in data:
        row = allowed.get(k)
        if not row or sx.digest(row)!=d:
            continue
        for item in json.loads(body):
            items.append(dict(item,row=row,s=row["raw"][item["l"]:item["r"]]))
    return items


def load(path=None,**options):
    db = read_book.resolve_db(path).expanduser().resolve(strict=True)
    rows = read_book.load(db)
    with closing(sqlite3.connect(db.as_uri()+"?mode=ro",uri=True)) as c:
        if not c.execute("select 1 from sqlite_master where type='table' and name='sentence_v31'").fetchone():
            return []
        return unpack(rows,c.execute("select id,sha,items from sentence_v31 order by id"),**options)


def distribution(items):
    """Quartiles across papers, with each paper weighted once."""
    papers = defaultdict(list)
    for it in items:
        papers[it["row"]["paper"]].append(it["values"])
    if not papers:
        return {}
    result = {"篇数":len(papers),"句数":len(items)}
    if len(papers)<4:
        return result
    for i,name in enumerate(MEASURES):
        points = []
        for a in papers.values():
            vs = [v[i] for v in a]
            points.append(median(vs) if i<5 else 100*sum(vs)/len(vs))
        result[name] = [round(v,2) for v in quantiles(points,n=4,method="inclusive")]
    return result


def profiles(items):
    groups = defaultdict(list)
    for it in items:
        groups["全文","全部"].append(it)
        groups["章节",it["row"]["standard"]].append(it)
        if it["row"].get("domain"):
            groups["领域",it["row"]["domain"]].append(it)
        for intent in it["intents"]:
            groups["意图",intent].append(it)
    return [dict(类别=k,范围=v,**distribution(group)) for (k,v),group in sorted(groups.items())]


def save(items,path):
    with path.open("w",encoding="utf-8-sig",newline="") as f:
        writer = csv.DictWriter(f,["类别","范围","篇数","句数",*MEASURES],lineterminator="\n")
        writer.writeheader()
        for profile in profiles(items):
            writer.writerow(profile)


def pair_stats(items):
    docs,counts = defaultdict(set),Counter()
    for it in items:
        for p in it["pairs"]:
            docs[tuple(p)].add(it["row"]["paper"])
            counts[tuple(p)]+=1
    return {p:(len(docs[p]),counts[p]) for p in counts}


def collocations(items,word="",minimum=2,limit=12):
    return [{"关系":p[0],"搭配":list(p[1:]),"篇数":n,"次数":m}
            for p,(n,m) in sorted(pair_stats(items).items(),key=lambda x:(-x[1][0],-x[1][1],x[0]))
            if n>=minimum and any(word in t for t in p[1:])][:limit]


def parse_draft(nlp,draft):
    edges = [[[w.text,w.upos,w.head,w.deprel] for w in s.words] for s in nlp(draft).sentences]
    result = features(draft,edges)
    if len(result)!=len(edges) or not result:
        raise ValueError("未能完整解析草稿")
    return result


# Editorial selection of short, transferable collocations. Counts are re-estimated.
PORTABLE = """建立模型 提出方法 采用方法 满足要求 提高精度 解决问题 分别表示
考虑影响 描述特性 研究影响 辨识参数 逐渐减小 发生变化 分析影响 提供依据
建立方程 提高效率 准确描述 分别对应 受到影响 忽略影响 产生振动 描述关系
分别计算 逐渐增大 结果表明 结果显示 采用模型 模型描述 采用策略 得到参数
采用方式 存在误差 得到模型 采用算法 提出算法 产生影响 分别降低""".split()


def export_pairs(items,path):
    with path.open("w",encoding="utf-8-sig",newline="") as f:
        writer = csv.writer(f,lineterminator="\n")
        writer.writerow(["关系","前项","后项","篇数","次数"])
        for p,(n,m) in sorted(pair_stats(items).items()):
            if "".join(p[1:]) in PORTABLE and n>=4:
                writer.writerow([*p,n,m])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db")
    p.add_argument("--cache",type=Path)
    p.add_argument("--install",action="store_true")
    p.add_argument("--csv",type=Path)
    p.add_argument("--usage",type=Path)
    a = p.parse_args()
    if a.install:
        if not a.db or not a.cache:
            p.error("安装需要明确指定 --db 和 --cache")
        db = Path(a.db).resolve(strict=True)
        with closing(sqlite3.connect(db.as_uri()+"?mode=rw",uri=True)) as conn,conn:
            conn.execute("begin immediate")
            install(conn,build(read_book.load(db),a.cache))
    items = load(a.db)
    if not items:
        p.error("未安装句级索引或样本不可用")
    if a.usage:
        export_pairs(items,a.usage)
    if a.csv:
        save(items,a.csv)
    print(json.dumps({"全库":distribution(items),"示范候选":sum(i["ok"] for i in items),
                      "跨篇搭配数":sum(n>=2 for n,m in pair_stats(items).values())},ensure_ascii=False))


if __name__=="__main__":
    main()
