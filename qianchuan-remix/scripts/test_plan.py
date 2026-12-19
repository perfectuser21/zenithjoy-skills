import unittest
from plan import plan

class Planner(unittest.TestCase):
    def test_pair(self):
        d = dict(total=0, rows=[], clips=dict(A="甲",B="乙",C="丙",D="丁",E="戊"),
                 history=[], designs=[["A",["B","C"],"D"]])
        self.assertEqual(len(plan(d,2)),1)
        d["history"]=[["甲","乙","丁"]]
        self.assertEqual(plan(d,2),[])
        d["total"]=1
        with self.assertRaises(ValueError): plan(d,2)

    def test_evidence(self):
        def row(i,label,audit="审核通过",views=1):
            return dict(id=i,parts=[label],views=views,clicks=1,cost=10,net=20,net_orders=1,audit=audit)
        d=dict(total=3,rows=[row("1","中"),row("2","乙","审核不通过"),row("3","甲",views=0)],
               history=[],clips=dict(A="头",B="乙",C="甲",D="尾",E="中"),
               designs=[["A",["B","C","E"],"D"]])
        pair=plan(d,2)[0]["pair"]
        self.assertEqual(pair[0]["evidence"]["ids"],["1"])
        self.assertFalse(pair[1]["evidence"]["ids"])
        self.assertEqual(plan(d,1),[])
