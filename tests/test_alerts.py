import unittest

from dividendos.application.alerts import build_active_alerts


class AlertProjectionTests(unittest.TestCase):
    def test_opportunity_and_risk_alerts_are_reproducible(self):
        companies = [
            {
                "ticker": "1234",
                "name": "Opportunity",
                "eligible": True,
                "investment_state": "investment_candidate",
                "priority_index": 82.5,
                "market": {"price": 800},
                "valuation": {
                    "buy_reference": 1000,
                    "strong_buy_reference": 850,
                    "margin_of_safety": 0.25,
                },
                "risk_engine": {"level": "none_detected"},
            },
            {
                "ticker": "5678",
                "name": "Hold",
                "eligible": True,
                "investment_state": "investment_hold",
                "priority_index": 82.5,
                "market": {"price": 800},
                "valuation": {
                    "buy_reference": 1000,
                    "strong_buy_reference": 850,
                    "margin_of_safety": 0.25,
                },
                "risk_engine": {"level": "high"},
            }
        ]

        first = build_active_alerts(
            companies,
            rule_version="test-v2",
            as_of="2025-11-06",
        )
        second = build_active_alerts(
            companies,
            rule_version="test-v2",
            as_of="2025-11-06",
        )

        self.assertEqual(first, second)
        self.assertEqual(len(first), 4)
        self.assertEqual(first[0]["severity"], "risk")
        self.assertEqual(
            {item["rule_id"] for item in first},
            {
                "priority_index_80",
                "price_below_strong_buy_reference",
                "fair_value_margin_20",
                "risk_high",
            },
        )

    def test_ineligible_company_never_emits_buy_alert(self):
        alerts = build_active_alerts(
            [
                {
                    "ticker": "9999",
                    "name": "Excluded",
                    "eligible": False,
                    "priority_index": 99,
                    "market": {"price": 1},
                    "valuation": {
                        "buy_reference": 1000,
                        "strong_buy_reference": 900,
                        "margin_of_safety": 0.9,
                    },
                    "risk_engine": {"level": "none_detected"},
                }
            ],
            rule_version="test-v2",
            as_of="2025-11-06",
        )

        self.assertEqual(alerts, [])

    def test_unresolved_company_never_emits_formal_risk_alert(self):
        alerts = build_active_alerts(
            [
                {
                    "ticker": "9998",
                    "name": "Evidence pending",
                    "eligible": True,
                    "investment_state": "evidence_required",
                    "risk_engine": {"level": "high"},
                }
            ],
            rule_version="test-v2",
            as_of="2025-11-06",
        )

        self.assertEqual(alerts, [])


if __name__ == "__main__":
    unittest.main()
