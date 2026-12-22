CRSP Treasury Data with Runness

## Overview

This dataset combines comprehensive U.S. Treasury daily price and yield data from CRSP (Center for Research in Security Prices) with auction-based runness calculations. It provides a complete historical time series of Treasury securities with on-the-run vs off-the-run classification where the auction data allow it.

## Key Features

- **Historical Depth**: Daily data from 1970 to present (2.5+ million observations)
- **Comprehensive Coverage**: Notes and Bonds with complete price, yield, and duration data
- **Runness**: Calculated from actual auction data, grouped by security type and standard auction terms
- **Daily Time Series**: Bid/ask prices, yields, duration, returns, and accrued interest
- **GSW Model-Implied Pricing**: Model-implied dirty/clean prices and YTM from the Fed's published Svensson yield curve parameters

## Data Sources

- **Primary**: CRSP Treasury Database via WRDS (Wharton Research Data Services)
- **Runness Enhancement**: TreasuryDirect.gov auction data merged by CUSIP and date
- **GSW Pricing**: Federal Reserve published Svensson yield curve parameters (feds200628.csv)
- **Merge Strategy**: Left join CRSP data with auction-based runness calculations; left join GSW model-implied prices

## Important Note on Data Lag

**CRSP data may have a lag of several weeks to months** depending on when CRSP updates their database. For analysis requiring the most current data, use the `treasury_auctions` dataset instead, whose source is updated within days of each auction. (The copy built in December 2026 stops in February 2026.)

## Main Columns

### Identifiers

#### kytreasno
**Treasury Record Identifier**
- CRSP's unique treasury issue identifier
- Primary key in CRSPAccess database
- Type: Float64

#### kycrspid
**CRSP-Assigned Unique ID (String Format)**
- Format: `YYYYMMDD.TCCCCE` where:
  - `YYYYMMDD` = Maturity Year, Month, and Day (tmatdt)
  - `T` = Type of Issue (itype)
  - `CCCC` = Integer part of Coupon Rate (tcouprt) × 100
  - `E` = Uniqueness Number (iuniq)
- Example: `19850515.504250` identifies a 4¼% callable bond which matured on May 15, 1985
- Type: string
- Note: CRSP recommends using the underlying variables (tmatdt, itype, tcouprt) rather than parsing this composite ID

#### tcusip
**Treasury CUSIP**
- Committee on Uniform Security Identification Procedures number
- First 8 characters of the 9-character CUSIP (no check digit)
- CUSIP assignment began in 1968
- Issues that matured prior to 1968 are assigned `OXX`
- Earliest maturity with CUSIP: February 15, 1969
- Type: object (string)

### Key Dates

#### caldt
**Quotation Date**
- Date associated with the daily quotation
- Main time series index
- Type: datetime64[ns]
- Range: 1970-01-02 to 2026-06-30

#### tdatdt
**Date Dated by Treasury**
- Date from which coupon issues begin accruing interest
- May result in modified first coupon payment if not a regular interest payment date
- Missing if not available or not applicable
- Type: datetime64[ns]

#### tmatdt
**Maturity Date at Time of Issue**
- Original maturity date for all securities
- For consol bonds: set to 2099-04-01
- Type: datetime64[ns]

#### tfcaldt
**First Eligible Call Date**
- First eligible call date at time of issue
- All interest payment dates beginning with tfcaldt are possible call dates
- Missing if the issue is not callable
- Type: datetime64[ns]

### Prices and Yields

#### tdbid
**Daily Bid Price**
- Daily bid price per $100 face value
- Null when missing
- Type: Float64

#### tdask
**Daily Ask Price**
- Daily ask price per $100 face value
- Null when missing
- Type: Float64

#### price_dirty
**Dirty Price (Full Price)**
- Clean price plus accrued interest
- Calculated as: (tdbid + tdask)/2 + tdaccint
- Represents the actual price paid by buyer
- Type: Float64

#### tdaccint
**Daily Series of Total Accrued Interest**
- Calculated based on days between interest payment dates
- Represents accrued interest per $100 face value
- Computed from last payment date (or dated date for first coupon) to quotation date
- Type: Float64

#### tdyld
**Daily Series of Promised Yield (Yield to Maturity)**
- A **continuously compounded daily rate**, as a decimal (0.0001 is about 3.7% a year)
- Bond-equivalent yield, comparable with `gsw_ytm`: `2 * (exp(182.5 * tdyld) - 1)`
- Single interest rate that equates present value of future cash flows to full price
- Full price = nominal price + accrued interest
- Null if the price is missing
- Type: Float64

### GSW Model-Implied Values

These columns are filled **from January 2017 on** (`GSW_START_DATE` in `dodo.py`) to keep the run short.

#### gsw_price_dirty
**GSW Model-Implied Dirty Price**
- Present discounted value of all future cashflows using the Fed's published Svensson (Nelson-Siegel-Svensson) yield curve parameters
- Calculated as: `cashflows @ discount_factors` where discount factors `d(t) = exp(-y(t) * t)` come from the Svensson model
- Svensson parameters (BETA0-3, TAU1-2) are published daily by the Federal Reserve
- Coupon dates are counted back from maturity, on the last day of the month if the bond matures on one. No coupon is paid on or before the dated date
- NaN before 2017 and on dates without Fed yield curve parameters
- Type: Float64
- Reference: Gurkaynak, Sack, and Wright (2007)

#### gsw_price_clean
**GSW Model-Implied Clean Price**
- GSW dirty price minus accrued interest
- Calculated as: `gsw_price_dirty - tdaccint`
- NaN when gsw_price_dirty is NaN
- Type: Float64

#### gsw_ytm
**GSW Model-Implied Yield to Maturity**
- Bond-equivalent yield implied by the GSW dirty price
- Annual rate with semiannual compounding, as a decimal. CRSP's `tdyld` is a daily rate: convert it before comparing the two
- Solved via root-finding: the yield `y` such that `sum(CF_j / (1 + y/2)^(2*t_j)) = gsw_price_dirty`
- NaN when gsw_price_dirty is NaN
- Type: Float64

### Security Characteristics

#### tcouprt
**Coupon Rate**
- Annual rate of interest stated on the face of the security
- Expressed as a percent
- Example: 4.0 = 4% annual coupon
- Type: Float64

#### itype
**Type of Issue**
- Code indicating security type:
  - `1` = Noncallable bond
  - `2` = Noncallable note
  - `3` = Certificate of indebtedness
  - `4` = Treasury Bill
  - `5` = Callable bond
  - `6` = Callable note
  - `7` = Tax Anticipation Certificate of Indebtedness
  - `8` = Tax Anticipation Bill
  - `9` = Other, flags issues with unusual provisions
  - `10` = Reserved for future use
  - `11` = Inflation-Adjusted Bonds (TIPS)
  - `12` = Inflation-Adjusted Notes (TIPS)
- Type: Float64
- Distribution in current dataset:
  - Type 1 (Noncallable Bond): 653,340 observations
  - Type 2 (Noncallable Note): 1,920,764 observations

#### callable
**Callable Flag**
- Boolean indicating if the security is callable
- True = Security can be called before maturity
- False = Security cannot be called
- Type: bool
- Note: Always False here, because the pull takes only itype 1 and 2 (noncallable)

#### original_maturity
**Original Maturity (Years)**
- Time from issue date to maturity in years
- Calculated as (tmatdt - tdatdt) / 365, **rounded to whole years**
- Type: Float64

#### years_to_maturity
**Years to Maturity**
- Time from quotation date to maturity in years
- Calculated as (tmatdt - caldt) / 365, **rounded to whole years**. Use `days_to_maturity` for anything finer
- Type: Float64

#### days_to_maturity
**Days to Maturity**
- Integer number of days from quotation date to maturity
- Calculated as (tmatdt - caldt).days
- Type: int64

### Risk and Return Measures

#### tdduratn
**Daily Series of Macaulay's Duration**
- Weighted average number of days until cash flows occur
- Present values (discounted by yield to maturity) of each payment used as weights
- For securities with only single payment at maturity (including bills): duration equals days to maturity
- Missing values: -1 (or -99 for TIPS)
- Type: Float64
- Reference: Macaulay, F.R. (1938). "Some Theoretical Problems of Interest Rates, Bond Yields and Stock Prices in the United States Since 1856." NBER.

#### tdretnua
**Daily Unadjusted Return**
- Calculated as: (Price change + Accrued interest + Paid interest) / (Previous day's price + accrued interest)
- Formula: `(Price_t + AccInt_t + PaidInt_t) / (Price_{t-1} + AccInt_{t-1}) - 1`
- Null when the price is missing for the current or previous day
- For bills: tdpdint and tdaccint are always zero, simplifying to price return only
- Type: Float64

### Outstanding Amounts

#### tdpubout
**Daily Series of Publicly Held Outstanding**
- Amount (face value) held by the public in millions of dollars
- Derived from monthly series tmpubout
- Missing when unavailable
- Type: Float64

#### tdtotout
**Daily Series of Total Amount Outstanding**
- Total amount (face value) issued and still outstanding
- Expressed in millions of dollars
- Derived from monthly series tmtotout
- Missing when unavailable
- Type: Float64

#### tdpdint
**Daily Series of Paid Interest**
- Coupon interest paid since previous trading day
- Always zero for non-coupon issues
- Almost always zero for coupon issues (non-zero only on payment dates)
- Type: Float64

### Runness and Auction Data

#### run
**Runness Indicator**
- Indicates how recently the security was issued relative to others in its auction series
- Values:
  - `0` = On-the-run (most recently issued for this term)
  - `1` = First off-the-run
  - `2` = Second off-the-run
  - etc.
  - `-1` = Unknown: no match in the auction data
- Type: int64
- Calculated from auction data grouped by:
  - Security type (Note vs Bond)
  - Standard auction terms (2Y, 3Y, 5Y, 7Y, 10Y, 20Y, 30Y)
- `-1` covers 249,920 rows (9.7%): issues sold before the auction data begin in November 1979 or after they end in February 2026, a few issues missing from them, and quotes made before the issue date. Before December 2026 these rows had `run = 0`
- **From March 2026 on, `run` is out of date**: the auction data on disk stop in February 2026, so an issue that has been replaced since still shows `0`

#### auction_term
**Auction Term Designation**
- Standard auction term used for runness calculation
- Values: "2-Year", "3-Year", "5-Year", "7-Year", "10-Year", "20-Year", "30-Year"
- Type: object (string)
- Missing for securities without auction data match

#### auction_type
**Auction Security Type**
- Security type from auction data: "Note" or "Bond"
- Used in runness calculation grouping
- Type: object (string)
- Missing for securities without auction data match

## Use Cases

### 1. Historical On-the-Run vs Off-the-Run Analysis

Study yield spreads and liquidity differences between on-the-run and off-the-run securities:

```python
import chartbook
import pandas as pd

DATA_DIR = chartbook.env.get_project_root() / "_data"
df = pd.read_parquet(DATA_DIR / "crsp_treasury_daily.parquet")

# Compare yields for 10-year notes
df_10y = df[
    (df['auction_term'] == '10-Year') &
    (df['caldt'] >= '2020-01-01')
]

# Calculate on-the-run vs off-the-run yield spread
otr_yields = df_10y[df_10y['run'] == 0].groupby('caldt')['tdyld'].mean()
off1_yields = df_10y[df_10y['run'] == 1].groupby('caldt')['tdyld'].mean()
# tdyld is a daily rate, so this is the spread of two daily rates
spread = off1_yields - otr_yields
```

### 2. Treasury Returns Calculation

Calculate holding period returns for different runness categories:

```python
# Calculate returns for on-the-run vs off-the-run (run = -1 is unknown)
returns_by_run = df.groupby(['caldt', 'run'])['tdretnua'].mean().unstack()

# Analyze return differences
return_spread = returns_by_run[1] - returns_by_run[0]  # Off-the-run minus on-the-run
```

The mean of this spread is 11 bp a year (daily mean × 252, February 1980 to June 2026). When unmatched issues were still marked `run = 0`, the same code gave 55 bp.

### 3. Duration Analysis by Runness

Examine if duration characteristics differ by runness:

```python
# Duration statistics by runness and term
duration_stats = df.groupby(['auction_term', 'run']).agg({
    'tdduratn': ['mean', 'std', 'count'],
    'years_to_maturity': 'mean'
})
```

### 4. Price Discovery and Liquidity

Study bid-ask spreads as proxy for liquidity:

```python
# Calculate bid-ask spread
df['bid_ask_spread'] = df['tdask'] - df['tdbid']
df['spread_pct'] = (df['bid_ask_spread'] / ((df['tdbid'] + df['tdask'])/2)) * 100

# Compare spreads by runness
liquidity = df.groupby('run').agg({
    'spread_pct': ['mean', 'median'],
    'tdpubout': 'mean'
})
```

### 5. GSW Model-Implied Price Analysis

Compare market prices against the yield-curve-implied fair value:

```python
import numpy as np

# Filter to priceable bonds with GSW prices
df_priced = df[df['gsw_price_dirty'].notna()].copy()

# Price error: market vs model
df_priced['price_error'] = df_priced['price_dirty'] - df_priced['gsw_price_dirty']
df_priced['price_error_pct'] = df_priced['price_error'] / df_priced['price_dirty'] * 100

# Yield spread: market YTM vs GSW-implied YTM
# (tdyld is a continuously compounded daily rate, gsw_ytm a bond-equivalent yield)
market_ytm = 2 * (np.exp(182.5 * df_priced['tdyld'].astype(float)) - 1)
df_priced['yield_spread'] = market_ytm - df_priced['gsw_ytm']

# Analyze cheapness/richness by runness
cheapness = df_priced.groupby('run')['price_error_pct'].mean()
```

### 6. Term Structure Analysis

Build yield curves for on-the-run securities:

```python
# On-the-run yield curve for a specific date
date = '2023-12-29'  # a trading day
otr = df[(df['caldt'] == date) & (df['run'] == 0)].copy()
otr = otr.sort_values('days_to_maturity')
otr['ytm'] = 200 * (np.exp(182.5 * otr['tdyld'].astype(float)) - 1)

# Plot yield curve
import matplotlib.pyplot as plt
plt.plot(otr['days_to_maturity'] / 365.25, otr['ytm'])
plt.xlabel('Years to Maturity')
plt.ylabel('Yield (%)')
plt.title(f'On-the-Run Treasury Yield Curve: {date}')
```

## Comparison with treasury_auctions

| Feature | crsp_treasury_daily | treasury_auctions |
|---------|------------------------|-------------------------------|
| **Data Lag** | Weeks/months | Minimal (hours/days) |
| **Update Frequency** | Periodic CRSP updates | Very frequent |
| **Historical Depth** | 1970-present (daily) | Auction dates only |
| **Price Data** | Daily bid/ask/yields | Auction prices only |
| **Returns** | Daily returns | Not included |
| **Duration** | Macaulay duration | Not included |
| **Auction Statistics** | Not included | Comprehensive |
| **SOMA Data** | Not included | Yes |
| **Best For** | Historical analysis, returns, term structure | Current market, auction research |

## Data Quality Notes

1. **Missing Prices**: 44 rows have no bid, ask, or yield (null)
2. **Pre-CUSIP Era**: Securities maturing before 1968 have CUSIP = "OXX"
3. **Callable Securities**: Not included. The pull takes only itype 1 and 2
4. **Runness Coverage**: Rows without auction data match are assigned run=-1 (unknown)
5. **TIPS**: Not included, for the same reason
6. **Flower Bonds**: Included and not flagged. CRSP's flag `iflwr` is not in the pull; see `FLOWER_BONDS` in `src/calc_treasury_bond_returns.py`

## Loading the Data

### Direct loading:

```python
import chartbook
import pandas as pd

DATA_DIR = chartbook.env.get_project_root() / "_data"
df = pd.read_parquet(DATA_DIR / "crsp_treasury_daily.parquet")
```

### Loading without runness and GSW columns:

```python
from src.pull_CRSP_treasury import load_CRSP_treasury_consolidated
df = load_CRSP_treasury_consolidated(with_runness=False)
```

## Column Summary Table

| Column | Type | Description | Source |
|--------|------|-------------|--------|
| kytreasno | Float64 | Treasury record identifier | CRSP |
| kycrspid | string | CRSP composite ID | CRSP |
| tcusip | object | CUSIP identifier | CRSP |
| caldt | datetime64 | Quotation date | CRSP |
| tdatdt | datetime64 | Date dated by Treasury | CRSP |
| tmatdt | datetime64 | Maturity date | CRSP |
| tfcaldt | datetime64 | First callable date | CRSP |
| tdbid | Float64 | Daily bid price | CRSP |
| tdask | Float64 | Daily ask price | CRSP |
| tdaccint | Float64 | Accrued interest | CRSP |
| tdyld | Float64 | Yield to maturity (daily rate) | CRSP |
| tdpubout | Float64 | Publicly held outstanding | CRSP |
| tdtotout | Float64 | Total outstanding | CRSP |
| tdpdint | Float64 | Paid interest | CRSP |
| tcouprt | Float64 | Coupon rate | CRSP |
| itype | Float64 | Issue type code | CRSP |
| original_maturity | Float64 | Original maturity (whole years) | Calculated |
| years_to_maturity | Float64 | Years to maturity (whole years) | Calculated |
| tdduratn | Float64 | Macaulay's duration | CRSP |
| tdretnua | Float64 | Daily unadjusted return | CRSP |
| days_to_maturity | int64 | Days to maturity | Calculated |
| callable | bool | Callable flag | CRSP |
| price_dirty | Float64 | Full price (clean + accrued) | Calculated |
| gsw_price_dirty | Float64 | GSW model-implied dirty price | Fed + Calculated |
| gsw_price_clean | Float64 | GSW model-implied clean price | Fed + Calculated |
| gsw_ytm | Float64 | GSW model-implied yield to maturity | Fed + Calculated |
| run | int64 | Runness indicator (-1 = unknown) | Auction data |
| auction_term | object | Standard auction term | Auction data |
| auction_type | object | Auction security type | Auction data |

## Dataset Statistics

- **Total Observations**: 2,574,104
- **Date Range**: 1970-01-02 to 2026-06-30
- **Securities**: Notes (75%) and Bonds (25%)
- **All securities are non-callable** (the pull takes only itype 1 and 2)
- **Columns**: 29

## References

- CRSP Treasury Database Guide: https://www.crsp.org/products/documentation/crsp-treasury
- TreasuryDirect API: https://treasurydirect.gov/TA_WS/securities/jqsearch
- Runness calculation methodology: See [src/calc_treasury_run_status.py](../src/calc_treasury_run_status.py)
- Merge methodology: See [src/merge_crsp_with_runness.py](../src/merge_crsp_with_runness.py)
- Macaulay, F.R. (1938). "Some Theoretical Problems of Interest Rates, Bond Yields and Stock Prices in the United States Since 1856." National Bureau of Economic Research, pp. 44-53.
- Gürkaynak, Refet S., Brian Sack, and Jonathan H. Wright. "The US Treasury yield curve: 1961 to the present." Journal of Monetary Economics 54, no. 8 (2007): 2291-2304.
- GSW pricing methodology: See [src/calc_gsw_prices.py](../src/calc_gsw_prices.py)
- Fed yield curve parameters: https://www.federalreserve.gov/data/yield-curve-tables/feds200628.csv

## Related Datasets

- **treasury_auction_with_runness**: For current market data with comprehensive auction statistics
- **CRSP_TFZ_consolidated**: Same data without runness information
- **treasuries_with_run_status**: Pure runness calculations by date, CUSIP, term, and type
