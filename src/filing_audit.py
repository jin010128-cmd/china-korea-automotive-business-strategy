"""DART 주석 13: 반올림된 기존 입력 대조, 합작사 유동성 및 본사 지분법 장부금액 검산.

매출/계속영업손익은 1~9월 누적, 재무상태표는 9월 말 잔액.
금융부채와 전체 부채, 합작사 손실과 본사 지분법손익은 별개.
"""
import json
from pathlib import Path
import pandas as pd
from analyze import ROOT, OUT, facts, r


def raw_values():
    d = r("bhmc_note13.csv")
    assert d.key.is_unique and d.source_id.eq("S27").all()
    return dict(zip(d.key, d.value_mkrw))


def reconcile(f, raw):
    keys = ("rev_9m","loss_9m","da_9m","rev_9m_prev","loss_9m_prev","da_9m_prev")
    rows = []
    for key in keys:
        original = raw[key]
        # The project's loss fields use positive loss magnitude; filing uses negative income.
        normalized = abs(original) if key.startswith("loss_") else original
        rounded = round(normalized/1000,1)
        rows.append(dict(key=key, raw_signed_mkrw=original, normalized_bn_krw=normalized/1000,
                         rounded_bn_krw=rounded, project_bn_krw=f[key],
                         match=abs(rounded-f[key]) < 1e-9, source_id="S27"))
    return pd.DataFrame(rows)


def liquidity(raw, year):
    cur_a=raw[f"current_assets_{year}"]; non_a=raw[f"noncurrent_assets_{year}"]
    cur_l=raw[f"current_liabilities_{year}"]; non_l=raw[f"noncurrent_liabilities_{year}"]
    cash=raw[f"cash_{year}"]
    fin=raw[f"current_fin_debt_{year}"]+raw[f"noncurrent_fin_debt_{year}"]
    return dict(date=f"{year}-09-30", assets_mkrw=int(cur_a+non_a), liabilities_mkrw=int(cur_l+non_l),
                net_assets_mkrw=int(cur_a+non_a-cur_l-non_l), current_ratio=cur_a/cur_l,
                current_assets_mkrw=int(cur_a), current_liabilities_mkrw=int(cur_l),
                working_capital_mkrw=int(cur_a-cur_l), cash_mkrw=int(cash),
                financial_liabilities_mkrw=int(fin), net_cash_proxy_mkrw=int(cash-fin))


def parent_bridge(raw):
    keys=("parent_open","parent_acquisition","parent_equity_income","parent_dividend_movement","parent_other_movement","parent_close")
    values=[int(raw[k]) for k in keys]
    assert sum(values[:-1])==values[-1]
    assert raw["parent_share_net_assets"]+raw["parent_unrealized_other"]==raw["parent_close"]
    return pd.DataFrame({"key":keys,"value_mkrw":values,"source_id":"S27"})


def main():
    OUT.mkdir(exist_ok=True)
    raw=raw_values();rec=reconcile(facts(),raw)
    assert rec.match.all(),rec
    liq=pd.DataFrame([liquidity(raw,y) for y in (2025,2026)])
    bridge=parent_bridge(raw)
    for name,d in (("filing_reconciliation",rec),("bhmc_liquidity",liq),("parent_investment_bridge",bridge)):
        d.to_csv(OUT/f"{name}.csv",index=False,encoding="utf-8-sig")
    liq25,liq26=liq.iloc[0],liq.iloc[1]
    s=dict(source_id="S27",receipt="20261116001437",checked="2027-01-01",matched=int(rec.match.sum()),
        raw_unit="KRW million",project_unit="KRW billion, one decimal",
        current_ratio_2025=float(liq25.current_ratio),current_ratio_2026=float(liq26.current_ratio),
        working_capital_2025_mkrw=int(liq25.working_capital_mkrw),working_capital_2026_mkrw=int(liq26.working_capital_mkrw),
        net_cash_proxy_2025_mkrw=int(liq25.net_cash_proxy_mkrw),net_cash_proxy_2026_mkrw=int(liq26.net_cash_proxy_mkrw),
        parent_open_mkrw=int(raw["parent_open"]),parent_equity_income_mkrw=int(raw["parent_equity_income"]),
        parent_other_mkrw=int(raw["parent_other_movement"]),parent_close_mkrw=int(raw["parent_close"]),
        jv_loss_mkrw=int(raw["loss_9m"]), net_assets_mkrw=int(liq26.net_assets_mkrw),
        share_math_mkrw=int(raw["loss_9m"]*.5), difference_mkrw=int(raw["parent_equity_income"]-raw["loss_9m"]*.5))
    (OUT/"filing_summary.json").write_text(json.dumps(s,ensure_ascii=False,indent=2),encoding="utf-8")
    print("DART Note 13: 6/6 rounded inputs matched; parent bridge and net-asset reconciliation passed.")

if __name__ == "__main__":
    main()
