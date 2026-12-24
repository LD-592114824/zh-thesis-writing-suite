"""Build a private, resumable dependency cache for eligible text only."""
import argparse
import hashlib
from pathlib import Path
import json
import sqlite3
from contextlib import closing
from chinese_syntax_analysis import pipeline
import read_book


def fingerprint(text):
    return hashlib.sha256(text.encode("utf8")).hexdigest()


def build(rows,cache,nlp):
    entries = {r["id"]:r["raw"] for r in rows if not r["blocked"]}
    with closing(sqlite3.connect(cache)) as db:
        db.execute("create table if not exists deps(id text primary key,sha text,edges text)")
        prev = dict(db.execute("select id,sha from deps"))
        with db:
            db.executemany("delete from deps where id=?",[(k,) for k in prev if
                           k not in entries or prev[k]!=fingerprint(entries[k])])
        todo = [(k,s) for k,s in entries.items() if prev.get(k)!=fingerprint(s)]
        for start in range(0,len(todo),16):
            batch = todo[start:start+16]
            docs = nlp.bulk_process([s for k,s in batch])
            if len(docs)!=len(batch):
                raise ValueError("解析器返回段数不一致")
            with db:
                for (k,s),doc in zip(batch,docs):
                    edges = [[[w.text,w.upos,w.head,w.deprel] for w in sent.words]
                             for sent in doc.sentences]
                    db.execute("insert into deps values(?,?,?)",
                               (k,fingerprint(s),json.dumps(edges,ensure_ascii=False)))
            if start%160==0:
                print(start+len(batch),len(todo),flush=True)
        return db.execute("select count(*) from deps").fetchone()[0]


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db")
    p.add_argument("--model",type=Path,required=True)
    p.add_argument("--cache",type=Path,required=True)
    a = p.parse_args()
    import torch
    torch.set_num_threads(4)
    print(build(read_book.load(a.db),a.cache,pipeline(a.model)))
