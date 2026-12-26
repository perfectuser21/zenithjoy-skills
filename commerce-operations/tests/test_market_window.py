"""用本机只读 PostgreSQL 执行真实查询，四张表均由内存样本替代。"""
import hashlib
import json
import os
import shutil
import unittest
from datetime import datetime, timedelta, timezone
from uuid import UUID

import test_readback

DATABASE = """
import json
import subprocess
from pathlib import Path
ACCOUNT, PLAN, PID = SCOPE.split("/")
def q(text):
    return "'" + text.replace("'", "''") + "'"

class db:
    def sql(query):
        schemas = {
            "market": "research_scope uuid, keyword text, window_end date, video_key text, notion_id uuid, payload jsonb",
            "briefs": "research_scope uuid, shop uuid, product uuid, keyword text, window_end date, body jsonb",
            "runs": "id bigint, at timestamptz, phase text, scope text, status text, details jsonb",
            "bindings": "plan_page uuid, category uuid, product uuid, account text, plan text, platform_product text, active boolean",
        }
        if Path("daily").exists():
            schemas["market"] = "关键词 text, " + Path("daily").read_text()
        for name, rows in json.loads(Path("rows.json").read_text()).items():
            source = "jsonb_to_recordset(" + q(json.dumps(rows)) + "::jsonb) as fixture(" + schemas[name] + ")"
            query = query.replace("portfolio." + name, "(select * from " + source + ")")
        assert "portfolio." not in query
        return subprocess.check_output(["psql", "-XAtq", "-v", "ON_ERROR_STOP=1", "-d", "cecelia_scratch"],
                                       input=query, text=True).strip()
"""


@unittest.skipUnless(shutil.which("psql") and os.getenv("MARKET_SQL_TEST") == "1",
                     "设置 MARKET_SQL_TEST=1 在本机 cecelia_scratch 运行只读 SQL")
class MarketWindow(unittest.TestCase):
    cli = test_readback.Readback.cli
    local = test_readback.Readback.local

    def setUp(self):
        test_readback.Readback.setUp(self)
        plan, cat, shop, product, notion = [str(UUID(int=n)) for n in range(1, 6)]
        anchor = self.assets / "portfolio/anchor.json"
        anchor.parent.mkdir()
        anchor.write_text(json.dumps(dict(plan=plan, cat=cat, research_shop=shop)))
        now = datetime.now(timezone.utc)
        self.today = now.astimezone(timezone(timedelta(hours=8))).date()
        end = str(self.today - timedelta(days=1))
        scope = dict(shop=shop, category=cat, product=product)
        word = "消毒片"
        key = "a" * 64
        prefix = "/".join((shop, cat, product, word, end))
        video = hashlib.sha256((prefix + key).encode()).hexdigest()
        self.payload = dict(scope, period=str(self.today - timedelta(days=7)), key=key, title="PRIVATE", state="待核洗衣口播")
        self.row = dict(research_scope=cat, keyword=word, window_end=end, video_key=video,
                        notion_id=notion, payload=self.payload)
        self.run = dict(id=1, phase="调度", scope="market", status="完成", at=now.isoformat(),
                        details=dict(slot=str(self.today)))
        self.brief = dict(research_scope=cat, keyword=word, window_end=end, shop=shop, product=product,
                          body=dict(scope, keyword=word, samples=[key]))
        self.binding = dict(plan_page=plan, category=cat, product=product, account="A", plan="P",
                            platform_product="X", active=True)
        self.rows = dict(market=[self.row], runs=[self.run], briefs=[self.brief], bindings=[self.binding])

    def read(self):
        (self.root / "rows.json").write_text(json.dumps(self.rows))
        return self.local("market", DATABASE + f'\nroles["market"]["at"] = {self.run["at"]!r}')

    def test_complete(self):
        data = self.read()
        self.assertEqual(data["current"], [dict(keyword="消毒片", day=str(self.today), samples=1)])
        self.assertEqual(data["status"], "已核")

    def test_unproven(self):
        for obj, field, invalid in [
            (self.run, "status", ["未完成", None]),
            (self.run, "at", [(datetime.now(timezone.utc) + timedelta(minutes=n)).isoformat()
                              for n in (-1440, 10)]),
            (self.run, "details", [{}, {"slot": str(self.today - timedelta(days=1))}]),
            (self.brief["body"], "samples", [[], {}, ["b" * 64], ["a" * 64] * 2, [True]]),
            (self.brief["body"], "keyword", ["PRIVATE"]),
            (self.binding, "active", [False]),
            (self.row, "keyword", ["PRIVATE"]),
            (self.row, "video_key", ["b" * 64]),
            (self.row, "window_end", [None, str(self.today)]),
            (self.payload, "period", [None, str(self.today - timedelta(days=6))]),
            (self.payload, "state", ["用途不符或不明，排除", None]),
            (self.payload, "shop", [str(UUID(int=7))]),
            (self.row, "payload", [None, []]),
        ]:
            original = obj[field]
            for value in invalid:
                with self.subTest(field=field, value=value):
                    obj[field] = value
                    data = self.read()
                    self.assertFalse(data.get("current"))
                    self.assertEqual(data["status"], "待核")
            obj[field] = original

    def test_unrelated_rows_do_not_inflate_samples(self):
        self.rows["market"].extend([
            dict(self.row, research_scope=str(UUID(int=8))),
            dict(self.row, research_scope=str(UUID(int=9)), window_end=str(self.today)),
            dict(self.row, keyword="乙"),
        ])
        data = self.read()
        self.assertEqual(data["current"], [dict(keyword="消毒片", day=str(self.today), samples=1)])

    def test_daily_schema(self):
        for field in ("date", "day", "日期", "dt", "stat_date", "sample_date"):
            with self.subTest(field=field):
                (self.root / "daily").write_text(field + (" timestamp" if field == "sample_date" else " date"))
                daily = [{"关键词": "甲", field: str(self.today - timedelta(days=n))} for n in (0, 1, 0)]
                (self.root / "rows.json").write_text(json.dumps(dict(market=daily)))
                data = self.local("market", DATABASE)
                self.assertEqual(data["current"], [dict(keyword="甲", day=str(self.today), samples=2)])


class MarketShape(unittest.TestCase):
    setUp = test_readback.Readback.setUp
    cli = test_readback.Readback.cli
    local = test_readback.Readback.local

    def test_legacy_brackets(self):
        data = self.local("market", """
class db:
    def sql(query):
        day = now.astimezone(timezone(timedelta(hours=8))).date()
        return f"[甲]|{day}|3"
""")
        self.assertEqual(data["current"][0]["keyword"], "[甲]")

    def test_no_daily_fallback(self):
        for invalid in ({"window_end": None}, {"payload": []}, {"captured_at": "PRIVATE"},
                        {"samples": True}, {"samples": 0}, {"keyword": ["PRIVATE"]}):
            with self.subTest(invalid=invalid):
                data = self.local("market", f"""
class db:
    def sql(query):
        day = now.astimezone(timezone(timedelta(hours=8))).date()
        return [dict(keyword="甲", day=str(day), samples=1) | {invalid!r}]
""")
                self.assertFalse(data.get("current"))
                self.assertEqual(data["status"], "待核")
