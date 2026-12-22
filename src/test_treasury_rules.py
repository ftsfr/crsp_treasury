"""Tests of the return, portfolio, runness and coupon rules on made-up bonds.

No licensed data are needed. The rules are described in README.md, "Method".
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import pandas as pd
import pytest

from calc_gsw_prices import build_cashflows_for_date, get_coupon_dates
from calc_treasury_bond_returns import (
    FLOWER_BONDS,
    calc_monthly_returns,
    group_portfolios,
)
from merge_auction_with_runness import merge_auction_with_runness
from merge_crsp_with_runness import merge_crsp_with_runness

JAN = pd.Timestamp("2001-01-31")
FEB = pd.Timestamp("2001-02-28")
MAR = pd.Timestamp("2001-03-31")


def daily_quotes(kytreasno, start, end, prices=None, coupons=None, maturity="2003-02-15"):
    """Daily rows in CRSP's layout. The first row has a return only if it is the
    first day of the data, 2001-01-01, as in the CRSP file."""
    days = pd.bdate_range(start, end)
    df = pd.DataFrame({"caldt": days, "kytreasno": float(kytreasno)})
    df["price_dirty"] = 100.0 if prices is None else prices
    df["tdpdint"] = 0.0
    for day, amount in (coupons or {}).items():
        df.loc[df["caldt"] == day, "tdpdint"] = amount
    previous = df["price_dirty"].shift()
    if days[0] == pd.Timestamp("2001-01-01"):
        previous.iloc[0] = 100.0
    df["tdretnua"] = (df["price_dirty"] + df["tdpdint"]) / previous - 1
    df["days_to_maturity"] = (pd.Timestamp(maturity) - df["caldt"]).dt.days
    return df


def monthly(*bonds):
    """Monthly returns by (kytreasno, month_end). Bond 1 trades on every day."""
    df = pd.concat([daily_quotes(1, "2001-01-01", "2001-03-30"), *bonds])
    return calc_monthly_returns(df).set_index(["kytreasno", "month_end"])["tdretnua"]


class TestMonthlyReturn:
    def test_first_month_of_the_data_is_kept(self):
        """The first daily return reaches back to the end of the month before."""
        assert monthly().index.tolist() == [(1.0, JAN), (1.0, FEB), (1.0, MAR)]

    def test_month_of_issue_has_no_return(self):
        returns = monthly(daily_quotes(2, "2001-02-15", "2001-03-30"))
        assert returns[2.0].index.tolist() == [MAR]

    def test_month_of_maturity_has_no_return(self):
        returns = monthly(daily_quotes(2, "2001-01-01", "2001-02-14"))
        assert returns[2.0].index.tolist() == [JAN]

    def test_bond_first_quoted_on_the_last_day_is_not_a_zero_return(self):
        returns = monthly(daily_quotes(2, "2001-02-28", "2001-03-30"))
        assert returns[2.0].index.tolist() == [MAR]

    def test_missing_price_at_month_end_has_no_return(self):
        """Neither the month that ends without a price nor the next has a return."""
        bond = daily_quotes(2, "2001-01-01", "2001-03-30")
        bond.loc[bond["caldt"] == "2001-01-31", ["price_dirty", "tdretnua"]] = None
        bond.loc[bond["caldt"] == "2001-02-01", "tdretnua"] = None
        assert monthly(bond)[2.0].index.tolist() == [MAR]

    def test_coupon_is_counted_but_not_reinvested(self):
        """100 grows to 97 + 3 paid on the 15th, then to 99: (99 + 3) / 100 - 1."""
        days = pd.bdate_range("2001-01-01", "2001-02-28")
        prices = pd.Series(100.0, index=days)
        prices["2001-02-15":] = 97.0
        prices["2001-02-28"] = 99.0
        bond = daily_quotes(
            2, days[0], days[-1], prices.to_numpy(), {"2001-02-15": 3.0}
        )
        compounded = (1 + bond.loc[bond["caldt"] > JAN, "tdretnua"]).prod() - 1
        assert monthly(bond)[2.0, FEB] == pytest.approx(0.02)
        assert compounded > 0.0206

    def test_coupon_paid_on_the_first_trading_day_is_counted(self):
        """100 becomes 97 + 3 paid on the first day, then 99: (99 + 3) / 100 - 1."""
        days = pd.bdate_range("2001-01-01", "2001-02-28")
        prices = pd.Series(100.0, index=days)
        prices["2001-02-01":] = 97.0
        prices["2001-02-28"] = 99.0
        bond = daily_quotes(
            2, days[0], days[-1], prices.to_numpy(), {"2001-02-01": 3.0}
        )
        assert monthly(bond)[2.0, FEB] == pytest.approx(0.02)


class TestPortfolios:
    def month(self, *bonds):
        """Portfolios of (kytreasno, days to maturity, return) in one month."""
        df = pd.DataFrame(bonds, columns=["kytreasno", "days_to_maturity", "tdretnua"])
        return group_portfolios(df.assign(month_end=JAN)).set_index("DATE").loc[JAN]

    def test_equal_weights_within_a_maturity_group(self):
        result = self.month((1, 100, 0.01), (2, 150, 0.03), (3, 1800, 0.05))
        assert result["1"] == pytest.approx(0.02)
        assert result["10"] == pytest.approx(0.05)

    def test_maturities_from_five_years_are_left_out(self):
        assert list(self.month((1, 1800, 0.01), (2, 1827, 0.03)).index) == ["10"]

    def test_issue_on_a_bucket_edge_is_in_the_longer_bucket(self):
        """1461 days are exactly 4 years: bucket 9 (4 to 4.5 years), not bucket 8."""
        assert list(self.month((1, 1461, 0.01)).index) == ["9"]
        assert list(self.month((1, 1460, 0.01)).index) == ["8"]

    def test_list_of_flower_bonds(self):
        """The ten bonds of the Treasury's 1965 table that enter the buckets."""
        assert set(FLOWER_BONDS["kytreasno"]) == {
            200925,
            200944,
            200963,
            201003,
            201434,
            201498,
            201842,
            202227,
            202656,
            202993,
        }

    @pytest.mark.parametrize("flower", FLOWER_BONDS["kytreasno"])
    def test_flower_bonds_are_left_out(self, flower):
        assert self.month((1, 100, 0.01), (flower, 100, 0.03))["1"] == 0.01


class TestRunness:
    @pytest.fixture
    def data_dir(self, tmp_path):
        """Run ranks for one bond on one day, and one bond without a rank."""
        day = pd.Timestamp("2001-02-28")
        pd.DataFrame(
            {"date": [day], "cusip": ["AAAAAAAA1"], "run": [0]}
        ).assign(term="2-Year", type="Note").to_parquet(
            tmp_path / "treasuries_with_run_status.parquet"
        )
        pd.DataFrame({"caldt": day, "tcusip": ["AAAAAAAA", "BBBBBBBB"]}).to_parquet(
            tmp_path / "CRSP_TFZ_consolidated.parquet"
        )
        pd.DataFrame(
            {"auctionDate": day, "cusip": ["AAAAAAAA1", "BBBBBBBB2"]}
        ).assign(term="2-Year", type="Note").to_parquet(
            tmp_path / "treasury_auction_stats.parquet"
        )
        return tmp_path

    @pytest.mark.parametrize(
        "merge", [merge_crsp_with_runness, merge_auction_with_runness]
    )
    def test_unmatched_issue_is_not_on_the_run(self, data_dir, merge):
        run = merge(data_dir=data_dir)["run"]
        assert run.tolist() == [0, -1]
        assert run.dtype == "int64"


class TestCouponDates:
    @pytest.mark.parametrize(
        "quote,maturity,expected",
        [
            ("2023-07-03", "2024-08-31", ["2023-08-31", "2024-02-29", "2024-08-31"]),
            ("2024-02-28", "2024-08-31", ["2024-02-29", "2024-08-31"]),
            ("2023-07-03", "2024-06-30", ["2023-12-31", "2024-06-30"]),
            ("2023-07-03", "2024-02-29", ["2023-08-31", "2024-02-29"]),
            ("2023-07-03", "2024-02-15", ["2023-08-15", "2024-02-15"]),
            ("2023-08-15", "2024-02-15", ["2024-02-15"]),
        ],
    )
    def test_dates_are_counted_back_from_maturity(self, quote, maturity, expected):
        assert get_coupon_dates(quote, maturity).tolist() == [
            pd.Timestamp(d) for d in expected
        ]

    def test_no_coupon_on_or_before_the_dated_date(self):
        """Quoted three days before it is issued, a two-year note has four coupons."""
        dates = get_coupon_dates("2017-01-27", "2019-01-31", "2017-01-31")
        assert dates.tolist() == [
            pd.Timestamp(d)
            for d in ["2017-07-31", "2018-01-31", "2018-07-31", "2019-01-31"]
        ]

    def test_no_dates_at_maturity(self):
        assert get_coupon_dates("2024-02-29", "2024-02-29") is None

    def test_cashflows(self):
        """The last payment holds the coupon and the principal."""
        bond = {
            "caldt": pd.Timestamp("2024-02-28"),
            "tdatdt": pd.Timestamp("2022-08-31"),
            "tmatdt": pd.Timestamp("2024-08-31"),
            "tcouprt": 4.0,
        }
        cashflows = build_cashflows_for_date(pd.DataFrame([bond]))
        assert cashflows.iloc[0].tolist() == [2.0, 102.0]

    def test_cashflows_before_the_dated_date(self):
        """A one-year note quoted before it is issued pays no coupon on that day."""
        bond = {
            "caldt": pd.Timestamp("2024-02-27"),
            "tdatdt": pd.Timestamp("2024-02-29"),
            "tmatdt": pd.Timestamp("2025-02-28"),
            "tcouprt": 4.0,
        }
        cashflows = build_cashflows_for_date(pd.DataFrame([bond]))
        assert cashflows.columns.tolist() == [
            pd.Timestamp("2024-08-31"),
            pd.Timestamp("2025-02-28"),
        ]
        assert cashflows.iloc[0].tolist() == [2.0, 102.0]
