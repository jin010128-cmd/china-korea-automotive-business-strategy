import json, re, sys, unittest
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from analyze import breakeven, facts, loss_bridge, r, scenario


class TestData(unittest.TestCase):
    def test_every_row_has_a_known_source(self):
        ids = set(r('sources.csv').source_id)
        for n in ('facts', 'models', 'competitors', 'launch_curves', 'ioniqv_flow'):
            for s in r(f'{n}.csv').source_id:
                self.assertTrue(set(s.split(';')) <= ids, (n, s))

    def test_model_sums_match_published_totals(self):
        g = r('models.csv').groupby('brand').units.sum()
        self.assertEqual((g['현대'], g['기아']), (5891, 4254))

    def test_competitor_values_match_model_table(self):
        m = r('models.csv').set_index('model')
        for z in r('competitors.csv').itertuples():
            if z.model in m.index:
                self.assertEqual((z.units_2026_11, z.price_mid), (m.units[z.model], m.price_mid[z.model]))


class TestAnalysis(unittest.TestCase):
    def setUp(self):
        self.f = facts()
        self.k = json.loads((ROOT / 'outputs/summary.json').read_text(encoding='utf-8'))

    def test_loss_bridge_adds_up(self):
        b = loss_bridge(self.f)
        self.assertAlmostEqual(b['da_increase'] + b['pre_da_drop'], b['loss_increase'])

    def test_breakeven_removes_the_loss(self):
        self.assertAlmostEqual((breakeven(271.9, 118164, 2) - 118164) * 2 / 1000, 271.9)

    def test_revenue_per_unit_supports_export_inclusive_scope(self):
        self.assertLess(abs(self.k['rev_unit_9m'] / self.k['rev_unit_h1'] - 1), .1)
        self.assertGreater(self.f['rev_9m'] * 1000 / self.f['dom_9m'], 1.8 * self.k['rev_unit_h1'])     # 내수만이라고 보면 대당 매출이 두 배 가까이 된다

    def test_quarter_is_difference_of_cumulative(self):
        p = pd.read_csv(ROOT / 'outputs/pnl.csv').set_index('period')
        self.assertAlmostEqual(p.rev_2026['상반기'] + p.rev_2026['3분기(역산)'], p.rev_2026['1~9월'])

    def test_scenario(self):
        self.assertEqual(scenario(100, -.5, 50), 1200)

    def test_report_citations_resolve(self):
        t = (ROOT / 'docs/index.html').read_text(encoding='utf-8')
        ids = set(re.findall(r'id="([^"]+)"', t))
        for h in re.findall(r'href="#([^"]+)"', t):
            self.assertIn(h, ids)
        for s in r('sources.csv').source_id:
            self.assertTrue(f'href="#{s}"' in t, s)


if __name__ == '__main__':
    unittest.main()
