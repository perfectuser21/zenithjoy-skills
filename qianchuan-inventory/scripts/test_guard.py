import unittest
from guard import preflight

class Floor(unittest.TestCase):
    def test_floor(self):
        rows=[dict(id=str(i),audit="审核不通过",views=0,clicks=0,warning=False,cost=0,orders=0) for i in range(103)]
        rows[0]["orders"]=1
        rows[1]["audit"]="通过可优化"
        rows[2]["cost"]=1
        self.assertEqual(preflight(rows,103,100)["eligible"][:1],["3"])
        self.assertEqual(len(preflight(rows,103,100)["eligible"]),3)
        self.assertEqual(preflight(rows,103,103)["eligible"],[])
        with self.assertRaises(ValueError):preflight(rows,104,100)
        with self.assertRaises(ValueError):preflight(rows+[rows[0]],104,100)

    def test_unknown(self):
        rows=[dict(id=str(i),audit="审核不通过",views=0,clicks=0,cost=0,orders=0) for i in range(4)]
        rows[1].update(warning=True)
        rows[2].update(warning=False,views=None)
        rows[3].update(warning=False,clicks=1)
        self.assertEqual(preflight(rows,4,1)["eligible"],[])
