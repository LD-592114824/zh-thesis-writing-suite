"""Local revision provenance. Only explicitly attested human pairs can be retrieved."""
import argparse
from pathlib import Path
import sqlite3
import json
import hashlib
import csv

SCHEMA = """CREATE TABLE IF NOT EXISTS revision_pairs(
 uid TEXT PRIMARY KEY,source TEXT,origin TEXT,intent TEXT,before_text TEXT,after_text TEXT,
 reason TEXT,approval TEXT,enabled INTEGER,created TEXT DEFAULT CURRENT_TIMESTAMP)"""
ORIGINS = ("作者","导师","机器","自拟")


def add(db,record):
    fields = ["来源","类型","意图","原稿","改稿","理由"]
    if not all(isinstance(record.get(k),str) and record[k].strip() for k in fields):
        raise ValueError("需有来源、类型、意图、原稿、改稿和理由")
    if record["类型"] not in ORIGINS or record["原稿"].strip()==record["改稿"].strip():
        raise ValueError("来源类型无效或没有改动")
    approval = str(record.get("确认依据") or "").strip()
    active = (record["类型"] in ORIGINS[:2] and bool(approval)
              and record.get("许可模仿") is True and record.get("人工原改") is True)
    if record.get("许可模仿") and not active:
        raise ValueError("机器稿、自拟稿或缺少人工来源与许可，不得进入示例")
    uid = hashlib.sha256((record["原稿"].strip()+"\0"+record["改稿"].strip()).encode()).hexdigest()
    db.execute(SCHEMA)
    db.execute("INSERT INTO revision_pairs VALUES (?,?,?,?,?,?,?,?,?,CURRENT_TIMESTAMP)",
               [uid]+[record[k] for k in fields]+[approval,int(active)])
    return uid


def approved(db,intent):
    return [dict(zip(("编号","原稿","改稿","理由"),row)) for row in db.execute(
        """SELECT uid,before_text,after_text,reason FROM revision_pairs WHERE intent=?
           AND enabled=1 AND origin IN ('作者','导师') AND length(trim(approval))>0
           ORDER BY created DESC LIMIT 3""",(intent,))]


def seed(db):
    db.execute(SCHEMA)
    path = Path(__file__).resolve().parents[1]/"corpus"/"examples.tsv"
    with path.open(encoding="utf-8-sig") as f:
        for r in csv.DictReader(f,delimiter="\t"):
            try:
                add(db,{"来源":"examples.tsv/"+r["专业"],"类型":"自拟","意图":r["表达"],
                        "原稿":r["原句（自拟）"],"改稿":r["修改稿（自拟）"],"理由":"演示"+r["表达"]})
            except sqlite3.IntegrityError:
                continue


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("db",type=Path)
    sub = p.add_mutually_exclusive_group(required=True)
    sub.add_argument("--seed",action="store_true")
    sub.add_argument("--add",type=Path)
    sub.add_argument("--approved")
    sub.add_argument("--revoke")
    args = p.parse_args()
    with sqlite3.connect(args.db) as con:
        con.execute(SCHEMA)
        if args.seed:
            seed(con)
        elif args.add:
            print(add(con,json.loads(args.add.read_text(encoding="utf-8-sig"))))
        elif args.revoke:
            print(con.execute("UPDATE revision_pairs SET enabled=0 WHERE uid=?",(args.revoke,)).rowcount)
        else:
            print(json.dumps(approved(con,args.approved),ensure_ascii=False))
