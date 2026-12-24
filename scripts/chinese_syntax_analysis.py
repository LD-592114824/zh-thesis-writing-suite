"""Offline syntactic observations, with explicit model provenance."""
import argparse
from pathlib import Path
import json


def pipeline(directory):
    import stanza
    return stanza.Pipeline(lang="zh-hans",dir=str(directory),package=None,
                           processors={"tokenize":"gsdsimp","pos":"gsdsimp_nocharlm",
                                       "lemma":"gsdsimp_nocharlm","depparse":"gsdsimp_nocharlm"},
                           download_method=None,use_gpu=False,verbose=False)


def analyze(nlp,text):
    for sent in nlp(text).sentences:
        ws = sent.words
        edges = [{"词":w.text,"序号":w.id,"词性":w.upos,"关系":w.deprel,
                  "中心序号":w.head,"中心":ws[w.head-1].text if w.head else "ROOT",
                  "距离":abs(w.id-w.head) if w.head else 0} for w in ws]
        yield {"句":sent.text,"谓词候选":[w.text for w in ws if w.upos=="VERB" or not w.head],
               "主语候选":[w.text for w in ws if "subj" in w.deprel],
               "修饰及介词":[e for e in edges if e["关系"].split(":")[0] in
                          ("acl","amod","nmod","case","obl","compound")],
               "最长依存":max((e["距离"] for e in edges if e["关系"]!="punct"),default=0),
               "依存":edges}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("draft",type=Path)
    p.add_argument("--model",type=Path,required=True)
    a = p.parse_args()
    print(json.dumps({"来源":"Stanza zh-hans gsdsimp，机器估计，专业名词及公式需回读",
                      "分析":list(analyze(pipeline(a.model),a.draft.read_text(encoding="utf-8-sig")))},
                     ensure_ascii=False))
