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
    """손실 증가분 = 상각비 증가 + 상각비 외 항목. 회계 항목을 나눈 것이며 경영상의 원인을 뜻하지 않는다.
    계속영업손익에 상각비를 더한 값은 이자·세금 등을 포함하므로 EBITDA나 영업현금흐름이 아니다."""
    pre = -f['loss_9m'] + f['da_9m']
    pre_prev = -f['loss_9m_prev'] + f['da_9m_prev']
    return dict(loss_increase=f['loss_9m'] - f['loss_9m_prev'], da_increase=f['da_9m'] - f['da_9m_prev'], pre_da=pre, pre_da_prev=pre_prev, pre_da_drop=pre_prev - pre)


def loss_offset_units(loss, units, margin):
    """추가 1대당 공헌이익(백만 원)이 margin일 때 현재 손실을 메우는 총판매량. loss는 십억 원.
    고정비와 전체 차종의 공헌이익으로 구한 손익분기점이 아니라, 현재 상태에서의 추가 필요량이다."""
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
    k['sales_to_capacity'] = k['annualized'] / f['capacity']     # 판매 ÷ 계획 능력. 생산 자료가 아니므로 가동률이 아니다
    # 중국 밖 물량: 상반기는 같은 공시 계열, 1~9월은 출처가 다른 두 집계의 차이
    k.update(outside_h1=f['h1_units'] - f['h1_domestic'], outside_share_h1=1 - f['h1_domestic'] / f['h1_units'])
    k.update(outside_run_h1=k['outside_h1'] * 2, outside_run_9m=k['outside_9m'] / 9 * 12)
    # 3. 손익: 1~9월 누적에서 상반기를 빼 3분기를 구한다
    pl = pd.DataFrame([
        dict(period='상반기', rev_2025=f['rev_h1_prev'], rev_2026=f['rev_h1'], loss_2025=f['loss_h1_prev'], loss_2026=f['loss_h1'], da_2025=f['da_h1_prev'], da_2026=f['da_h1']),
        dict(period='1~9월', rev_2025=f['rev_9m_prev'], rev_2026=f['rev_9m'], loss_2025=f['loss_9m_prev'], loss_2026=f['loss_9m'], da_2025=f['da_9m_prev'], da_2026=f['da_9m'])]).set_index('period')
    pl.loc['3분기(차감)'] = pl.loc['1~9월'] - pl.loc['상반기']
    for y in (2025, 2026):
        pl[f'loss_rate_{y}'] = pl[f'loss_{y}'] / pl[f'rev_{y}']
        pl[f'da_rate_{y}'] = pl[f'da_{y}'] / pl[f'rev_{y}']
    pl.reset_index().to_csv(OUT / 'pnl.csv', index=False, encoding='utf-8-sig')
    k.update(loss_bridge(f), loss_unit=f['loss_9m'] * 1000 / u9, da_unit=f['da_9m'] * 1000 / u9)
    # 2단계 통과 기준(월 1,800대)이 연간 손실의 몇 %를 메우는지 함께 계산한다
    year_loss = f['loss_9m'] / 9 * 12
    pd.DataFrame([dict(margin=x, annual=loss_offset_units(f['loss_9m'], u9, x) / 9 * 12, extra=year_loss * 1000 / x, to_capacity=loss_offset_units(f['loss_9m'], u9, x) / 9 * 12 / f['capacity'], gate_share=1800 * 12 * x / 1000 / year_loss) for x in (1, 2, 3, 4)]).to_csv(OUT / 'loss_offset.csv', index=False, encoding='utf-8-sig')
    # 3-1. 매출 구분: 현대차 연결실체의 매입(대부분 수출 물량으로 추정) / 그 밖의 매출(대부분 내수로 추정)
    sp = pd.DataFrame([dict(period='상반기', buy_2025=f['buy_h1_prev'], buy_2026=f['buy_h1']), dict(period='1~9월', buy_2025=f['buy_9m_prev'], buy_2026=f['buy_9m'])]).set_index('period')
    sp.loc['3분기(차감)'] = sp.loc['1~9월'] - sp.loc['상반기']
    for y in (2025, 2026):
        sp[f'other_{y}'] = pl[f'rev_{y}'] - sp[f'buy_{y}']
        sp[f'buy_share_{y}'] = sp[f'buy_{y}'] / pl[f'rev_{y}']
    sp.reset_index().to_csv(OUT / 'revenue_split.csv', index=False, encoding='utf-8-sig')
    n9, rev_drop = sp.loc['1~9월'], f['rev_9m_prev'] - f['rev_9m']
    dom_prev = f['dom_9m'] / (1 + f['dom_9m_yoy'])
    unit, unit_prev = n9.other_2026 / f['dom_9m'] * 1000, n9.other_2025 / dom_prev * 1000          # 대당 백만 원
    raw = r('bhmc_note13.csv').set_index('key').value_mkrw / 1000
    equity = raw.current_assets_2026 + raw.noncurrent_assets_2026 - raw.current_liabilities_2026 - raw.noncurrent_liabilities_2026
    k.update(other_drop=n9.other_2025 - n9.other_2026, other_drop_share=(n9.other_2025 - n9.other_2026) / rev_drop, dom_prev=dom_prev, dom_unit=unit, dom_unit_prev=unit_prev,
             dom_volume_effect=(f['dom_9m'] - dom_prev) * unit_prev / 1000, dom_price_effect=f['dom_9m'] * (unit - unit_prev) / 1000,
             export_unit_h1=f['buy_h1'] * 1000 / (f['h1_units'] - f['h1_domestic']), drop_margin=k['pre_da_drop'] / rev_drop, drop_margin_unit=k['pre_da_drop'] / rev_drop * unit,
             equity=equity, equity_months=equity / (f['loss_9m'] / 9), q3_dom=f['dom_9m'] - f['h1_domestic'], q3_dom_prev=dom_prev - f['h1_dom_prev'], exp_yoy_h1=f['h1_exp'] / f['h1_exp_prev'] - 1, buy_yoy_h1=f['buy_h1'] / f['buy_h1_prev'] - 1,
             buy_per_exp=f['buy_h1'] / f['h1_exp'] * 1000, buy_per_exp_prev=f['buy_h1_prev'] / f['h1_exp_prev'] * 1000,
             kia_buy_2025=f['kia_buy_2025'] / f['kia_rev_2025'], kia_buy_2024=f['kia_buy_2024'] / f['kia_rev_2024'])
    # 3-2. 같은 등급끼리 비교: 장거리 + 고급 주행보조 트림
    tr = r('trims.csv')
    top = tr[tr.role != '기본형'].set_index('model').street_price
    k.update(trim_gap_n7=top['아이오닉 V'] / top['닛산 N7'] - 1, trim_gap_m03=top['아이오닉 V'] / top['샤오펑 MONA M03'] - 1, units_vs_n7=778 / 1803, units_vs_m03=778 / 6037, ioniqv_per_dealer=778 / f['dealer_2026'])
    # 4. 가격대 구성
    b = m.pivot_table(index='band', columns='brand', values='units', aggfunc='sum', fill_value=0).reindex(['10만 미만', '10~15만', '15~20만', '20~30만'])
    b = b / b.sum()
    b['시장'] = [None, f['band_10_15'], f['band_10_30'] - f['band_10_15'] - f['band_20_30'], f['band_20_30']]
    b.reset_index().to_csv(OUT / 'price_bands.csv', index=False, encoding='utf-8-sig')
    # 5. 아이오닉 V 누적 도매 − 누적 소매. 운송 중 차량, 전시·시승차, 수출이 섞일 수 있어 딜러 재고가 아니다
    w = r('ioniqv_flow.csv')
    w['gap'] = (w.wholesale - w.retail).cumsum()
    w['months'] = w.gap / w.retail
    w.to_csv(OUT / 'ioniqv_gap.csv', index=False, encoding='utf-8-sig')
    k.update(ioniqv_ws=int(w.wholesale.sum()), ioniqv_rt=int(w.retail.sum()), ioniqv_gap=int(w.gap.iloc[-1]), ioniqv_months=w.months.iloc[-1])
    c = r('launch_curves.csv')
    first = c[c.months_since_launch == 1].set_index('model').units
    n7 = c[(c.model == '닛산 N7')].set_index('month').units
    k.update(first_vs_n7=first['아이오닉 V'] / first['닛산 N7'], first_vs_3x=first['아이오닉 V'] / first['토요타 보즈 3X'], now_vs_n7=778 / n7['2026-11'], n7_peak=int(n7.max()), n7_low=int(n7.min()))
    # 6. 2030년 목표(내수 30만 + 수출 20만)를 월 판매로 환산
    hy = m[m.brand == '현대']
    ice_m = hy[hy.type == '내연기관'].units.sum()
    gap = f['target_dom_2030'] / 12 - ice_m * .7
    k.update(cagr=(f['target_2030'] / k['annualized']) ** .25 - 1, dom_need=f['target_dom_2030'] / 12, dom_multiple=f['target_dom_2030'] / (f['dom_9m'] / 9 * 12), exp_multiple=f['target_exp_2030'] / k['outside_run_9m'], ev_need=gap, eq_n7_now=gap / n7['2026-11'], eq_n7_peak=gap / n7.max(), eq_l03=gap / 15693)
    # 7. 2027년 내수 시나리오(가정)
    s = r('assumptions.csv')
    s['ice_monthly_now'] = ice_m
    s['units_2027'] = [scenario(ice_m, z.ice_change, z.ev_monthly) for z in s.itertuples()]
    s['vs_2025'] = s.units_2027 / f['dom_2025'] - 1
    s.to_csv(OUT / 'scenarios.csv', index=False, encoding='utf-8-sig')
    k.update(kia_exp_2025=f['kia_2025_exp'] / (f['kia_2025_exp'] + f['kia_2025_dom']), kia_exp_h1=f['kia_h1_exp'] / f['kia_h1'], kia_margin_2025=f['kia_ni_2025'] / f['kia_rev_2025'], kia_margin_2024=f['kia_ni_2024'] / f['kia_rev_2024'],
             kia_rev_unit=f['kia_rev_2025'] * 1000 / (f['kia_2025_exp'] + f['kia_2025_dom']), kia_equity=f['kia_asset_2025'] - f['kia_liab_2025'], plant_cut=f['plant_last'] / f['plant_first'] - 1)
    (OUT / 'summary.json').write_text(json.dumps({a: float(v) for a, v in k.items()}, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({a: round(float(v), 4) for a, v in k.items()}, ensure_ascii=False, indent=1))
    for n in ('pnl', 'revenue_split', 'loss_offset', 'price_bands', 'ioniqv_gap', 'scenarios'):
        print(pd.read_csv(OUT / f'{n}.csv').round(3).to_string(), '\n')


if __name__ == '__main__':
    main()
