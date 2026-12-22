"""Monthly Treasury returns and the maturity-sorted portfolios of He, Kelly and Manela (2017).

He, Kelly and Manela use the ten six-month portfolios of CRSP's Fama maturity
portfolio file, so the rules here are CRSP's (US Government Bonds guide, 1998,
section 4.2; US Treasury Database Guide, "Fama Maturity Portfolios"):

- the return of an issue is CRSP's monthly unadjusted return, and it is missing
  unless the issue has a price at the end of both this month and the last one;
- maturity is measured from the quote date that ends the month;
- flower bonds are left out;
- each portfolio is an equal-weighted average.

README.md ("Method") lists where this code departs from CRSP.
"""

import sys
import warnings
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import chartbook
import numpy as np
import pandas as pd

from pull_CRSP_treasury import load_CRSP_treasury_consolidated

warnings.filterwarnings("ignore", category=DeprecationWarning)

BASE_DIR = chartbook.env.get_project_root()
DATA_DIR = BASE_DIR / "_data"

# Flower bonds: Treasury accepted them at par in payment of estate taxes, so they
# traded above the value of their cash flows. CRSP flags them in the issue
# variable `iflwr`, which our pull does not contain. Until it does, this list
# stands in for the flag; at the next pull, replace it with `iflwr != 1`.
# Marked as redeemable at par for estate taxes in the Annual Report of the
# Secretary of the Treasury, fiscal year 1965, Table 36, footnote 4.
FLOWER_BONDS = pd.DataFrame(
    [
        (200925, 4.125, "1973-11-15"),
        (200944, 4.125, "1974-02-15"),
        (200963, 4.250, "1974-05-15"),
        (201003, 3.875, "1974-11-15"),
        (201434, 4.000, "1980-02-15"),
        (201498, 3.500, "1980-11-15"),
        (201842, 3.250, "1985-05-15"),
        (202227, 3.500, "1990-02-15"),
        (202656, 3.000, "1995-02-15"),
        (202993, 3.500, "1998-11-15"),
    ],
    columns=["kytreasno", "tcouprt", "tmatdt"],
)


def group_portfolios(bond_returns=None):
    """Group Treasury bonds into portfolios based on remaining days to maturity.

    Parameters
    ----------
    bond_returns : pd.DataFrame
        Monthly returns from calc_monthly_returns, with the columns month_end,
        kytreasno, days_to_maturity (at the end of the month) and tdretnua.
        Flower bonds are dropped here.

    Returns
    -------
    pd.DataFrame
        Pivoted DataFrame with portfolio returns by maturity group
    """
    is_flower = bond_returns["kytreasno"].isin(FLOWER_BONDS["kytreasno"])
    bond_returns = bond_returns[~is_flower].copy()

    # Convert days to years for maturity grouping
    bond_returns["years_to_maturity"] = bond_returns["days_to_maturity"] / 365.25

    # Create 6-month maturity groups (0.5 year intervals). CRSP says "1 to 6 months,
    # 7 to 12 months, ..." but not how it counts a month. See README.md, "Method".
    bins = np.arange(0, 5.5, 0.5)  # [0.0, 0.5, 1.0, ..., 5.0]
    labels = [f"{i + 1}" for i in range(len(bins) - 1)]

    # Assign maturity bins based on years to maturity
    bond_returns["tau_group"] = pd.cut(
        bond_returns["years_to_maturity"], bins=bins, labels=labels, right=False
    )
    bond_returns = bond_returns.dropna(subset=["tau_group"])
    bond_returns["tau_group"] = bond_returns["tau_group"].astype(int)
    bond_returns = bond_returns.dropna(subset=["tdretnua"])
    bond_returns["tdretnua"] = bond_returns["tdretnua"]

    # Group by date and maturity group, then compute the mean return
    grouped = (
        bond_returns.groupby(["month_end", "tau_group"])["tdretnua"]
        .mean()
        .reset_index()
    )

    # Pivot the table
    pivoted = grouped.pivot(index="month_end", columns="tau_group", values="tdretnua")

    # Rename columns to maturity group numbers
    pivoted.columns = [f"{int(col)}" for col in pivoted.columns]

    # Reset index to make DATE a column
    pivoted = pivoted.reset_index()
    pivoted = pivoted.rename(columns={"month_end": "DATE"})

    return pivoted


def calc_treasury_bond_returns(data_dir=DATA_DIR):
    """Calculate Treasury bond portfolio returns using consolidated data with runness.

    Parameters
    ----------
    data_dir : Path or str
        Directory where the data files are stored

    Returns
    -------
    pd.DataFrame
        Portfolio returns by maturity group
    """
    bond_returns = load_CRSP_treasury_consolidated(
        data_dir=data_dir, with_runness=False
    )
    portfolio_returns = group_portfolios(bond_returns)
    return portfolio_returns


def calc_monthly_returns(daily_returns):
    """Calculate CRSP's monthly unadjusted return from the daily file.

    The return of an issue in a month is

        (price + accrued interest at the end of the month + interest paid in it)
        / (price + accrued interest at the end of the last month) - 1

    Interest is not reinvested. A month is kept only if the issue has a return on
    the month's first trading day (so a price at the end of the last month) and a
    price on its last trading day. The month of issue and the month of maturity
    therefore have no return.

    Parameters
    ----------
    daily_returns : pd.DataFrame
        Daily CRSP data with the columns kytreasno, caldt, price_dirty, tdpdint
        and tdretnua. Trading days are the dates that occur in this table.

    Returns
    -------
    pd.DataFrame
        One row per month_end and kytreasno. tdretnua is the monthly return (a
        decimal, not annualized); the other columns hold their value on the last
        trading day of the month.
    """
    keys = ["month_end", "kytreasno"]
    df = daily_returns.copy()
    df["caldt"] = pd.to_datetime(df["caldt"])
    df["month_end"] = df["caldt"] + pd.offsets.MonthEnd(0)
    df = df.sort_values(keys + ["caldt"])

    trading_days = df.groupby("month_end")["caldt"].agg(["min", "max"])
    interest_paid = df.groupby(keys)["tdpdint"].sum()
    first = df.drop_duplicates(keys, keep="first").set_index(keys)
    last = df.drop_duplicates(keys, keep="last").set_index(keys)

    # The first daily return gives the full price at the end of the last month,
    # also for the first month in the data
    start_price = (first["price_dirty"] + first["tdpdint"]) / (1 + first["tdretnua"])
    monthly_return = (last["price_dirty"] + interest_paid) / start_price - 1

    month = last.index.get_level_values("month_end")
    is_complete = (
        (first["caldt"] == trading_days["min"].reindex(month).to_numpy())
        & (last["caldt"] == trading_days["max"].reindex(month).to_numpy())
        & monthly_return.notna()
    )

    monthly_returns = last.drop(columns=["caldt"])
    monthly_returns["tdretnua"] = monthly_return.astype(float)
    return monthly_returns[is_complete].reset_index()


def calc_returns(data_dir=DATA_DIR):
    daily_returns = load_CRSP_treasury_consolidated(
        data_dir=data_dir, with_runness=False
    )
    monthly_returns = calc_monthly_returns(daily_returns)
    portfolio_returns = group_portfolios(monthly_returns)
    return portfolio_returns


if __name__ == "__main__":
    # Load daily treasury returns
    daily_returns = load_CRSP_treasury_consolidated(
        data_dir=DATA_DIR, with_runness=False
    )

    # Calculate monthly returns
    monthly_returns = calc_monthly_returns(daily_returns)

    # Also calculate and save portfolio returns as before
    portfolio_returns = group_portfolios(monthly_returns)
    portfolio_returns.to_parquet(DATA_DIR / "treasury_bond_portfolio_returns.parquet")
