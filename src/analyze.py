"""공개 자료로 한국 완성차의 중국 사업을 분석한다. 실제 수치와 가정을 구분해 outputs/에 저장한다."""
import json
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'outputs'
r = lambda n: pd.read_csv(ROOT / 'data' / n)


def facts():
    d = r('facts.csv')
    assert d.key.is_unique
    return dict(zip(d.key, d.value))


def loss_bridge(f):
    """손실 증가분 = 상각비 증가 + 상각 전 손익 악화. 상각 전 손익은 이자 등을 포함한 근사치다."""
    pre = -f['loss_9m'] + f['da_9m']
    pre_prev = -f['loss_9m_prev'] + f['da_9m_prev']
    return dict(loss_increase=f['loss_9m'] - f['loss_9m_prev'], da_increase=f['da_9m'] - f['da_9m_prev'], pre_da=pre, pre_da_prev=pre_prev, pre_da_drop=pre_prev - pre)


def breakeven(loss, units, margin):
    """대당 추가 공헌이익(백만 원)이 margin일 때 손실을 없애는 데 필요한 총판매량. loss는 십억 원."""
    return units + loss * 1000 / margin


def scenario(ice_monthly, ice_change, ev_monthly):
    return 12 * (ice_monthly * (1 + ice_change) + ev_monthly)


def main():
    OUT.mkdir(exist_ok=True)
    f, m = facts(), r('models.csv')
    k = {}
    # 1. 시장: 내연기관은 전체에서 신에너지차를 뺀 값
    ice = f['mkt_retail'] - f['mkt_nev']
    ev = m[m.type == '순수전기'].units.sum()
    g = m.groupby('brand').units.sum()
    k.update(mkt_ice=ice, kr_total=int(m.units.sum()), kr_ev=int(ev), kr_ice=int(m.units.sum() - ev), kr_share=m.units.sum() / f['mkt_retail'], kr_ice_share=(m.units.sum() - ev) / ice, kr_ev_share=ev / f['mkt_nev'],
             hy_ev_mix=m[(m.brand == '현대') & (m.type == '순수전기')].units.sum() / g['현대'], kia_ev_mix=m[(m.brand == '기아') & (m.type == '순수전기')].units.sum() / g['기아'])
    # 2. 판매 정의 검증: 1~11월 누적에서 10·11월을 빼면 1~9월, 회사 발표 상반기를 빼면 3분기
    u9 = f['bhmc_ytd'] - f['bhmc_oct'] - f['bhmc_nov']
    k.update(units_9m=u9, units_q3=u9 - f['h1_units'], rev_unit_h1=f['rev_h1'] * 1000 / f['h1_units'], rev_unit_9m=f['rev_9m'] * 1000 / u9, outside_9m=u9 - f['dom_9m'], outside_share_9m=1 - f['dom_9m'] / u9,
             bhmc_yoy=f['bhmc_ytd'] / f['bhmc_ytd_prev'] - 1, annualized=f['bhmc_ytd'] / 11 * 12)
    k['utilization'] = k['annualized'] / f['capacity']
    # 3. 손익: 상반기와 3분기 누적의 차이로 3분기를 역산
    rev9p, revhp, losshp = f['rev_9m'] / (1 + f['rev_9m_yoy']), f['rev_h1'] / (1 + f['rev_h1_yoy']), f['loss_h1'] / (1 + f['loss_h1_yoy'])
    pl = pd.DataFrame([
        dict(period='상반기', rev_2025=revhp, rev_2026=f['rev_h1'], loss_2025=losshp, loss_2026=f['loss_h1'], da_2025=f['da_h1_prev'], da_2026=f['da_h1']),
        dict(period='1~9월', rev_2025=rev9p, rev_2026=f['rev_9m'], loss_2025=f['loss_9m_prev'], loss_2026=f['loss_9m'], da_2025=f['da_9m_prev'], da_2026=f['da_9m'])]).set_index('period')
    pl.loc['3분기(역산)'] = pl.loc['1~9월'] - pl.loc['상반기']
    for y in (2025, 2026):
        pl[f'loss_rate_{y}'] = pl[f'loss_{y}'] / pl[f'rev_{y}']
        pl[f'da_rate_{y}'] = pl[f'da_{y}'] / pl[f'rev_{y}']
    pl.reset_index().to_csv(OUT / 'pnl.csv', index=False, encoding='utf-8-sig')
    k.update(loss_bridge(f), loss_unit=f['loss_9m'] * 1000 / u9, da_unit=f['da_9m'] * 1000 / u9)
    pd.DataFrame([dict(margin=x, units_9m=breakeven(f['loss_9m'], u9, x), annual=breakeven(f['loss_9m'], u9, x) / 9 * 12, utilization=breakeven(f['loss_9m'], u9, x) / 9 * 12 / f['capacity']) for x in (1, 2, 3, 4)]).to_csv(OUT / 'breakeven.csv', index=False, encoding='utf-8-sig')
    # 4. 가격대 구성
    b = m.pivot_table(index='band', columns='brand', values='units', aggfunc='sum', fill_value=0).reindex(['10만 미만', '10~15만', '15~20만', '20~30만'])
    b = b / b.sum()
    b['시장'] = [None, f['band_10_15'], f['band_10_30'] - f['band_10_15'] - f['band_20_30'], f['band_20_30']]
    b.reset_index().to_csv(OUT / 'price_bands.csv', index=False, encoding='utf-8-sig')
    # 5. 아이오닉 V 유통 재고 추정: 누적 도매 − 누적 소매
    w = r('ioniqv_flow.csv')
    w['stock'] = (w.wholesale - w.retail).cumsum()
    w['months'] = w.stock / w.retail
    w.to_csv(OUT / 'ioniqv_stock.csv', index=False, encoding='utf-8-sig')
    k.update(ioniqv_ws=int(w.wholesale.sum()), ioniqv_rt=int(w.retail.sum()), ioniqv_stock=int(w.stock.iloc[-1]), ioniqv_months=w.months.iloc[-1], ioniqv_hit=w.retail.iloc[-1] / (f['ioniqv_target'] / 12))
    c = r('launch_curves.csv')
    first = c[c.months_since_launch == 1].set_index('model').units
    n7 = c[(c.model == '닛산 N7')].set_index('month').units
    k.update(first_vs_n7=first['아이오닉 V'] / first['닛산 N7'], first_vs_3x=first['아이오닉 V'] / first['토요타 보즈 3X'], now_vs_n7=778 / n7['2026-11'], n7_peak=int(n7.max()), n7_low=int(n7.min()))
    # 6. 2030년 50만 대 목표를 월 판매로 환산: 수출은 2026년 상반기 추정치를 연간화해 고정
    exp = (f['h1_units'] - f['h1_domestic']) * 2
    hy = m[m.brand == '현대']
    ice_m = hy[hy.type == '내연기관'].units.sum()
    gap = (f['target_2030'] - exp) / 12 - ice_m * .7
    k.update(cagr=(f['target_2030'] / k['annualized']) ** .25 - 1, export_run=exp, dom_need=(f['target_2030'] - exp) / 12, ev_need=gap, eq_n7_now=gap / n7['2026-11'], eq_n7_peak=gap / n7.max(), eq_l03=gap / 15693)
    # 7. 2027년 내수 시나리오(가정)
    s = r('assumptions.csv')
    s['ice_monthly_now'] = ice_m
    s['units_2027'] = [scenario(ice_m, z.ice_change, z.ev_monthly) for z in s.itertuples()]
    s['vs_2025'] = s.units_2027 / f['dom_2025'] - 1
    s.to_csv(OUT / 'scenarios.csv', index=False, encoding='utf-8-sig')
    k.update(kia_exp_2025=f['kia_2025_exp'] / (f['kia_2025_exp'] + f['kia_2025_dom']), kia_exp_h1=f['kia_h1_exp'] / f['kia_h1'], plant_cut=f['plant_last'] / f['plant_first'] - 1)
    (OUT / 'summary.json').write_text(json.dumps({a: float(v) for a, v in k.items()}, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({a: round(float(v), 4) for a, v in k.items()}, ensure_ascii=False, indent=1))
    for n in ('pnl', 'breakeven', 'price_bands', 'ioniqv_stock', 'scenarios'):
        print(pd.read_csv(OUT / f'{n}.csv').round(3).to_string(), '\n')


if __name__ == '__main__':
    main()
