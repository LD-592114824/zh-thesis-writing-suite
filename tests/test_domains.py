import sys,unittest,sqlite3
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import domains,voice_guidance as vg,public_corpus as pub

class DomainTests(unittest.TestCase):
    def setUp(self):
        self.items=[{"row":{"domain":v,"paper":str(i),"title":"试验","raw":"测量误差"}}
                    for i,v in enumerate(("甲","乙","丙",""))]

    def test_deep(self):
        self.assertEqual(domains.scope(self.items,"甲","deep",topic="误差"),self.items[:1])
        self.assertFalse(domains.scope(self.items,"甲","deep",topic="不匹配"))
        self.assertEqual(domains.scope(self.items,"甲"),self.items[:1])

    def test_transfer(self):
        self.assertEqual(domains.scope(self.items,"甲","transfer"),self.items[1:3])
        self.assertEqual(domains.scope(self.items,"甲","transfer","丙"),self.items[2:3])
        self.assertEqual(domains.scope(self.items,"外部领域","transfer","乙"),self.items[1:2])
        for opts in [("","deep"),("甲","transfer","甲"),("甲","deep","乙"),
                     ("错字","transfer"),("甲","transfer","","误差")]:
            with self.assertRaises(ValueError):
                domains.scope(self.items,*opts)

    def test_binding_and_override(self):
        row={"paper":"test","doi":"d"}
        c=sqlite3.connect(":memory:")
        c.execute("create table domain_v4(paper,doi,domain)")
        c.execute("insert into domain_v4 values('test','x','甲')")
        domains.annotate([row],c)
        self.assertFalse(row["domain"])
        c.execute("update domain_v4 set doi='D'")
        domains.annotate([row],c)
        self.assertEqual(row["domain"],"甲")
        c.close()

    def test_public(self):
        self.assertEqual(len(domains.catalog()),300)
        m=pub.search(domain="食品与加工工程")
        self.assertEqual(m["匹配篇数"],36)
        self.assertTrue(all(x["领域"]=="食品与加工工程" for x in m["来源定位（每篇至多一段）"]))
        self.assertFalse(pub.search(domain="不存在")["匹配篇数"])
        p=vg.context(None,"试验复现",public=True,domain="食品与加工工程",strategy="deep")
        self.assertFalse(p["示范"] or p["分布"] or p["公开搭配"])

    def test_no_technical_pair_in_transfer_prompt(self):
        pack={"意图":"条件比较","分布":{},"示范":[{"原句":"条件改变。","词语搭配":["来源术语"],
              "语序":[{"谓语":"特定谓语","结构":"主语与动作"}]}],
              "领域检索":{"策略":"transfer","执笔要求":domains.RULES["transfer"]}}
        with patch.object(vg,"prompt",return_value="材料"):
            text=vg.compose({},pack)
        self.assertNotIn("来源术语",text)
        self.assertNotIn("特定谓语",text)
        self.assertIn("主语与动作",text)
