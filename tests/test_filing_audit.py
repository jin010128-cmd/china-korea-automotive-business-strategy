import unittest, sys
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from analyze import facts, r
from filing_audit import raw_values, reconcile, liquidity, parent_bridge

class FilingAudit(unittest.TestCase):
    def setUp(self):self.raw=raw_values()
    def test_filing_values_have_known_source(self):
        d=r("bhmc_note13.csv")
        self.assertTrue(d.key.is_unique)
        self.assertTrue(set(d.source_id)<=set(r("sources.csv").source_id))
    def test_reported_inputs_reconcile_signed_units(self):
        a=reconcile(facts(),self.raw)
        self.assertEqual(len(a),6)
        self.assertTrue(a.match.all())
        self.assertLess(a.loc[a.key=="loss_9m","raw_signed_mkrw"].iloc[0],0)
    def test_liquidity_not_same_as_net_financial_debt(self):
        q=liquidity(self.raw,2026)
        self.assertEqual(q["net_assets_mkrw"],376840)
        self.assertEqual(q["working_capital_mkrw"],-1752580)
        self.assertEqual(q["net_cash_proxy_mkrw"],41156)
        self.assertAlmostEqual(q["current_ratio"],1911077/3663657)
    def test_parent_rollforward_and_source_adjustment(self):
        q=parent_bridge(self.raw)
        self.assertEqual(q.value_mkrw.iloc[:-1].sum(),q.value_mkrw.iloc[-1])
        self.assertNotEqual(self.raw["loss_9m"]*.5,self.raw["parent_equity_income"])
        self.assertEqual(self.raw["parent_share_net_assets"]+self.raw["parent_unrealized_other"],self.raw["parent_close"])
    def test_filing_cited_in_report(self):
        h=(ROOT/"docs/index.html").read_text(encoding="utf-8")
        self.assertIn('href="#S27"',h)
        self.assertNotIn("2026년 1~9월 수치는 보도에서 가져와 원 공시 대조가 남아 있다",h)
        self.assertIn("1,344.75",h)

if __name__=="__main__":unittest.main()
