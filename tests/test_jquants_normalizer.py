import unittest
from datetime import datetime, timezone
from decimal import Decimal

from dividendos.data.normalizers import JQuantsNormalizer
from dividendos.data.providers import ProviderBatch, ProviderSnapshot


class JQuantsNormalizerTests(unittest.TestCase):
    def test_verified_fields_are_normalized_without_mixing_scopes(self):
        snapshot = ProviderSnapshot(
            provider_id="jquants",
            retrieved_at=datetime(2025, 11, 5, tzinfo=timezone.utc),
            batches=(
                ProviderBatch(
                    "listed_companies",
                    (
                        {
                            "Date": "2025-11-05",
                            "Code": "12340",
                            "CoName": "実在名ではないテスト会社",
                            "MktNm": "プライム",
                            "S33": "3650",
                            "S33Nm": "電気機器",
                        },
                    ),
                ),
                ProviderBatch(
                    "daily_prices",
                    (
                        {
                            "Date": "2025-11-04",
                            "Code": "12340",
                            "O": "1000",
                            "H": "1100",
                            "L": "900",
                            "C": "1050",
                            "Vo": "100",
                            "AdjO": "100",
                            "AdjH": "110",
                            "AdjL": "90",
                            "AdjC": "105",
                            "AdjVo": "1000",
                        },
                    ),
                ),
                ProviderBatch(
                    "financials",
                    (
                        {
                            "DiscDate": "2025-05-10",
                            "DiscTime": "15:30:00",
                            "Code": "12340",
                            "DiscNo": "D-1",
                            "DocType": "FYFinancialStatements_Consolidated_JP",
                            "CurPerType": "FY",
                            "CurPerEn": "2025-03-31",
                            "Sales": "1000000000",
                            "OP": "200000000",
                            "NP": "120000000",
                            "EPS": "120",
                            "TA": "2000000000",
                            "Eq": "1200000000",
                            "EqAR": "0.6",
                            "BPS": "1200",
                            "CFO": "180000000",
                            "CFI": "-50000000",
                            "CashEq": "300000000",
                            "DivAnn": "60",
                            "PayoutRatioAnn": "50",
                            "FDivAnn": "65",
                            "FEPS": "130",
                            "ShOutFY": "1000000",
                            "TrShFY": "10000",
                            "RetroRst": "false",
                            "NCSales": "900000000",
                            "NCOP": "150000000",
                            "NCNP": "90000000",
                            "NCEPS": "90",
                            "NCTA": "1800000000",
                            "NCEq": "1000000000",
                            "NCEqAR": "0.555",
                            "NCBPS": "1000",
                        },
                    ),
                ),
            ),
        )

        dataset = JQuantsNormalizer().normalize(snapshot)

        self.assertEqual(dataset.companies[0].company_id, "1234")
        self.assertEqual(dataset.companies[0].sector_code, "3650")
        point = dataset.price_histories[0].points[0]
        self.assertEqual(point.close, Decimal("1050"))
        self.assertTrue(
            point.source.source_record_id.startswith("price-unadjusted:")
        )
        self.assertEqual(len(dataset.financial_statements), 2)
        scopes = {item.consolidation_scope for item in dataset.financial_statements}
        self.assertEqual(scopes, {"consolidated", "non_consolidated"})
        consolidated = next(
            item
            for item in dataset.financial_statements
            if item.consolidation_scope == "consolidated"
        )
        facts = {fact.name: fact.value for fact in consolidated.facts}
        self.assertEqual(facts["revenue"], Decimal("1000000000"))
        self.assertEqual(facts["payout_ratio_annual"], Decimal("0.5"))
        self.assertEqual(facts["retrospective_restatement"], Decimal("0"))
        self.assertEqual(consolidated.disclosed_at.isoformat(), "2025-05-10T15:30:00+09:00")


if __name__ == "__main__":
    unittest.main()
