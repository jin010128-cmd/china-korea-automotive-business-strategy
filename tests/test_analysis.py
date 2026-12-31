import json, re, sys, unittest
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from analyze import facts, loss_bridge, loss_offset_units, r, scenario


class TestData(unittest.TestCase):
    def test_every_row_has_a_known_source(self):
        ids = set(r('sources.csv').source_id)
        for n in ('facts', 'models', 'competitors', 'trims', 'launch_curves', 'ioniqv_flow'):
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


class TestDefinitions(unittest.TestCase):
    """합계가 맞는지가 아니라 정의가 다른 수치를 섞지 않았는지 확인한다."""
    def setUp(self):
        self.d = r('facts.csv').set_index('key')
        self.f = facts()

    def test_profit_inputs_share_unit_and_entity(self):
        for p in ('h1', '9m'):
            q = self.d.loc[[f'{a}_{p}{b}' for a in ('rev', 'loss') for b in ('', '_prev')]]
            self.assertEqual(set(q.unit), {'십억원'})
            self.assertTrue(q.scope.str.startswith('베이징현대').all())

    def test_reported_growth_matches_filings(self):
        for a, b in (('rev_9m', .001), ('rev_h1', .001), ('loss_h1', .002)):      # 보도의 증감률과 원 공시 금액을 대조
            self.assertAlmostEqual(self.f[a] / self.f[a + '_prev'] - 1, self.f[a + '_yoy'], delta=b)

    def test_target_split_adds_up(self):
        self.assertEqual(self.f['target_dom_2030'] + self.f['target_exp_2030'], self.f['target_2030'])

    def test_production_target_is_not_a_sales_target(self):
        self.assertIn('생산', self.d.scope['ioniqv_target'])
        self.assertNotIn('ioniqv_target', (ROOT / 'src/analyze.py').read_text(encoding='utf-8'))

    def test_bev_and_nev_are_separate(self):
        self.assertIn('PHEV', self.d.note['mkt_nev'])
        self.assertEqual(set(r('models.csv').type), {'내연기관', '순수전기'})

    def test_all_financials_come_from_filings(self):
        grade = r('sources.csv').set_index('source_id').grade
        q = self.d[self.d.unit == '십억원']
        for k, z in q.iterrows():
            self.assertTrue(all(grade[s] == 'A' for s in z.source_id.split(';')), k)

    def test_revenue_split_adds_up_and_is_plausible(self):
        s, p = (pd.read_csv(ROOT / f'outputs/{n}.csv').set_index('period') for n in ('revenue_split', 'pnl'))
        for y in (2025, 2026):
            self.assertTrue(((s[f'buy_{y}'] + s[f'other_{y}'] - p[f'rev_{y}']).abs() < 1e-6).all())
        # 금액으로 본 현대차 매입 비중과 대수로 본 중국 밖 판매 비중이 비슷해야 내수·수출로 해석할 수 있다
        self.assertAlmostEqual(s.buy_share_2026['상반기'], 1 - self.f['h1_domestic'] / self.f['h1_units'], delta=.03)

    def test_reported_volumes_support_the_split(self):
        # 별도 보도의 상반기 대수: 수출은 늘고 내수는 줄었다. 매입액과 나머지 매출의 방향과 같아야 한다
        self.assertGreater(self.f['h1_exp'], self.f['h1_exp_prev'])
        self.assertGreater(self.f['buy_h1'], self.f['buy_h1_prev'])
        self.assertAlmostEqual(self.f['h1_domestic'] / self.f['h1_dom_prev'] - 1, -.22, delta=.01)

    def test_trims_are_compared_within_the_same_role(self):
        t = r('trims.csv')
        self.assertTrue((t.groupby('role').model.nunique() == 3).all())
        self.assertTrue((t.street_price <= t.list_price).all())

    def test_wholesale_and_retail_are_never_added(self):
        w = r('ioniqv_flow.csv')
        g = pd.read_csv(ROOT / 'outputs/ioniqv_gap.csv')
        self.assertEqual(list(g.gap), list((w.wholesale - w.retail).cumsum()))


class TestAnalysis(unittest.TestCase):
    def setUp(self):
        self.f = facts()
        self.k = json.loads((ROOT / 'outputs/summary.json').read_text(encoding='utf-8'))

    def test_loss_bridge_adds_up(self):
        b = loss_bridge(self.f)
        self.assertAlmostEqual(b['da_increase'] + b['pre_da_drop'], b['loss_increase'])

    def test_offset_units_cover_the_loss(self):
        self.assertAlmostEqual((loss_offset_units(271.9, 118164, 2) - 118164) * 2 / 1000, 271.9)

    def test_revenue_per_unit_supports_export_inclusive_scope(self):
        self.assertLess(abs(self.k['rev_unit_9m'] / self.k['rev_unit_h1'] - 1), .1)
        self.assertGreater(self.f['rev_9m'] * 1000 / self.f['dom_9m'], 1.8 * self.k['rev_unit_h1'])     # 내수만이라고 보면 대당 매출이 두 배 가까이 된다

    def test_quarter_is_difference_of_cumulative(self):
        p = pd.read_csv(ROOT / 'outputs/pnl.csv').set_index('period')
        self.assertAlmostEqual(p.rev_2026['상반기'] + p.rev_2026['3분기(차감)'], p.rev_2026['1~9월'])

    def test_domestic_effects_add_up(self):
        self.assertAlmostEqual(self.k['dom_volume_effect'] + self.k['dom_price_effect'], -self.k['other_drop'])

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
