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
P, B, G, T, S = o('pnl').set_index('period'), o('breakeven'), o('price_bands').set_index('band'), o('ioniqv_stock'), o('scenarios')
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
ax.set(xlim=(11, 16.4), ylim=(-600, 18000), xlabel='권장가 범위의 중간값 (만 위안)', ylabel='2026년 11월 소매 (대)', title='아이오닉 V는 비교 차종 중 가장 싸지만 778대에 그쳤다')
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
vals = [('손실\n2025년 1~9월', f['loss_9m_prev'], GRAY), ('상각비\n증가', K['da_increase'], ORANGE), ('상각 전\n손익 악화', K['pre_da_drop'], BLUE), ('손실\n2026년 1~9월', f['loss_9m'], TEAL)]
base = 0
for i, (a, v_, c) in enumerate(vals):
    b0 = 0 if i in (0, 3) else base
    ax.bar(i, v_ * 10, bottom=b0 * 10, color=c, width=.55)
    ax.text(i, (b0 + v_ + 5) * 10, eok(v_) if i in (0, 3) else f'+{eok(v_)}', ha='center', color=INK, fontsize=10)
    base = v_ if i == 0 else base + v_
ax.set_xticks(range(4), [x[0] for x in vals])
ax.grid(axis='x', visible=False)
ax.set(ylabel='억 원', ylim=(0, 3100), title='손실 증가의 3분의 2는 상각비가 아닌 요인에서 나왔다')
i4 = img(fig, 'loss_bridge', '베이징현대 손실 증가 분해')

q3, h1, y9 = P.loc['3분기(역산)'], P.loc['상반기'], P.loc['1~9월']
t_def = tbl([
 ('회사 발표 총판매', '2026년 상반기', n(f['h1_units']), '내수와 수출'), ('현대차 중국 시장 판매', '2026년 상반기', '약 ' + n(f['h1_domestic']), '내수만'), ('CPCA 집계', '2026년 1~11월', n(f['bhmc_ytd']), '기사에 설명 없음. 아래 검산으로 수출 포함으로 판단'),
 ('소매 집계', '2026년 11월', n(M[M.brand == '현대'].units.sum()), '중국 내 소매만')], ['수치', '기간', '대수', '범위'])
t_pl = tbl([(a, f'{eok(z.rev_2025)} → {eok(z.rev_2026)}', pct(z.rev_2026 / z.rev_2025 - 1), f'{eok(z.loss_2025)} → {eok(z.loss_2026)}', f'{pct(z.loss_rate_2025)} → {pct(z.loss_rate_2026)}', f'{pct(z.da_rate_2025)} → {pct(z.da_rate_2026)}') for a, z in P.iterrows()],
 ['기간', '매출(억 원, 2025 → 2026)', '매출 증감', '계속영업손실(억 원)', '손실률', '상각비 ÷ 매출'])
t_be = tbl([(f'{z.margin}00만 원', '약 ' + man(z.annual) + ' 대', pct(z.utilization, 0)) for z in B.itertuples()], ['추가 1대당 공헌이익(가정)', '손실 해소에 필요한 연간 총판매', '필요 가동률'])
t_band = tbl([(a, '자료 없음' if pd.isna(z['시장']) else pct(z['시장'], 0), pct(z['현대']), pct(z['기아'])) for a, z in G.iterrows()], ['가격대(위안)', '시장(2026년)', '현대(11월)', '기아(11월)'])
t_model = tbl([(z.brand, z.model, z.type, n(z.units), z.band) for z in M.sort_values('units', ascending=False).itertuples()], ['브랜드', '차종', '동력', '11월 소매', '가격대'])
t_comp = tbl([(z.model, z.brand_type, z.price_mid, n(z.units_2026_11), z.adas, z.cockpit, z.note) for z in C.itertuples()], ['차종', '구분', '권장가 중간값(만 위안)', '11월 소매', '주행보조', '콕핏 칩', '비고'])
t_stock = tbl([(z.month, n(z.wholesale), n(z.retail), n(z.stock)) for z in T.itertuples()], ['월', '도매', '소매', '누적 차이(추정)'])
t_s = tbl([(z.scenario, pct(z.ice_change, 0), n(z.ev_monthly), '약 ' + man(z.units_2027), pct(z.vs_2025, 0), z.basis) for z in S.itertuples()], ['시나리오', '내연기관 증감', '전기차 월 판매', '2027년 내수', '2025년 대비', '의미'])
css = """*{box-sizing:border-box}body{margin:0;background:#eff3f7;color:#1a2939;font:16px/1.75 system-ui,-apple-system,"Malgun Gothic","Apple SD Gothic Neo","Noto Sans KR","Noto Sans CJK KR",sans-serif;word-break:keep-all}main{max-width:1000px;margin:auto;padding:28px 24px 60px}header{background:#18354c;color:#fff;padding:30px 34px;border-radius:14px}header p{margin:4px 0;color:#d4e1ea}h1{font-size:29px;line-height:1.35;margin:6px 0 10px}h2{font-size:22px;margin:0 0 10px;line-height:1.4}h3{font-size:17px;margin:22px 0 6px}p{margin:9px 0}section{background:#fff;border:1px solid #dfe7ee;border-radius:12px;padding:26px 30px;margin-top:18px}nav{display:flex;flex-wrap:wrap;gap:8px;margin:14px 0}nav a{color:#235e8a;text-decoration:none;background:#fff;border:1px solid #dce5ee;border-radius:8px;padding:5px 11px;font-size:15px}a{color:#235e8a}sup a{text-decoration:none;font-size:11.5px}.scroll{overflow-x:auto}table{width:100%;border-collapse:collapse;font-size:14.5px;margin:10px 0;font-variant-numeric:tabular-nums}th,td{text-align:left;padding:8px 10px;border-bottom:1px solid #e2e9ef;vertical-align:top}th{background:#eaf0f5}img{display:block;max-width:100%;height:auto;margin:12px auto}.n{background:#fff4e5;border-radius:8px;padding:12px 16px;margin:12px 0}.m{color:#5b6b7e;font-size:14.5px}details{margin-top:12px}summary{cursor:pointer;color:#235e8a}@media(max-width:700px){main{padding:12px}header,section{padding:18px}h1{font-size:23px}td,th{min-width:84px}}"""
body = f"""<section id="answer"><h2>핵심 결론</h2>
<p><b>질문: 현대차·기아는 중국 사업의 판매, 제품 경쟁력, 수익성을 어떤 순서로 개선해야 하는가?</b></p><ul>
<li><b>줄어드는 시장에 남아 있다.</b> 2026년 11월 현대·기아의 점유율은 내연기관 시장에서 {pct(K['kr_ice_share'])}, 신에너지차 시장에서 {pct(K['kr_ev_share'], 2)}다. 그 내연기관 시장이 1년 새 {pct(-f['mkt_ice_yoy'], 0)} 줄었다.</li>
<li><b>가격 인하만으로는 풀리지 않는다.</b> 아이오닉 V는 비교 차종 중 권장가가 가장 낮지만 월 {n(778)}대에 그쳤다.</li>
<li><b>수출이 물량은 지켰지만 이익은 지키지 못했다.</b> 총판매의 약 {pct(K['outside_share_9m'], 0)}가 중국 밖으로 나갔는데도 1~9월 손실은 {pct(f['loss_9m'] / f['loss_9m_prev'] - 1, 0)} 늘었다.</li>
<li><b>제안:</b> 판매 대수 목표보다 먼저 <b>① 차종별·시장별 수익성 확인, ② 10~15만 위안 신에너지차에 집중, ③ 단계별 통과 기준을 정한 투자</b> 순서로 진행한다.</li></ul>
<p class="m">기준일 2026-12-31. 공개 보도와 협회 발표만 사용했으며, 재무 수치는 공시를 인용한 보도에서 가져왔다. 원 공시와의 대조가 필요하다.</p></section>
<section id="market"><h2>1. 시장: 전체는 줄고, 내연기관은 더 빨리 줄었다</h2>
<p>2026년 1~11월 중국 승용차 소매는 1,670만 대로 {pct(-f['mkt_ytd_yoy'])} 줄었다. 신에너지차도 {pct(-f['nev_ytd_yoy'], 0)} 줄었지만 감소 폭이 작아, 11월 침투율은 {pct(f['pen_all'])}까지 올랐다.{ref('S01')}</p>{i1}
<p class="m">시장과 브랜드 집단은 CPCA, 현대·기아는 업계 매체가 정리한 소매 집계다. 두 집계의 방법이 같지 않아 큰 차이만 읽어야 한다.{ref('S01', 'S03', 'S04')}</p>
<ul><li><b>합작 브랜드도 전환은 가능하다.</b> 11월 주류 합작 브랜드의 전체 소매는 {pct(-f['jv_retail_yoy'], 0)} 줄었지만 신에너지차 소매는 {pct(f['jv_nev_yoy'], 0)} 늘었다.{ref('S01')}</li>
<li><b>PHEV보다 순수전기가 성장을 이끈다.</b> 11월 도매는 순수전기 +{pct(f['bev_ws_yoy'], 0)}, 주행거리 연장형(EREV) +{pct(f['erev_ws_yoy'], 0)}, PHEV {pct(f['phev_ws_yoy'], 0)}였다. EREV는 신에너지차의 {pct(f['erev_ws_share'], 0)}로 아직 작다.{ref('S01')}</li></ul></section>
<section id="status"><h2>2. 경영 현황: 같은 회사에 네 가지 판매량이 있다</h2>{t_def}
<p><b>검산.</b> CPCA 누적에서 10월과 11월을 빼면 1~9월은 {n(K['units_9m'])}대다. 같은 기간 매출을 나누면 대당 약 {K['rev_unit_9m'] * 100:,.0f}만 원으로, 회사가 발표한 상반기 수치로 계산한 {K['rev_unit_h1'] * 100:,.0f}만 원과 비슷하다. 따라서 CPCA 집계는 수출을 포함한 총판매로 보는 것이 타당하다. 이를 내수 판매로 읽으면 중국 내 실적을 두 배 이상 크게 보게 된다.{ref('S08', 'S09', 'S10')}</p>
<ul><li><b>현대:</b> 중국 내 판매는 2022년 약 25만 대에서 2025년 12.8만 대로 줄었고, 2026년 1~9월은 5.6만 대로 {pct(-f['dom_9m_yoy'])} 감소했다. 같은 기간 시장 감소율은 {pct(-f['mkt_9m_yoy'])}였다.{ref('S09')}</li>
<li><b>기아:</b> 2025년 총판매 25.4만 대 중 {pct(K['kia_exp_2025'], 0)}, 2026년 상반기 11.8만 대 중 {pct(K['kia_exp_h1'], 0)}가 수출이다. 이미 수출 기지에 가깝다.{ref('S14', 'S15')}</li>
<li><b>가동률:</b> 2026년 현대의 총판매를 연간으로 환산하면 약 {man(K['annualized'])} 대로, 두 공장 계획 능력 58만 대의 {pct(K['utilization'], 0)}다.{ref('S10', 'S12')}</li></ul></section>
<section id="product"><h2>3. 제품: 팔리는 차는 싼 내연기관이고, 전기차는 자리를 잡지 못했다</h2>{t_band}
<p>현대는 가장 큰 가격대인 10~15만 위안에 이미 {pct(G.loc['10~15만', '현대'], 0)}를 팔고 있지만 그중 3분의 2가 내연기관이다. 기아는 4분의 3이 10만 위안 미만이다.{ref('S02', 'S03', 'S04')}</p>{i2}{t_comp}<p class="m">판매와 가격은 같은 업계 매체가 정리한 둥처디 소매 집계다.{ref('S03', 'S06', 'S07', 'S18')}</p>
<ul><li><b>가격은 첫 번째 원인이 아닐 가능성이 높다.</b> 아이오닉 V의 권장가 중간값은 11.6만 위안으로 비교 차종 중 가장 낮다.</li>
<li><b>사양도 기본 조건일 뿐이다.</b> 아이오닉 V, 닛산 N7, 토요타 보즈 3X는 모두 Momenta의 주행보조를 쓴다. 현지 기술을 넣는 것만으로는 차별화되지 않는다.{ref('S12', 'S13')}</li>
<li><b>일렉시오는 자사 내연기관 SUV와 가격이 겹친다.</b> 권장가 11.98~18.48만 위안은 투싼과 쿠스토의 가격대와 겹친다.{ref('S03')}</li></ul>
<div class="n">비교 차종은 5개뿐이고 차급도 다르다. 가격과 판매의 인과관계를 보여 주는 분석이 아니라, “더 낮은 가격”이라는 가설이 우선순위가 아님을 보여 주는 근거다. 실거래가는 확인하지 못했다.</div>
<details><summary>현대·기아 11월 차종별 소매</summary>{t_model}</details></section>
<section id="launch"><h2>4. 신차 사례: 첫 달보다 유지가 어렵다</h2>{i3}<p class="m">점이 없는 달은 확인하지 못해 선으로만 이었다. 토요타의 마지막 점은 “1만 대 초과”로 발표된 값이다.{ref('S05', 'S07', 'S12', 'S13', 'S16', 'S20')}</p>
<ul><li>아이오닉 V의 첫 온전한 달 판매는 닛산 N7의 {pct(K['first_vs_n7'], 0)}, 토요타 보즈 3X의 {pct(K['first_vs_3x'], 0)}였다.{ref('S05', 'S12', 'S13')}</li>
<li>다만 N7도 1만 대를 넘긴 뒤 587대까지 떨어졌고 2026년 11월에는 1,803대였다. <b>같은 달로 비교하면 아이오닉 V는 N7의 {pct(K['now_vs_n7'], 0)}다.</b> 출시 시점의 시장이 달라 첫 달끼리의 비교는 격차를 크게 보이게 한다.{ref('S03', 'S07')}</li>
<li>중국 언론은 N7의 급락 이유로 느린 소프트웨어 업데이트, 늦어진 주행보조 배포, 긴 출고 대기를 들었다. 언론의 해석이며 검증된 원인은 아니다.{ref('S13')}</li></ul>
<h3>아이오닉 V의 유통 단계에 약 두 달치 물량이 쌓였을 수 있다</h3>{t_stock}<p>석 달 동안 도매 {n(K['ioniqv_ws'])}대, 소매 {n(K['ioniqv_rt'])}대로 차이는 {n(K['ioniqv_stock'])}대다. 11월 소매 기준 {K['ioniqv_months']:.1f}개월분이다. 전시·시승차가 포함되고 집계 출처가 달라 실제 재고보다 클 수 있다. 신차는 초기 재고가 필요하므로 이상 신호로 단정하지 않고, <b>2027년 1월까지 줄어드는지를 확인</b>해야 한다.{ref('S03', 'S05', 'S10', 'S11', 'S19')}</p>
<p>도매와 소매를 더해 판매량으로 소개한 보도도 있으나, 같은 차를 두 번 세는 것이므로 사용하지 않았다.{ref('S11')}</p></section>
<section id="profit"><h2>5. 수익성: 판매가 줄면서 고정비 부담이 커졌다</h2>{t_pl}<p class="m">상반기와 1~9월은 공시를 인용한 보도 수치이고, 전년 매출과 3분기는 증감률과 차이로 역산했다.{ref('S08', 'S09')}</p>
<p><b>3분기 매출은 1년 전의 절반 수준이다.</b> 누적으로만 보면 {pct(-f['rev_9m_yoy'], 0)} 감소지만, 3분기만 떼어 내면 {pct(1 - q3.rev_2026 / q3.rev_2025, 0)} 줄었다. 손실액은 줄었어도 손실률은 {pct(q3.loss_rate_2025)}에서 {pct(q3.loss_rate_2026)}로 올랐다.</p>{i4}
<ul><li>1~9월 손실은 {eok(K['loss_increase'])}억 원 늘었다. 상각비 증가로 설명되는 부분은 {pct(K['da_increase'] / K['loss_increase'], 0)}다.</li>
<li>상각비를 빼기 전 손익은 {eok(K['pre_da_prev'])}억 원에서 {eok(K['pre_da'])}억 원으로 줄어 거의 0에 가깝다. 이자 등이 섞인 근사치다.</li>
<li>대당 손실 약 {K['loss_unit'] * 100:.0f}만 원은 대당 상각비 약 {K['da_unit'] * 100:.0f}만 원과 비슷한 크기다.</li>
<li>위 손실은 합작법인 전체 금액이다. 현대차 지분은 50%이므로 현대차가 인식하는 손실은 약 절반이다.</li></ul>
<h3>손실을 없애려면 몇 대를 더 팔아야 하나</h3>{t_be}<p>1~9월 손실과 고정비가 그대로라고 두고, 추가로 파는 차의 공헌이익을 바꿔 본 계산이다. 1대당 200만 원을 남긴다면 연간 약 {man(B.annual.iloc[1])} 대가 필요하다. <b>실제 공헌이익은 공개되지 않아 이 표에서 어느 줄이 맞는지는 알 수 없다.</b> 그래서 차종별·수출국별 수익성 확인이 첫 번째 과제다.</p></section>
<section id="strategy"><h2>6. 전략: 네 가지 선택지와 권고</h2>{tbl([
 ('A. 내수 가격 인하', '낮은 가격이 판매를 늘린다는 증거', '최저가인 아이오닉 V가 월 778대', '우선순위 아님'),
 ('B. 10~15만 위안 신에너지차 집중', '신차가 출시 6개월 뒤에도 판매를 유지', '가장 큰 가격대이며 합작 신에너지차는 낮은 기저에서 63% 성장. 그러나 N7의 급락 사례도 있음', '권고: 단계별 투자'),
 ('C. 수출 기지 확대', '수출 차종이 고정비 배분 전에 이익을 냄', '수출이 늘어도 손실이 늘었음', '권고: 수익성 확인 뒤 확대'),
 ('D. 생산능력 축소', '매각이나 임대가 실제로 성사', f"창저우 공장 최저가가 {f['plant_first']}억에서 {f['plant_last']}억 위안으로 {pct(-K['plant_cut'], 0)} 하락", '권고: 병행')], ['선택지', '성립하려면 필요한 조건', '현재 근거', '판단'])}<p class="m">공장 매각 관련{ref('S17', 'S21')}</p>
<h3>제품 우선순위</h3><ol><li><b>10~15만 위안 순수전기 SUV.</b> 2027년 상반기 출시 예정인 소형 전기 SUV 아이오닉 M이 후보이며, 가격은 아직 확인되지 않았다. 이 가격대에 이미 있는 투싼 고객의 교체 수요부터 확인할 수 있다.{ref('S09')}</li><li><b>아이오닉 V의 EREV.</b> 충전이 불편한 지역을 겨냥할 수 있지만 시장이 작아 주력보다 보완으로 본다.</li><li><b>일렉시오는 내수 재투자 보류.</b> 11월 소매 349대에 자사 차종과 가격이 겹친다. 수출 차종으로서의 수익성을 먼저 확인한다.</li><li><b>기아는 내수 전기차 재출시보다 수출 수익성을 우선한다.</b> EV5의 11월 소매는 3대다.{ref('S04')}</li></ol>
<h3>2030년 50만 대 목표를 월 판매로 바꿔 보면</h3><p>2026년 연간 환산치에서 50만 대까지는 해마다 {pct(K['cagr'], 0)}씩 늘어야 한다. 수출을 2026년 상반기 추정 수준인 연 약 {man(K['export_run'])} 대로 두고 내연기관이 지금보다 30% 줄어든다고 가정하면, 내수 신에너지차가 <b>매달 약 {man(K['ev_need'])} 대</b> 필요하다. 이는 최고 월 1만 대를 기록했을 때의 N7 약 {K['eq_n7_peak']:.0f}개 차종, 또는 현재의 N7 약 {K['eq_n7_now']:.0f}개 차종에 해당한다.{ref('S12')}</p><p>목표에서 내수와 수출이 각각 몇 대인지는 확인하지 못했다. 수출 비중이 커지면 필요한 내수 물량은 줄어든다.</p>
<h3>2027년 내수 시나리오(현대, 가정)</h3>{t_s}<p><b>가정한 낙관 시나리오에서도 2025년의 12.8만 대를 넘지 못한다.</b> 2027년 목표는 물량 회복보다 신차 한 종의 안착과 손실 축소로 잡는 편이 현실적이다.</p></section>
<section id="kpi"><h2>7. 실행 계획: 통과해야 다음 투자를 한다</h2>{tbl([
 ('1단계 · 2027년 1분기', '차종별·수출국별 공헌이익 확정, 아이오닉 V 유통 재고 정상화', '누적 도매와 소매의 차이가 1개월분 이하', '미달하면 출하를 줄이고 추가 할인 보류'),
 ('2단계 · 2분기', '아이오닉 M 출시, 소프트웨어 업데이트를 정기화', '첫 3개월 평균 소매 1,800대 이상(현재 N7 수준)', '미달하면 광고 확대 전에 상품·채널 원인 조사'),
 ('3단계 · 3~4분기', '판매 유지 확인 뒤 EREV와 판매망 확대', '6개월 차 판매가 첫 3개월 평균의 80% 이상, 1~9월 상각 전 손익이 2025년 수준(' + eok(K['pre_da_prev']) + '억 원) 회복', '미달하면 신차 수를 줄이고 수출·공동개발 중심으로 전환')], ['시기', '할 일', '통과 기준', '기준 미달 시'])}<p class="m">기준값은 비교 차종과 위 계산을 바탕으로 제안한 값이다. 실제 원가와 판매망 자료로 조정해야 한다.</p>
<h3>매달 볼 지표</h3><ul><li><b>판매:</b> 내수 소매, 도매, 수출을 따로 보고 합치지 않는다.</li><li><b>유통:</b> 재고 월수, 점포당 신에너지차 판매, 시승 후 계약률</li><li><b>수익:</b> 차종별 대당 공헌이익, 실거래가와 권장가의 차이, 매출 대비 상각비</li><li><b>제품:</b> 업데이트 주기, 주행보조 사용률, 출고 대기 기간</li></ul></section>
<section id="verify"><h2>8. 확인이 필요한 사항</h2><p>공개 자료로 알 수 없는 항목은 원인으로 단정하지 않고 검증 과제로 남겼다.</p>{tbl([
 ('차종별 원가와 공헌이익', '수출 확대가 이익에 도움이 되는지 결정', '차종·수출국별 손익 자료'), ('실거래가와 판매 장려금', '가격이 원인인지 판단', '딜러 계약 자료, 지역별 실거래가'),
 ('딜러 재고와 점포 수', '추정한 유통 물량이 실제 재고인지 확인', '딜러별 재고와 전시·시승차 구분'), ('고객이 떠나는 이유', '브랜드, 소프트웨어, 채널 중 무엇이 문제인지 구분', '시승 고객과 이탈 고객 조사'),
 ('50만 대 목표의 내수·수출 구분', '필요한 신차 수가 크게 달라짐', '회사의 세부 계획'), ('기아 중국 법인의 손익', '현대와 같은 방식의 수익성 비교', '기아 사업보고서의 관계기업 주석')], ['항목', '왜 중요한가', '필요한 자료'])}
<h3>자료가 서로 맞지 않는 부분</h3><ul><li>일렉시오의 2026년 누적 판매는 보도마다 크게 달라 사용하지 않았다.</li><li>현대의 중국 주행보조 협력사로 Momenta와 ZYT가 각각 보도되었다. 차종이나 시기에 따른 차이인지 확인이 필요하다.</li><li>베이징현대의 상반기 총판매는 9.5만 대와 8.6만 대로 보도가 갈린다. 회사 발표치인 9.5만 대를 썼다.</li></ul></section>
<section id="cross"><h2>9. 반대 방향에서 얻은 시사점</h2><p>별도 프로젝트인 <a href="https://github.com/jin010128-cmd/korea-ev-market-entry-analytics">한국 전기차 시장 진입 분석</a>은 해외 업체가 한국에 들어올 때를 다뤘다. 두 시장을 함께 보면 같은 질문의 답이 다르다.</p>{tbl([
 ('시장', '전기차 등록이 빠르게 증가', '전체 축소, 신에너지차가 이미 70% 이상'), ('진입자의 과제', '인증, 보조금, 서비스망', '브랜드 인식, 업데이트 속도, 판매 유지'), ('첫 투자', '소규모 시범 판매', '기존 차종의 수익성 확인과 신차 한 종의 안착')], ['항목', '해외 업체 → 한국', '한국 업체 → 중국'])}</section>
<section id="sources"><h2>10. 출처와 한계</h2><ul><li>원 공시와 유료 통계는 직접 확인하지 못했고, 이를 인용한 보도를 사용했다.</li><li>11월 한 달의 차종별 소매는 계절성과 판촉의 영향을 받는다.</li><li>시장(CPCA)과 차종(업계 매체 정리) 집계의 방법이 다르다.</li><li>시나리오와 공헌이익은 가정이며 회사의 전망이 아니다.</li></ul>
<details open><summary>출처 목록</summary><ol style="padding-left:0;list-style:none">{''.join(f'<li id="{z.source_id}">[{z.source_id[1:]}] {z.publisher}, <a href="{z.url}">{z.title}</a>, {z.date} <span class="m">({z.basis})</span></li>' for z in SRC.itertuples())}</ol></details></section>"""
nav = ''.join(f'<a href="#{a}">{b}</a>' for a, b in [('market', '시장'), ('status', '경영 현황'), ('product', '제품'), ('launch', '신차 사례'), ('profit', '수익성'), ('strategy', '전략'), ('kpi', '실행 계획'), ('verify', '확인 필요 사항'), ('sources', '출처')])
(ROOT / 'docs/index.html').write_text(f'<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>한중 자동차 시장 경쟁력 및 중국 사업 전략 분석</title><style>{css}</style></head><body><main><header><p>김정 · 개인 연구</p><h1>한중 자동차 시장 경쟁력 및 중국 사업 전략 분석</h1><p>현대차·기아는 중국에서 무엇부터 바꿔야 하는가</p></header><nav>{nav}</nav>{body}<section><p class="m">공개 자료를 이용한 개인 연구로, 언급된 기업과 관련이 없다. AI의 도움을 받아 작성했다.</p></section></main></body></html>', encoding='utf-8')
print('보고서 생성 완료')
