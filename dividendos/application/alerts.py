"""Deterministic in-app alert projection from evaluated read-model records."""

from __future__ import annotations

from typing import Any, Iterable, Mapping


def build_active_alerts(
    companies: Iterable[Mapping[str, Any]],
    *,
    rule_version: str,
    as_of: str,
) -> list[dict[str, Any]]:
    alerts: list[dict[str, Any]] = []

    def add(
        company: Mapping[str, Any],
        rule_id: str,
        severity: str,
        title: str,
        message: str,
    ) -> None:
        ticker = str(company.get("ticker", ""))
        alerts.append(
            {
                "alert_id": f"{rule_version}:{ticker}:{rule_id}",
                "rule_id": rule_id,
                "rule_version": rule_version,
                "ticker": ticker,
                "company_name": str(company.get("name", "")),
                "severity": severity,
                "title": title,
                "message": message,
                "as_of": as_of,
                "active": True,
            }
        )

    for company in companies:
        actionable = (
            company.get("eligible") is True
            and company.get("investment_state")
            in {"investment_candidate", "conditional_candidate"}
        )
        index = company.get("priority_index")
        if actionable and isinstance(index, (int, float)):
            if index >= 80:
                add(
                    company,
                    "priority_index_80",
                    "opportunity",
                    "買い候補スコア",
                    f"投資優先指数が{index:.1f}です。根拠とRiskを確認してください。",
                )
        market = company.get("market", {})
        valuation = company.get("valuation", {})
        price = market.get("price") if isinstance(market, Mapping) else None
        buy = (
            valuation.get("buy_reference")
            if isinstance(valuation, Mapping)
            else None
        )
        strong = (
            valuation.get("strong_buy_reference")
            if isinstance(valuation, Mapping)
            else None
        )
        if (
            actionable
            and isinstance(price, (int, float))
            and isinstance(strong, (int, float))
            and price <= strong
        ):
            add(
                company,
                "price_below_strong_buy_reference",
                "opportunity",
                "強い買い目安以下",
                "現在株価が強い買い目安価格以下です。",
            )
        elif (
            actionable
            and isinstance(price, (int, float))
            and isinstance(buy, (int, float))
            and price <= buy
        ):
            add(
                company,
                "price_below_buy_reference",
                "opportunity",
                "買い目安以下",
                "現在株価が買い目安価格以下です。",
            )
        margin = (
            valuation.get("margin_of_safety")
            if isinstance(valuation, Mapping)
            else None
        )
        if (
            actionable
            and isinstance(margin, (int, float))
            and margin >= 0.20
        ):
            add(
                company,
                "fair_value_margin_20",
                "opportunity",
                "理論価値から20%以上割安",
                f"標準理論価値に対する割安率は{margin * 100:.1f}%です。",
            )
        risk = company.get("risk_engine", {})
        level = risk.get("level") if isinstance(risk, Mapping) else None
        if (
            company.get("investment_state") == "investment_hold"
            and level in {"critical", "high"}
        ):
            add(
                company,
                f"risk_{level}",
                "risk",
                "投資保留Risk",
                "重大度の高いRiskがあります。点数に関係なく投資保留です。",
            )
    return sorted(
        alerts,
        key=lambda item: (
            item["severity"] != "risk",
            item["ticker"],
            item["rule_id"],
        ),
    )
