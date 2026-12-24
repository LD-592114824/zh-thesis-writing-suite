"""Private dependency parses -> portable, text-free paragraph locators."""
import argparse
from contextlib import closing
import csv
import hashlib
import json
from pathlib import Path
import sqlite3

TIPS = {
    "主语与动作":"先找哪个量发生变化，谁执行操作。检查原句的主语是否比抽象名词更贴近谓语。",
    "直接动宾":"读出动作和承受动作的对象。专业名词表示确定概念时，保留其完整写法。",
    "并列谓语":"观察哪些操作可共用主语。动作主体或适用条件改变时，注意原句在哪里重新交代。",
    "前置状语从句":"看前半句如何限制后半句。区分时间、条件与原因，不从先后关系推断因果。",
    "数量修饰":"对照数值修饰的对象、单位及基数，留意比较项与数值间的距离。",
    "谓后补语":"看结果或状态如何紧接谓语，判断补语是否提供了必要信息。",
}


def classify(edges):
    tags = set()
    for sent in edges:
        for i,(_,pos,head,rel) in enumerate(sent,1):
            if not 1<=head<=len(sent):
                continue
            parent = sent[head-1][1]
            dep = rel.split(":")[0]
            if dep=="nummod":
                tags.add("数量修饰")
            if parent!="VERB":
                continue
            if dep=="nsubj":
                tags.add("主语与动作")
            if dep=="obj":
                tags.add("直接动宾")
            if dep=="conj" and pos=="VERB":
                tags.add("并列谓语")
            if dep=="advcl" and i<head:
                tags.add("前置状语从句")
            if dep=="xcomp" and i>head:
                tags.add("谓后补语")
    return [t for t in TIPS if t in tags]


def digest(row):
    return hashlib.sha256(row["raw"].encode()).hexdigest()


def build(rows,cache):
    valid = {r["id"]:digest(r) for r in rows if not r["blocked"]}
    with closing(sqlite3.connect(cache.resolve(strict=True).as_uri()+"?mode=ro",uri=True)) as db:
        return [(k,s,"|".join(classify(json.loads(e)))) for k,s,e in
                db.execute("select id,sha,edges from deps order by id") if valid.get(k)==s]


def attach(records,path):
    with closing(sqlite3.connect(path.resolve(strict=True).as_uri()+"?mode=ro",uri=True)) as db:
        if not db.execute("select 1 from sqlite_master where type='table' and name='syntax_v3'").fetchone():
            return
        index = {k:(s,t) for k,s,t in db.execute("select id,sha,tags from syntax_v3")}
    for rec in records:
        r = rec["row"]
        sha,tags = index.get(r["id"],(None,""))
        if not r["blocked"] and sha==digest(r):
            rec["syntax"] = [t for t in tags.split("|") if t in TIPS]


def install(path,data):
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("begin immediate")
        db.execute("create table if not exists syntax_v3(id text primary key,sha text,tags text)")
        db.execute("delete from syntax_v3")
        db.executemany("insert into syntax_v3 values(?,?,?)",data)


if __name__=="__main__":
    import read_book
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db")
    p.add_argument("--cache",type=Path,required=True)
    p.add_argument("--csv",type=Path)
    p.add_argument("--install",action="store_true")
    a = p.parse_args()
    if not a.install and not a.csv:
        p.error("请选择 --install 或 --csv")
    if a.install and not a.db:
        p.error("安装时须明确指定 --db")
    rows = read_book.load(a.db)
    data = build(rows,a.cache)
    if len(data)!=sum(not r["blocked"] for r in rows):
        p.error("缓存不完整或语料有变动，先运行 parse_corpus.py")
    if a.install:
        install(read_book.resolve_db(a.db).expanduser().resolve(strict=True),data)
    if a.csv:
        with a.csv.open("w",encoding="utf-8-sig",newline="") as f:
            writer = csv.writer(f,lineterminator="\n")
            writer.writerow(["段号","句法线索"])
            writer.writerows((k,t) for k,s,t in data)
    print(len(data),{tag:sum(tag in t for k,s,t in data) for tag in TIPS})
