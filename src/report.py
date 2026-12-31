"""outputs/의 결과로 한국어 보고서(docs/index.html)를 만든다."""
import base64, io, json
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from analyze import OUT, ROOT, facts, r

font = '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
if Path(font).exists():
    font_manager.fontManager.addfont(font)
    plt.rcParams['font.family'] = font_manager.FontProperties(fname=font).get_name()
else:
    plt.rcParams['font.sans-serif'] = ['Malgun Gothic', 'AppleGothic', 'NanumGothic', 'DejaVu Sans']
INK, MUTED, TEAL, ORANGE, BLUE, GRAY = '#1a2939', '#5b6b7e', '#009080', '#c96a1e', '#1f6fc0', '#93a1b1'
plt.rcParams.update({'axes.spines.top': False, 'axes.spines.right': False, 'axes.spines.left': False, 'axes.edgecolor': '#c9d3dd', 'axes.labelcolor': MUTED, 'xtick.color': MUTED, 'ytick.color': MUTED,
                     'axes.grid': True, 'grid.color': '#e3e9ef', 'axes.axisbelow': True, 'ytick.left': False, 'figure.dpi': 140, 'axes.unicode_minus': False, 'axes.titlesize': 12, 'axes.titlecolor': INK, 'axes.titlelocation': 'left'})
f, K = facts(), json.loads((OUT / 'summary.json').read_text(encoding='utf-8'))
o = lambda n: pd.read_csv(OUT / f'{n}.csv')
FILING = json.loads((OUT / 'filing_summary.json').read_text(encoding='utf-8'))
LIQ = o('bhmc_liquidity')
P, B, G, T, S = o('pnl').set_index('period'), o('loss_offset'), o('price_bands').set_index('band'), o('ioniqv_gap'), o('scenarios')
V, TR = o('revenue_split').set_index('period'), r('trims.csv').fillna('')
M, C, L, SRC = r('models.csv'), r('competitors.csv').fillna(''), r('launch_curves.csv'), r('sources.csv')
pct = lambda v, k=1: f'{v:.{k}%}'
n = lambda v: f'{v:,.0f}'
man = lambda v: f'{v / 10000:.1f}만'          # 대수를 만 단위로
eok = lambda v: f'{v * 10:,.0f}'               # 십억 원을 억 원으로
tbl = lambda rows, cols: '<div class="scroll">' + pd.DataFrame(rows, columns=cols).to_html(index=False, border=0) + '</div>'
ref = lambda *s: '<sup>' + ' '.join(f'<a href="#{x}">[{x[1:]}]</a>' for x in s) + '</sup>'


def img(fig, name, alt):
    fig.tight_layout()
    fig.savefig(OUT / 'figures' / f'{name}.png', bbox_inches='tight', facecolor='white')
    b = io.BytesIO()
    fig.savefig(b, format='png', bbox_inches='tight', facecolor='white')
    plt.close(fig)
    return f'<img alt="{alt}" src="data:image/png;base64,{base64.b64encode(b.getvalue()).decode()}">'


# 그림 1: 집단별 침투율과 현대·기아
fig, ax = plt.subplots(figsize=(8.4, 3.4))
names, v = ['중국 브랜드', '전체 시장', '럭셔리 브랜드', '주류 합작 브랜드', '현대', '기아'], [f['pen_local'], f['pen_all'], f['pen_lux'], f['pen_jv'], K['hy_ev_mix'], K['kia_ev_mix']]
ax.barh(names[::-1], [x * 100 for x in v[::-1]], color=[TEAL, TEAL] + [GRAY] * 4, height=.6)
for i, x in enumerate(v[::-1]):
    ax.text(x * 100 + 1, i, pct(x), va='center', color=INK, fontsize=10)
ax.grid(axis='y', visible=False)
ax.set(xlim=(0, 100), xlabel='소매 판매 중 신에너지차 비중 (%)', title='시장은 73%가 신에너지차, 현대는 19%, 기아는 거의 0%')
i1 = img(fig, 'penetration', '집단별 신에너지차 침투율')
# 그림 2: 가격 중간값과 판매량
fig, ax = plt.subplots(figsize=(8.4, 4))
for z in C.itertuples():
    c = TEAL if z.brand_type.startswith('한국') else BLUE if z.brand_type.startswith('일본') else GRAY
    ax.scatter(z.price_mid, z.units_2026_11, s=95, color=c, edgecolor='white', linewidth=2, zorder=3)
    ax.annotate(f'{z.model}  {z.units_2026_11:,}대', (z.price_mid, z.units_2026_11), xytext=(9, 5), textcoords='offset points', color=INK, fontsize=10)
ax.set(xlim=(11, 16.4), ylim=(-600, 18000), xlabel='권장가 범위의 중간값 (만 위안)', ylabel='2026년 11월 소매 (대)', title='아이오닉 V는 권장가가 가장 낮지만 778대에 그쳤다')
i2 = img(fig, 'price_volume', '권장가 중간값과 소매 판매량')
# 그림 3: 출시 후 판매
fig, ax = plt.subplots(figsize=(8.4, 3.9))
for name, c in (('토요타 보즈 3X', GRAY), ('닛산 N7', BLUE), ('아이오닉 V', TEAL)):
    q = L[L.model == name]
    ax.plot(q.months_since_launch, q.units, color=c, linewidth=2, marker='o', markersize=7)
ax.text(8.4, 10250, '토요타 보즈 3X', color=INK, fontsize=10)
ax.text(12.6, 1550, '닛산 N7', color=INK, fontsize=10)
ax.text(2.3, 350, '아이오닉 V', color=INK, fontsize=10)
ax.set(xlabel='첫 온전한 판매월부터의 개월 수', ylabel='월 판매 (대)', ylim=(0, 11800), xticks=[1, 2, 4, 6, 8, 10, 13, 19], title='합작 전기차는 성공과 급락이 모두 있었다')
i3 = img(fig, 'launch', '합작 전기차 출시 후 월 판매')
# 그림 4: 손실과 상각비
fig, ax = plt.subplots(figsize=(8.4, 3.6))
vals = [('손실\n2025년 1~9월', f['loss_9m_prev'], GRAY), ('상각비\n증가', K['da_increase'], ORANGE), ('상각비 외\n항목', K['pre_da_drop'], BLUE), ('손실\n2026년 1~9월', f['loss_9m'], TEAL)]
base = 0
for i, (a, v_, c) in enumerate(vals):
    b0 = 0 if i in (0, 3) else base
    ax.bar(i, v_ * 10, bottom=b0 * 10, color=c, width=.55)
    ax.text(i, (b0 + v_ + 5) * 10, eok(v_) if i in (0, 3) else f'+{eok(v_)}', ha='center', color=INK, fontsize=10)
    base = v_ if i == 0 else base + v_
ax.set_xticks(range(4), [x[0] for x in vals])
ax.grid(axis='x', visible=False)
ax.set(ylabel='억 원', ylim=(0, 3100), title='손실 증가분을 회계 항목으로 나누면 3분의 1이 상각비다')
i4 = img(fig, 'loss_bridge', '베이징현대 손실 증가 분해')

# 그림 5: 매출을 산 곳별로 나누기
fig, axs = plt.subplots(1, 2, figsize=(8.4, 3.6), width_ratios=(1, 1))
for ax, p_ in zip(axs, ('1~9월', '3분기(차감)')):
    z = V.loc[p_]
    for i, y in enumerate((2025, 2026)):
        a_, b_ = z[f'buy_{y}'] * 10, z[f'other_{y}'] * 10
        ax.bar(i, a_, color=GRAY, width=.55)
        ax.bar(i, b_, bottom=a_, color=TEAL, width=.55)
        ax.text(i, a_ / 2, f'현대차 매입\n{a_:,.0f}', ha='center', va='center', color='white', fontsize=9)
        ax.text(i, a_ + b_ / 2, f'그 밖의 매출\n{b_:,.0f}', ha='center', va='center', color='white', fontsize=9)
    ax.set_xticks([0, 1], ['2025년', '2026년'])
    ax.grid(axis='x', visible=False)
    ax.set_title(p_.replace('(차감)', ''))
axs[0].set_ylabel('억 원')
i5 = img(fig, 'revenue_split', '베이징현대 매출을 현대차 매입과 그 밖의 매출로 나눈 그림')

q3, h1, y9 = P.loc['3분기(차감)'], P.loc['상반기'], P.loc['1~9월']
t_def = tbl([
 ('회사 발표 총판매', '2026년 상반기', n(f['h1_units']), '내수와 수출'), ('현대차 중국 시장 판매', '2026년 상반기', '약 ' + n(f['h1_domestic']), '내수만'), ('CPCA 집계', '2026년 1~11월', n(f['bhmc_ytd']), '기사에 설명 없음. 아래 검산으로 수출 포함으로 추정'),
 ('소매 집계', '2026년 11월', n(M[M.brand == '현대'].units.sum()), '중국 내 소매만')], ['수치', '기간', '대수', '범위'])
t_pl = tbl([(a, f'{eok(z.rev_2025)} → {eok(z.rev_2026)}', pct(z.rev_2026 / z.rev_2025 - 1), f'{eok(z.loss_2025)} → {eok(z.loss_2026)}', f'{pct(z.loss_rate_2025)} → {pct(z.loss_rate_2026)}', f'{pct(z.da_rate_2025)} → {pct(z.da_rate_2026)}') for a, z in P.iterrows()],
 ['기간', '매출(억 원, 2025 → 2026)', '매출 증감', '계속영업손실(억 원)', '손실률', '상각비 ÷ 매출'])
t_be = tbl([(f'{z.margin}00만 원', '약 ' + man(z.annual) + ' 대', '약 ' + man(z.extra) + ' 대', pct(z.gate_share, 0)) for z in B.itertuples()], ['추가 1대당 공헌이익(가정)', '현재 손실을 메우는 연간 총판매', '지금보다 더 팔아야 할 대수', '월 1,800대 신차 한 종이 메우는 손실'])
t_band = tbl([(a, '자료 없음' if pd.isna(z['시장']) else pct(z['시장'], 0), pct(z['현대']), pct(z['기아'])) for a, z in G.iterrows()], ['가격대(위안)', '시장(2026년)', '현대(11월)', '기아(11월)'])
t_model = tbl([(z.brand, z.model, z.type, n(z.units), z.band) for z in M.sort_values('units', ascending=False).itertuples()], ['브랜드', '차종', '동력', '11월 소매', '가격대'])
t_trim = tbl([(z.role, z.model, z.list_price, z.street_price, f'{z.length_mm:,} / {z.wheelbase_mm:,}', f'{z.range_km:.0f}' if z.range_km != '' else '확인 필요', z.fast_charge_min, z.adas) for z in TR.itertuples()], ['등급', '차종', '권장가(만 위안)', '한시 할인가', '전장 / 축간거리(mm)', 'CLTC 주행거리(km)', '30→80% 충전(분)', '주행보조'])
t_split = tbl([(a, f'{eok(z.buy_2025)} → {eok(z.buy_2026)}', pct(z.buy_2026 / z.buy_2025 - 1), f'{eok(z.other_2025)} → {eok(z.other_2026)}', pct(z.other_2026 / z.other_2025 - 1), f'{pct(z.buy_share_2025, 0)} → {pct(z.buy_share_2026, 0)}') for a, z in V.iterrows()], ['기간', '현대차가 산 금액(억 원)', '증감', '그 밖의 매출(억 원)', '증감', '현대차 매입 비중'])
t_comp = tbl([(z.model, z.brand_type, z.price_mid, n(z.units_2026_11), z.adas, z.cockpit, z.note) for z in C.itertuples()], ['차종', '구분', '권장가 중간값(만 위안)', '11월 소매', '주행보조', '콕핏 칩', '비고'])
t_stock = tbl([(z.month, n(z.wholesale), n(z.retail), n(z.gap)) for z in T.itertuples()], ['월', '도매', '소매', '누적 도매 − 누적 소매'])
t_s = tbl([(z.scenario, pct(z.ice_change, 0), n(z.ev_monthly), '약 ' + man(z.units_2027), pct(z.vs_2025, 0), z.basis) for z in S.itertuples()], ['시나리오', '내연기관 증감', '전기차 월 판매', '2027년 내수', '2025년 대비', '의미'])
css = """*{box-sizing:border-box}body{margin:0;background:#eff3f7;color:#1a2939;font:16px/1.75 system-ui,-apple-system,"Malgun Gothic","Apple SD Gothic Neo","Noto Sans KR","Noto Sans CJK KR",sans-serif;word-break:keep-all}main{max-width:1000px;margin:auto;padding:28px 24px 60px}header{background:#18354c;color:#fff;padding:30px 34px;border-radius:14px}header p{margin:4px 0;color:#d4e1ea}h1{font-size:29px;line-height:1.35;margin:6px 0 10px}h2{font-size:22px;margin:0 0 10px;line-height:1.4}h3{font-size:17px;margin:22px 0 6px}p{margin:9px 0}section{background:#fff;border:1px solid #dfe7ee;border-radius:12px;padding:26px 30px;margin-top:18px}nav{display:flex;flex-wrap:wrap;gap:8px;margin:14px 0}nav a{color:#235e8a;text-decoration:none;background:#fff;border:1px solid #dce5ee;border-radius:8px;padding:5px 11px;font-size:15px}a{color:#235e8a}sup a{text-decoration:none;font-size:11.5px}.scroll{overflow-x:auto}table{width:100%;border-collapse:collapse;font-size:14.5px;margin:10px 0;font-variant-numeric:tabular-nums}th,td{text-align:left;padding:8px 10px;border-bottom:1px solid #e2e9ef;vertical-align:top}th{background:#eaf0f5}img{display:block;max-width:100%;height:auto;margin:12px auto}.n{background:#fff4e5;border-radius:8px;padding:12px 16px;margin:12px 0}.m{color:#5b6b7e;font-size:14.5px}details{margin-top:12px}summary{cursor:pointer;color:#235e8a}@media(max-width:700px){main{padding:12px}header,section{padding:18px}h1{font-size:23px}td,th{min-width:84px}}"""
body = f"""<section id="answer"><h2>핵심 결론</h2>
<p><b>질문: 현대차는 중국 사업의 판매, 제품 경쟁력, 수익성을 어떤 순서로 개선해야 하는가?</b> 베이징현대를 주 사례로, 위에다기아를 비교 사례로 분석했다.</p><ul>
<li><b>줄어드는 시장에 남아 있다.</b> 2026년 11월 현대·기아의 점유율은 내연기관 시장에서 {pct(K['kr_ice_share'])}, 신에너지차 시장에서 {pct(K['kr_ev_share'], 2)}다. 그 내연기관 시장이 1년 새 {pct(-f['mkt_ice_yoy'], 0)} 줄었다.</li>
<li><b>전면 가격 인하를 뒷받침할 근거가 아직 부족하다.</b> 아이오닉 V는 비교한 5개 차종 중 권장가가 가장 낮지만 11월 소매는 {n(778)}대였다. 실거래가와 구매 포기 이유를 먼저 확인해야 한다.</li>
<li><b>줄어든 매출은 대부분 중국 내수다.</b> 1~9월 매출 감소분의 {pct(K['other_drop_share'], 0)}가 현대차가 사 가지 않은 매출(대부분 내수로 추정)에서 나왔다. 3분기에는 이 매출이 {pct(1 - V.loc['3분기(차감)'].other_2026 / V.loc['3분기(차감)'].other_2025, 0)} 줄었다.</li>
<li><b>손실을 수출 탓으로 볼 수 없다.</b> 수출 비중이 {pct(K['kia_exp_2025'], 0)}인 위에다기아는 2025년에 {eok(f['kia_ni_2025'])}억 원의 순이익을 냈다. 중국 밖 판매가 절반가량인 베이징현대는 2026년 1~9월 {eok(f['loss_9m'])}억 원의 손실을 냈다. 확인할 것은 수출 여부가 아니라 차종별 수익성과 고정비다.</li>
<li><b>시간이 많지 않다.</b> 9월 말 자본은 {eok(K['equity'])}억 원이다. 지금 속도로 손실이 이어지면 약 {K['equity_months']:.0f}개월분이다.</li>
<li><b>제안:</b> 판매 대수 목표보다 먼저 <b>① 차종별·시장별 수익성 확인, ② 10~15만 위안 신에너지차에 집중, ③ 단계별 통과 기준을 정한 투자</b> 순서로 진행한다.</li></ul>
<p class="m">시장 자료 기준일 2026-12-31 · 재무 검증 2027-01-01. 2026년 1~9월 베이징현대 매출·계속영업손익·상각비와 전년 동기 값을 DART 원 공시 연결 주석 13에 대조했다. <b>6개 입력값 모두 기존 반올림 값과 일치한다.</b>{ref("S27")}</p></section>
<section id="market"><h2>1. 시장: 전체는 줄고, 내연기관은 더 빨리 줄었다</h2>
<p>2026년 1~11월 중국 승용차 소매는 1,670만 대로 {pct(-f['mkt_ytd_yoy'])} 줄었다. 신에너지차도 {pct(-f['nev_ytd_yoy'], 0)} 줄었지만 감소 폭이 작아, 11월 침투율은 {pct(f['pen_all'])}까지 올랐다.{ref('S01')}</p>{i1}
<p class="m">시장과 브랜드 집단은 CPCA, 현대·기아는 업계 매체가 정리한 소매 집계다. 두 집계의 방법이 같지 않아 큰 차이만 읽어야 한다.{ref('S01', 'S03', 'S04')}</p>
<ul><li><b>합작 브랜드도 전환은 가능하다.</b> 11월 주류 합작 브랜드의 전체 소매는 {pct(-f['jv_retail_yoy'], 0)} 줄었지만 신에너지차 소매는 {pct(f['jv_nev_yoy'], 0)} 늘었다.{ref('S01')}</li>
<li><b>PHEV보다 순수전기가 성장을 이끈다.</b> 11월 도매는 순수전기 +{pct(f['bev_ws_yoy'], 0)}, 주행거리 연장형(EREV) +{pct(f['erev_ws_yoy'], 0)}, PHEV {pct(f['phev_ws_yoy'], 0)}였다. EREV는 신에너지차의 {pct(f['erev_ws_share'], 0)}로 아직 작다.{ref('S01')}</li></ul></section>
<section id="status"><h2>2. 경영 현황: 같은 회사에 네 가지 판매량이 있다</h2>{t_def}
<p><b>검산.</b> CPCA 누적에서 10월과 11월을 빼면 1~9월은 {n(K['units_9m'])}대다. 같은 기간 매출을 나누면 대당 약 {K['rev_unit_9m'] * 100:,.0f}만 원으로, 회사가 발표한 상반기 수치로 계산한 {K['rev_unit_h1'] * 100:,.0f}만 원과 비슷하다. 따라서 CPCA 집계는 수출을 포함한 총판매로 추정한다. 매출로 간접 확인한 것이며 집계 기관의 정의를 확인한 것은 아니다. 이를 내수 판매로 읽으면 중국 내 실적을 두 배 이상 크게 보게 된다.{ref('S08', 'S09', 'S10', 'S27')}</p>
<ul><li><b>현대:</b> 중국 내 판매는 2022년 약 25만 대에서 2025년 12.8만 대로 줄었고, 2026년 1~9월은 5.6만 대로 {pct(-f['dom_9m_yoy'])} 감소했다. 같은 기간 시장 감소율은 {pct(-f['mkt_9m_yoy'])}였다.{ref('S09')}</li>
<li><b>중국 밖 판매:</b> 상반기는 회사 총판매에서 중국 판매를 빼면 약 {n(K['outside_h1'])}대, {pct(K['outside_share_h1'], 0)}다. 1~9월은 출처가 다른 두 집계의 차이로 약 {pct(K['outside_share_9m'], 0)}로 추정된다. 상반기에 현대차가 베이징현대에서 산 금액도 매출의 {pct(V.loc['상반기'].buy_share_2026, 0)}로, 대수로 계산한 비중과 거의 같다.{ref('S08', 'S09', 'S10', 'S23')}</li>
<li><b>기아:</b> 2025년 총판매 25.4만 대 중 {pct(K['kia_exp_2025'], 0)}, 2026년 상반기 11.8만 대 중 {pct(K['kia_exp_h1'], 0)}가 수출이다. 이미 수출 기지에 가깝다.{ref('S14', 'S15')}</li>
<li><b>계획 능력 대비 판매:</b> 2026년 현대의 총판매를 연간으로 환산하면 약 {man(K['annualized'])} 대로, 두 공장 계획 능력 58만 대의 {pct(K['sales_to_capacity'], 0)}다. 생산 대수를 쓴 것이 아니므로 실제 가동률은 아니다.{ref('S10', 'S12')}</li></ul></section>
<section id="product"><h2>3. 제품: 팔리는 차는 싼 내연기관이고, 전기차는 자리를 잡지 못했다</h2>{t_band}
<p>현대는 가장 큰 가격대인 10~15만 위안에 이미 {pct(G.loc['10~15만', '현대'], 0)}를 팔고 있지만 그중 3분의 2가 내연기관이다. 기아는 4분의 3이 10만 위안 미만이다.{ref('S02', 'S03', 'S04')}</p>{i2}<p class="m">판매는 업계 매체가 정리한 둥처디 소매 집계, 가격은 권장가 범위의 중간값이다.{ref('S03', 'S06', 'S07', 'S18', 'S29', 'S30', 'S31')}</p>
<h3>같은 등급끼리 비교하면: 가격과 크기는 앞서지만 도심 주행보조와 충전은 뒤진다</h3><p>차급과 가격대가 가까운 순수전기 세단 세 종을 골라 기본형끼리, 장거리·고급 주행보조 트림끼리 비교했다. 아이오닉 V와 N7은 크기가 거의 같고, M03은 한 단계 작다.</p>{t_trim}<p class="m">{ref('S28', 'S29', 'S30', 'S31', 'S37', 'S38', 'S39')} 한시 할인가는 행사 가격이며 실거래가와 다를 수 있다. M03은 할인 정보를 확인하지 못해 권장가를 적었다. 사양은 매체와 사용자가 정리한 값이라 제조사 자료로 다시 확인해야 한다.</p>
<ul><li><b>앞서는 점:</b> 장거리·고급 주행보조 트림에서 N7보다 {pct(-K['trim_gap_n7'])}, M03보다 {pct(-K['trim_gap_m03'])} 싸다. 주행거리 650km로 셋 중 가장 길고, 크기는 N7과 비슷하다.</li>
<li><b>뒤지는 점:</b> 도심 주행보조는 미리 한 번 달려 저장한 길에서만 쓸 수 있다. N7 라이다 트림과 M03 Max는 저장하지 않은 도심 길에서도 쓸 수 있다고 소개된다. 30→80% 충전도 약 20분으로 N7(14분)과 M03 610 Max(15분)보다 느리다.</li>
<li><b>시점이 불리했다.</b> N7은 아이오닉 V 출시 일주일 전인 9월 22일에 라이다를 단 새 모델을 내놓았다. N7 510 Max 라이다의 한시 할인가는 12.99만 위안으로 아이오닉 V 650 Max+(13.19만 위안)보다 싸다.{ref('S28', 'S30')}</li>
<li><b>판매는</b> N7의 {pct(K['units_vs_n7'], 0)}, M03의 {pct(K['units_vs_m03'], 0)}다. 싼 가격만으로는 이 차이를 좁히지 못했다.</li></ul>
<h3>덜 팔리는 이유의 후보</h3>{tbl([
 ('판매망', f"딜러가 2019년 {n(f['dealer_2019'])}곳에서 2024년 {n(f['dealer_2024'])}곳, 2026년 200여 곳으로 줄었다. 아이오닉 V 판매를 200곳으로 나누면 한 곳당 월 약 {K['ioniqv_per_dealer']:.0f}대다", '지역별 점포 수와 판매, 시승 건수'),
 ('인지도·브랜드', '현장 취재에서 시승하러 온 손님은 기존 현대차 고객 한 명이었다. 합작 브랜드의 전기차 이미지가 약하고 신차 공백이 약 4년 있었다', '비구매자 조사, 검색량과 방문객 수'),
 ('디자인', '낮은 앞부분과 각진 차체가 10만 위안대 가족용 차로는 낯설다는 업계 디자이너의 의견', '시승객 가운데 구매하지 않은 이유'),
 ('사양의 차별성', 'CATL 배터리와 고급 콕핏 칩은 이 가격대에서 이미 흔하고, 도심 주행보조는 경쟁 차종보다 약하다', '트림별 계약 비중, 시승객의 주행보조 평가')], ['후보', '현재 근거', '확인할 자료'])}<p class="m">{ref('S32', 'S33', 'S34')} 딜러 수는 매체마다 집계 범위가 달라 큰 흐름만 읽어야 한다. 구매자 평가를 정리한 글에서는 수납공간(27명)과 뒷좌석 공간(18명)이 칭찬을, 좁은 트렁크 입구(7명)가 불만을 받았다. 표본이 수십 명이고 이미 산 사람의 의견이므로, 사지 않은 이유를 알려 주지는 않는다.{ref('S35')}</p>
<ul><li><b>따라서 추가 가격 인하보다 시승 기회를 늘리는 실험과 도심 주행보조 개선이 먼저다.</b> 가격이 중요하지 않다는 뜻이 아니라, 이미 가장 낮은 가격에서도 팔리지 않는 이유를 모른 채 더 내리면 손실만 커질 수 있다는 뜻이다.</li>
<li><b>사양도 기본 조건일 뿐이다.</b> 아이오닉 V, 닛산 N7, 토요타 보즈 3X는 모두 Momenta의 주행보조를 쓴다. 현지 기술을 넣는 것만으로는 차별화되지 않는다.{ref('S12', 'S13')}</li>
<li><b>일렉시오는 자사 내연기관 SUV와 가격이 겹친다.</b> 권장가 11.98~18.48만 위안은 투싼과 쿠스토의 가격대와 겹친다.{ref('S03')}</li></ul>
<div class="n">비교 차종은 5개뿐이고 차급도 다르다. 가격과 판매의 인과관계를 보여 주지 않는다. 전면 가격 인하를 결정하기에는 근거가 부족하다는 뜻이지, 가격이 중요하지 않다는 뜻은 아니다.</div>
<details><summary>비교 차종 5개와 현대·기아 11월 차종별 소매</summary>{t_comp}{t_model}</details></section>
<section id="launch"><h2>4. 신차 사례: 첫 달보다 유지가 어렵다</h2>{i3}<p class="m">점이 없는 달은 확인하지 못해 선으로만 이었다. 토요타의 마지막 점은 “1만 대 초과”로 발표된 값이다.{ref('S05', 'S07', 'S12', 'S13', 'S16', 'S20')}</p>
<ul><li>아이오닉 V의 첫 온전한 달 판매는 닛산 N7의 {pct(K['first_vs_n7'], 0)}, 토요타 보즈 3X의 {pct(K['first_vs_3x'], 0)}였다.{ref('S05', 'S12', 'S13')}</li>
<li>다만 N7도 1만 대를 넘긴 뒤 587대까지 떨어졌고 2026년 11월에는 1,803대였다. <b>같은 달로 비교하면 아이오닉 V는 N7의 {pct(K['now_vs_n7'], 0)}다.</b> 출시 시점의 시장이 달라 첫 달끼리의 비교는 격차를 크게 보이게 한다.{ref('S03', 'S07')}</li>
<li>중국 언론은 N7의 급락 이유로 느린 소프트웨어 업데이트, 늦어진 주행보조 배포, 긴 출고 대기를 들었다. 언론의 해석이며 검증된 원인은 아니다.{ref('S13')}</li></ul>
<h3>아이오닉 V의 누적 도매가 누적 소매보다 1,448대 많다</h3>{t_stock}<p>석 달 동안 도매 {n(K['ioniqv_ws'])}대, 소매 {n(K['ioniqv_rt'])}대로 차이는 {n(K['ioniqv_gap'])}대다. 11월 한 달의 차이는 71대이고 대부분 출시 초기에 생겼다. 11월 소매 기준 {K['ioniqv_months']:.1f}개월분이지만 <b>딜러 재고로 볼 수는 없다.</b> 운송 중인 차량과 전시·시승차, 수출이 섞여 있을 수 있고 집계 출처도 다르다. 유통 부담 가능성이 있는 신호로만 보고, 딜러 재고 자료로 확인해야 한다.{ref('S03', 'S05', 'S10', 'S11', 'S19')}</p>
<p>도매와 소매를 더해 판매량으로 소개한 보도도 있으나, 같은 차를 두 번 세는 것이므로 사용하지 않았다.{ref('S11')}</p></section>
<section id="profit"><h2>5. 수익성: 매출이 줄면서 손실률이 높아졌다</h2>{t_pl}<p class="m">두 해의 1~9월 수치는 2026년 3분기 원 공시{ref('S27')}(기존 2025년 원 공시{ref('S22')}는 참고 자료), 상반기는 기존 원 공시{ref('S23')} 기준이다. 3분기는 반올림한 1~9월에서 상반기를 뺀 값이다.</p>
<p><b>3분기 매출은 1년 전의 절반 수준이다.</b> 누적으로만 보면 {pct(-f['rev_9m_yoy'], 0)} 감소지만, 3분기만 떼어 내면 {pct(1 - q3.rev_2026 / q3.rev_2025, 0)} 줄었다. 손실액은 줄었어도 손실률은 {pct(q3.loss_rate_2025)}에서 {pct(q3.loss_rate_2026)}로 올랐다.</p>
<h3>줄어든 매출은 거의 다 중국 내수였다</h3><p>현대차 공시에는 현대차와 종속회사가 베이징현대에서 산 금액이 따로 나온다. 이 금액은 대부분 해외로 보내는 차로 추정된다. 나머지는 대부분 중국 내수 매출로 볼 수 있다.</p>{i5}{t_split}<p class="m">{ref('S22', 'S23', 'S27', 'S36')} 매입액에는 부품이, 그 밖의 매출에는 제3자를 거친 수출이 섞일 수 있어 추정이다. 상반기에는 매입 비중 {pct(V.loc['상반기'].buy_share_2026, 0)}와 대수로 본 중국 밖 판매 비중 {pct(K['outside_share_h1'], 0)}가 비슷해 이 해석을 뒷받침한다.{ref('S08', 'S23')}</p>
<ul><li>1~9월 매출은 {eok(f['rev_9m_prev'] - f['rev_9m'])}억 원 줄었고, 그중 <b>{eok(K['other_drop'])}억 원({pct(K['other_drop_share'], 0)})이 그 밖의 매출</b>에서 나왔다. 현대차 매입은 {pct(1 - f['buy_9m'] / f['buy_9m_prev'], 0)} 줄어드는 데 그쳤다. 다만 3분기만 보면 현대차 매입도 {pct(1 - V.loc['3분기(차감)'].buy_2026 / V.loc['3분기(차감)'].buy_2025, 0)} 줄어, 수출이 계속 버텨 줄지는 지켜봐야 한다.</li>
<li><b>판매 대수도 같은 방향이다.</b> 상반기 수출은 {n(f['h1_exp_prev'])}대에서 {n(f['h1_exp'])}대로 {pct(K['exp_yoy_h1'])} 늘었고, 총판매에서 수출을 뺀 중국 내 판매는 {n(f['h1_dom_prev'])}대에서 약 4.6만 대로 22% 줄었다.{ref('S40')}</li>
<li><b>수출은 늘었지만 한 대당 받는 돈은 줄었을 수 있다.</b> 상반기 수출 대수가 {pct(K['exp_yoy_h1'])} 늘 때 현대차 매입액은 {pct(K['buy_yoy_h1'])} 늘었다. 나누어 보면 대당 약 {K['buy_per_exp_prev'] * 100:,.0f}만 원에서 {K['buy_per_exp'] * 100:,.0f}만 원으로 {pct(1 - K['buy_per_exp'] / K['buy_per_exp_prev'], 0)} 줄었다. 가격이 낮은 엘란트라 수출이 늘어난 영향인지, 매입 가격이 내려간 것인지는 공개 자료로 구분할 수 없다.{ref('S23', 'S40')}</li>
<li><b>가격보다 물량이 문제였다.</b> 그 밖의 매출을 중국 판매 대수로 나누면 대당 약 {K['dom_unit_prev'] * 100:,.0f}만 원에서 {K['dom_unit'] * 100:,.0f}만 원으로 오히려 올랐다. 물량 효과가 −{eok(-K['dom_volume_effect'])}억 원, 대당 매출 효과가 +{eok(K['dom_price_effect'])}억 원이다. 원화 환산액이라 환율이 섞여 있어, 할인이 없었다는 뜻은 아니다.</li>
<li>3분기에는 그 밖의 매출이 {pct(1 - V.loc['3분기(차감)'].other_2026 / V.loc['3분기(차감)'].other_2025, 0)} 줄었다. 같은 기간 중국 판매 대수도 약 {man(K['q3_dom_prev'])} 대에서 {man(K['q3_dom'])} 대로 줄어 방향이 일치한다. 두 주주가 연간 목표에 9월에야 합의해 한때 딜러에게 목표와 판촉 정책을 전달하지 못했다는 보도가 있어, 관련이 있는지 확인할 가치가 있다.{ref('S32')}</li></ul>{i4}
<ul><li>1~9월 손실은 {eok(K['loss_increase'])}억 원 늘었다. 회계 항목으로 나누면 상각비 증가가 {pct(K['da_increase'] / K['loss_increase'], 0)}, 나머지 항목이 {pct(K['pre_da_drop'] / K['loss_increase'], 0)}다. 나머지에는 판매량, 할인, 차종 구성, 환율, 다른 고정비가 모두 섞여 있어 이 계산만으로 원인을 말할 수 없다.</li>
<li>계속영업손익에 상각비를 더하면 {eok(K['pre_da_prev'])}억 원에서 {eok(K['pre_da'])}억 원으로 줄었다. 이자와 세금 등이 포함된 값이므로 EBITDA나 영업현금흐름은 아니다.</li>
<li>대당 손실 약 {K['loss_unit'] * 100:.0f}만 원은 대당 상각비 약 {K['da_unit'] * 100:.0f}만 원과 비슷한 크기다.</li>
<li>위 손실은 합작법인 전체 금액이다. 현대차 지분율 50%를 곱한 단순 계산은 −1,359.36억 원이지만, 실제 본사 연결 지분법손익은 −1,344.75억 원이다. 지분율만으로 본사 손익을 확정하지 않는다.{ref("S27")}</li></ul>
<h3>재무 여력: 판매 회복만으로 추가 투자를 결정하지 않는다</h3>
{tbl([(z.date, f'{z.current_ratio:.2f}배', f'{z.working_capital_mkrw/100:,.0f}', f'{z.cash_mkrw/100:,.0f}', f'{z.financial_liabilities_mkrw/100:,.0f}', f'{z.net_cash_proxy_mkrw/100:,.0f}') for z in LIQ.itertuples()], ['기준일','유동비율','유동자산−유동부채(억 원)','현금(억 원)','금융부채(억 원)','현금−금융부채(억 원)'])}
<p>현금에서 공시 금융부채를 뺀 값은 2025년 9월 말 −2,877억 원에서 2026년 9월 말 +412억 원으로 바뀌었다. 그러나 유동비율은 0.51배에서 0.52배에 그치고 유동자산보다 유동부채가 1조 7,526억 원 많다. 단기 지급 여력·회수 일정과 매입채무를 확인하지 않고 현금이 늘었다는 이유만으로 투자 여력이 충분하다고 판단할 수 없다. 현금−금융부채는 제한성 현금이나 기타 채무를 확인하지 못한 단순 지표이며 현금흐름이나 지급불능 판정이 아니다.{ref('S27')}</p>
<p><b>본사 지분법 투자 장부금액 검산:</b> 기초 2,950.42억 원 − 지분법손실 1,344.75억 원 + 기타 40.60억 원 = 기말 1,646.27억 원. 합작사 전체 손실 2,718.72억 원과 본사 인식손익은 다르다. 장부금액 감소를 현금유출이라고 보지 않는다.{ref('S27')}</p>
<p><b>손실을 버틸 수 있는 시간.</b> 9월 말 자산에서 부채를 뺀 자본은 {eok(K['equity'])}억 원이다. 증자나 실적 변화 없이 1~9월 속도로 손실이 이어지면 약 {K['equity_months']:.0f}개월분, 2027년 하반기에 바닥나는 규모다. 단순 계산이며 예측이 아니다.{ref('S27')}</p>
<p class="m">실행 제안: 재무팀과 13주 현금계획(매출채권 회수, 공급업체 지급, 차입 만기), 차종별 현금공헌, 잔여 투자 약정을 먼저 확인하고, 신차 투자를 단계별로 승인한다. 이는 개인 연구 제안이며 회사 실제 예산·기준이 아니다.</p>
<h3>기아 합작법인은 수출 비중이 더 높은데도 흑자다</h3>{tbl([('베이징현대', '2026년 1~9월', eok(f['rev_9m']), '−' + eok(f['loss_9m']), '−' + pct(y9.loss_rate_2026), '약 ' + pct(K['outside_share_9m'], 0) + '(추정)'), ('위에다기아', '2025년', eok(f['kia_rev_2025']), '+' + eok(f['kia_ni_2025']), '+' + pct(K['kia_margin_2025']), pct(K['kia_exp_2025'], 0)), ('위에다기아', '2024년', eok(f['kia_rev_2024']), '+' + eok(f['kia_ni_2024']), '+' + pct(K['kia_margin_2024']), '확인 필요')], ['법인', '기간', '매출(억 원)', '손익(억 원)', '손익률', '중국 밖 판매 비중'])}<p class="m">베이징현대는 계속영업손익, 위에다기아는 당기순이익이며 기간도 다르다. 큰 방향만 비교해야 한다. 두 법인 모두 모회사가 가장 큰 고객이므로 <b>모회사가 정하는 매입 가격에 따라 손익이 달라진다.</b> 합작법인의 손익만으로 수출 사업 전체의 수익성을 판단할 수 없는 이유다.{ref('S14', 'S26', 'S27', 'S36')}</p>
<p>수출 비중이 높으면 적자가 난다는 설명은 기아의 사례와 맞지 않는다. 반대로 수출이 기아의 흑자를 만들었다고 단정할 수도 없다. 기아가 합작법인에서 산 금액은 2024년 매출의 {pct(K['kia_buy_2024'], 0)}에서 2025년 {pct(K['kia_buy_2025'], 0)}로 줄었는데 이익은 늘었다. <b>차종, 대당 매출, 고정비 가운데 무엇이 두 법인을 갈랐는지가 가장 먼저 확인할 질문이다.</b> 기아 합작법인도 부채가 자산보다 약 {eok(-K['kia_equity'])}억 원 많아 재무 부담은 남아 있다.</p>
<h3>현재 손실을 메우려면 몇 대를 더 팔아야 하나</h3>{t_be}<p>1~9월 손실과 고정비가 그대로라고 두고, 추가로 파는 차의 공헌이익을 바꿔 본 계산이다. 고정비 전체와 기존 차종의 공헌이익으로 구하는 손익분기점과는 다르다. 1대당 200만 원을 남긴다면 연간 약 {man(B.annual.iloc[1])} 대가 필요하다. <b>실제 공헌이익은 공개되지 않아 이 표에서 어느 줄이 맞는지는 알 수 없다.</b> 그래서 차종별·수출국별 수익성 확인이 첫 번째 과제다.</p><p>참고할 수 있는 값은 있다. 1~9월에 매출이 {eok(f['rev_9m_prev'] - f['rev_9m'])}억 원 줄 때 상각비를 더한 손익은 {eok(K['pre_da_drop'])}억 원 나빠졌다. 매출 100원이 줄 때 약 {K['drop_margin'] * 100:.0f}원이 나빠진 셈이고, 내수 대당 매출에 적용하면 대당 약 {K['drop_margin_unit'] * 100:.0f}만 원이다. 비용 절감과 환율, 차종 구성의 영향이 섞여 있으므로 공헌이익의 추정치가 아니라 크기를 가늠하는 참고값이다.</p>
</section>
<section id="strategy"><h2>6. 전략: 네 가지 선택지와 권고</h2>{tbl([
 ('A. 내수 전면 가격 인하', '실거래가를 낮추면 이익이 늘 만큼 판매가 증가', '같은 등급에서 이미 N7보다 6% 싼데도 판매는 43%. 실거래가는 미확인', '보류: 근거 부족'),
 ('B. 10~15만 위안 신에너지차 집중', '신차가 출시 6개월 뒤에도 판매를 유지', '가장 큰 가격대이며 합작 신에너지차는 낮은 기저에서 63% 성장. 그러나 N7의 급락 사례도 있음', '권고: 판매망·시승 실험과 함께 단계별 투자'),
 ('C. 수출 기지 확대', '수출 차종이 고정비 배분 전에 이익을 냄', '수출 비중 68%인 기아는 흑자, 절반가량인 현대는 적자. 수출 여부만으로 손익이 정해지지 않음', '권고: 차종별 수익성 확인 뒤 확대'),
 ('D. 생산능력 축소', '매각이나 임대가 실제로 성사', f"창저우 공장 최저가가 {f['plant_first']}억에서 {f['plant_last']}억 위안으로 {pct(-K['plant_cut'], 0)} 하락", '권고: 병행')], ['선택지', '성립하려면 필요한 조건', '현재 근거', '판단'])}<p class="m">공장 매각 관련{ref('S17', 'S21')}</p>
<h3>제품 우선순위</h3><ol><li><b>10~15만 위안 순수전기 SUV.</b> 2027년 상반기 출시 예정인 소형 전기 SUV 아이오닉 M이 후보이며, 가격은 아직 확인되지 않았다. 이 가격대에 이미 있는 투싼 고객의 교체 수요부터 확인할 수 있다.{ref('S09')}</li><li><b>아이오닉 V의 EREV.</b> 충전이 불편한 지역을 겨냥할 수 있지만 시장이 작아 주력보다 보완으로 본다.</li><li><b>일렉시오는 내수 재투자 보류.</b> 11월 소매 349대에 자사 차종과 가격이 겹친다. 수출 차종으로서의 수익성을 먼저 확인한다.</li><li><b>기아는 이번 권고의 대상이 아니라 비교 사례다.</b> 흑자를 내는 수출 차종의 구성과 원가를 현대가 참고할 수 있는지 확인한다. 내수에서는 EV5의 11월 소매가 3대다.{ref('S04')}</li></ol>
<h3>2030년 50만 대 목표를 월 판매로 바꿔 보면</h3><p>베이징현대는 2025년 10월에 2030년 목표를 <b>내수 30만 대, 수출 20만 대</b>로 발표했다. 2026년 연간 환산치에서 해마다 {pct(K['cagr'], 0)}씩 늘어야 한다. 1~9월 추세를 연간으로 바꾸면 내수는 {K['dom_multiple']:.1f}배, 수출은 {K['exp_multiple']:.1f}배가 되어야 하므로 <b>내수가 더 어려운 과제다.</b> 내연기관이 지금보다 30% 줄어든다고 가정하면 내수 신에너지차가 <b>매달 약 {man(K['ev_need'])} 대</b> 필요하다. 이는 최고 월 1만 대를 기록했을 때의 N7 약 {K['eq_n7_peak']:.0f}개 차종, 또는 현재의 N7 약 {K['eq_n7_now']:.0f}개 차종에 해당한다.{ref('S24', 'S25')}</p><p>2026년 수출 목표는 12만 대인데, 중국 밖 판매 추정치를 연간으로 환산하면 약 {man(K['outside_run_9m'])}~{man(K['outside_run_h1'])} 대다.{ref('S24')} 판매 목표를 유지할지는 차종별 공헌이익을 확인한 뒤 판단해야 한다.</p>
<h3>2027년 내수 시나리오(현대, 가정)</h3>{t_s}<p><b>가정한 낙관 시나리오에서도 2025년의 12.8만 대를 넘지 못한다.</b> 2027년 목표는 물량 회복보다 신차 한 종의 안착과 손실 축소로 잡는 편이 현실적이다.</p></section>
<section id="kpi"><h2>7. 실행 계획: 통과해야 다음 투자를 한다</h2>{tbl([
 ('1단계 · 2027년 1분기', '차종별·수출국별 공헌이익 확정, 아이오닉 V 딜러 재고 확인', '딜러 실재고 1.5개월분 이하이고 판매 상위 3개 차종의 공헌이익이 0보다 큼', '미달하면 출하를 줄이고 추가 할인 보류'),
 ('2단계 · 2분기', '아이오닉 M 출시, 주요 도시 3~5곳에서 상권 체험점과 시승 확대 실험', '첫 3개월 평균 소매 1,800대 이상(현재 N7 수준)이고 대당 공헌이익 200만 원 이상(연간 손실의 약 ' + pct(B.gate_share.iloc[1], 0) + ' 해당)', '시승 뒤 계약률이 기존 점포와 같으면 상품 문제, 높으면 판매망 문제로 보고 다음 투자를 결정'),
 ('3단계 · 3~4분기', '판매 유지 확인 뒤 EREV와 판매망 확대', '6개월 차 판매가 첫 3개월 평균의 80% 이상, 광고·할인을 뺀 공헌이익이 계획 예산 이상', '미달하면 신차 수를 줄이고 수출·공동개발 중심으로 전환')], ['시기', '할 일', '통과 기준', '기준 미달 시'])}<p class="m">1,800대는 비교 차종의 현재 판매, 200만 원은 5절 표의 가정값이다. 딜러 재고 1.5개월은 제안값이며 회사 기준이 아니다. 신차 한 종이 기준을 통과해도 손실의 일부만 메운다. 실제 원가와 판매망 자료로 조정해야 한다.</p>
<h3>매달 볼 지표</h3><ul><li><b>판매:</b> 내수 소매, 도매, 수출을 따로 보고 합치지 않는다.</li><li><b>유통:</b> 재고 월수, 점포당 신에너지차 판매, 시승 후 계약률</li><li><b>수익:</b> 차종별 대당 공헌이익, 실거래가와 권장가의 차이, 매출 대비 상각비</li><li><b>제품:</b> 업데이트 주기, 주행보조 사용률, 출고 대기 기간</li></ul></section>
<section id="verify"><h2>8. 확인이 필요한 사항</h2><p>공개 자료로 알 수 없는 항목은 원인으로 단정하지 않고 검증 과제로 남겼다.</p>{tbl([
 ('차종별 원가와 공헌이익', '수출 확대가 이익에 도움이 되는지 결정', '차종·수출국별 손익 자료'), ('실거래가와 판매 장려금', '가격이 원인인지 판단', '딜러 계약 자료, 지역별 실거래가'),
 ('딜러 재고와 점포 수', '누적 차이가 실제 재고인지, 점포가 부족해 못 파는지 확인', '딜러별 재고와 전시·시승차 구분'), ('고객이 떠나는 이유', '브랜드, 소프트웨어, 채널 중 무엇이 문제인지 구분', '시승 고객과 이탈 고객 조사'),
 ('현대와 기아 합작법인의 손익이 갈린 이유', '수출 확대와 차종 조정의 방향을 결정', '법인별 차종 구성, 대당 매출, 고정비'), ('모회사 매입 가격', '합작법인의 손익과 그룹 전체의 손익이 다를 수 있음', '차종별 이전가격, 해외 판매법인의 손익'), ('단기 자금 여력과 차입 만기', '추가 투자 규모와 시점 결정', '13주 현금계획, 제한성 현금, 매입채무, 차입 만기표')], ['항목', '왜 중요한가', '필요한 자료'])}
<h3>자료가 서로 맞지 않는 부분</h3><ul><li>2030년 수출 비중은 40%(20만 대)와 50% 이상으로 보도가 갈린다. 계획 발표 당시의 20만 대를 썼다.</li><li>일렉시오의 2026년 누적 판매는 보도마다 크게 달라 사용하지 않았다.</li><li>현대의 중국 주행보조 협력사로 Momenta와 ZYT가 각각 보도되었다. 차종이나 시기에 따른 차이인지 확인이 필요하다.</li><li>베이징현대의 상반기 총판매는 9.5만 대와 8.6만 대로 보도가 갈린다. 회사 발표치인 9.5만 대를 썼다.</li></ul></section>
<section id="cross"><h2>9. 반대 방향에서 얻은 시사점</h2><p>별도 프로젝트인 <a href="https://github.com/jin010128-cmd/korea-ev-market-entry-analytics">한국 전기차 시장 진입 분석</a>은 해외 업체가 한국에 들어올 때를 다뤘다. 두 시장을 함께 보면 같은 질문의 답이 다르다.</p>{tbl([
 ('시장', '전기차 등록이 빠르게 증가', '전체 축소, 신에너지차가 이미 70% 이상'), ('진입자의 과제', '인증, 보조금, 서비스망', '브랜드 인식, 업데이트 속도, 판매 유지'), ('첫 투자', '소규모 시범 판매', '기존 차종의 수익성 확인과 신차 한 종의 안착')], ['항목', '해외 업체 → 한국', '한국 업체 → 중국'])}</section>
<section id="sources"><h2>10. 출처와 한계</h2><ul><li>2026년 1~9월 재무 원 공시는 직접 대조 완료했다. 유료 판매 통계와 차종별 거래가격·원가는 여전히 미확인이다.</li><li>자료 등급: A 원 공시, B 협회·회사 발표, C 보도·매체 집계.</li><li>11월 한 달의 차종별 소매는 계절성과 판촉의 영향을 받는다.</li><li>시장(CPCA)과 차종(업계 매체 정리) 집계의 방법이 다르다.</li><li>시나리오와 공헌이익은 가정이며 회사의 전망이 아니다.</li></ul>
<details open><summary>출처 목록</summary><ol style="padding-left:0;list-style:none">{''.join(f'<li id="{z.source_id}">[{z.source_id[1:]}] {z.publisher}, <a href="{z.url}">{z.title}</a>, {z.date} <span class="m">({z.grade} · {z.basis})</span></li>' for z in SRC.itertuples())}</ol></details></section>"""
nav = ''.join(f'<a href="#{a}">{b}</a>' for a, b in [('market', '시장'), ('status', '경영 현황'), ('product', '제품'), ('launch', '신차 사례'), ('profit', '수익성'), ('strategy', '전략'), ('kpi', '실행 계획'), ('verify', '확인 필요 사항'), ('sources', '출처')])
(ROOT / 'docs/index.html').write_text(f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>한중 자동차 시장 경쟁력 및 중국 사업 전략 분석</title><style>{css}</style></head><body><main><header><p>김정 · 개인 연구</p><h1>한중 자동차 시장 경쟁력 및 중국 사업 전략 분석</h1><p>현대차는 중국에서 무엇부터 바꿔야 하는가 — 기아와의 비교</p></header><nav>{nav}</nav>{body}<section><p class="m">공개 자료를 이용한 개인 연구로, 언급된 기업과 관련이 없다. AI의 도움을 받아 작성했다.</p></section></main></body></html>', encoding='utf-8')
print('보고서 생성 완료')
