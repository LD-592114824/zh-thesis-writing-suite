"""Build a separate local corpus from approved UTF-8 Markdown or text files."""
import argparse
import csv
from pathlib import Path
import re
import sqlite3
import tempfile

from public_corpus import table


def paragraphs(path):
    section = "正文"
    text = path.read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    # Accept ordinary Markdown headings even without a following blank line.
    text = re.sub(r"(?m)^(#{1,6}[ \t]+[^\n]*)$", r"\n\n\1\n\n", text)
    for block in re.split(r"\n[ \t]*\n+", text.strip()):
        block = block.strip()
        if re.match(r"^#{1,6}\s", block):
            section = block.lstrip("#").strip()
        elif block:
            yield section, block


def populate(con, manifest):
    con.executescript("""
    CREATE TABLE fulltext(
        id TEXT PRIMARY KEY, n INTEGER, paper TEXT, task TEXT DEFAULT '待核',
        reason TEXT DEFAULT '', limitnote TEXT DEFAULT '', ci TEXT, journal TEXT, title TEXT,
        year TEXT, decision TEXT DEFAULT '', quality TEXT, anchor TEXT DEFAULT '{}',
        doi TEXT, raw TEXT, section TEXT, standard TEXT, prev TEXT, next TEXT,
        eligible INTEGER, tid TEXT, labels TEXT DEFAULT '{}');
    CREATE TABLE domain_v4(paper TEXT PRIMARY KEY,doi TEXT,domain TEXT);
    CREATE TABLE split(paper TEXT PRIMARY KEY,role TEXT);
    CREATE TABLE review(id TEXT PRIMARY KEY,decision TEXT);
    CREATE TABLE society_rating(journal TEXT,society TEXT,year INTEGER,field TEXT,level TEXT);
    """)
    directory = manifest.resolve().parent
    catalog = {r["篇号"]:r for r in table("papers.csv")}
    ids = {k.upper():k for k in catalog}
    used, paths = set(), set()
    with manifest.open(encoding="utf-8-sig",newline="") as stream:
        for row in csv.DictReader(stream):
            paper = row["篇号"].strip().upper()
            paper = ids.get(paper,paper)
            if not re.fullmatch(r"[a-zA-Z0-9_-]{1,32}", paper) or paper in used:
                raise ValueError(f"重复或无效篇号 {paper}")
            path = (directory / row["文件"]).resolve(strict=True)
            if (not path.is_relative_to(directory) or path.suffix.lower() not in (".md",".txt")
                    or path in paths or not path.is_file()):
                raise ValueError(f"源文件不在清单目录、重复或格式不符 {paper}")
            used.add(paper)
            paths.add(path)
            meta = catalog.get(paper)
            if meta is None:
                meta = {k:row.get(k,"").strip() for k in ("题名","期刊","年份","DOI","CI最高分区")}
                if not meta["题名"]:
                    raise ValueError(f"自建篇号 {paper} 需填写题名")
            elif row.get("题名") and row["题名"].strip()!=meta["题名"]:
                raise ValueError(f"篇号 {paper} 与公开题名不符，自建论文可用 MY001 等新篇号")
            ci = meta["CI最高分区"] or "待核"
            if ci not in ("Q1","Q2","Q3","Q4","待核"):
                raise ValueError(f"未知分区 {paper}")
            decision = row["用途"].strip()
            if decision not in ("已核选用","只读"):
                raise ValueError("用途应填 已核选用 或 只读")
            eligible = int(ci in ("Q1","Q2") and decision=="已核选用")
            domain = row.get("领域","").strip()
            if domain:
                con.execute("insert into domain_v4 values(?,?,?)",
                            (paper,meta["DOI"] or "title:"+meta["题名"],domain))
            blocks = list(paragraphs(path))
            if not blocks:
                raise ValueError(f"没有正文 {paper}")
            for i,(section,raw) in enumerate(blocks,1):
                uid = f"{paper}-L{i:04d}"
                quality = "未推荐" if eligible else "仅供查阅"
                con.execute("""INSERT INTO fulltext
                    (id,n,paper,ci,journal,title,year,doi,raw,section,standard,prev,next,eligible,tid,quality)
                    VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (uid,i,paper,ci,meta["期刊"],meta["题名"],meta["年份"],meta["DOI"],
                     raw,section,section,f"{paper}-L{i-1:04d}" if i>1 else None,
                     f"{paper}-L{i+1:04d}" if i<len(blocks) else None,eligible,uid,quality))
    if not used:
        raise ValueError("清单为空")
    return len(used), con.execute("SELECT count(*) FROM fulltext").fetchone()[0]


def build(manifest, output):
    # Exclusive creation protects a previous database even if two imports run together.
    if output.exists():
        raise FileExistsError(f"目标文件已存在，请另选文件名 {output}")
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as folder:
        temporary = Path(folder)/"import.sqlite3"
        con = sqlite3.connect(temporary)
        try:
            with con:
                report = populate(con, manifest)
        finally:
            con.close()
        with output.open("xb") as stream:
            stream.write(temporary.read_bytes())
    return report


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest",type=Path)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    try:
        n,k=build(args.manifest,args.output)
    except (ValueError,KeyError,AttributeError,OSError,sqlite3.Error,csv.Error) as exc:
        parser.error(str(exc))
    print(f"已导入 {n} 篇，共 {k} 段。请用 --db 指向 {args.output}。")
