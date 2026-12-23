# CRSP Treasury

A `doit`/`chartbook` data pipeline that builds U.S. Treasury return datasets from CRSP
(via WRDS) and TreasuryDirect auction data. Its core deliverable **replicates the
maturity-sorted U.S. Treasury bond test portfolios of He, Kelly, and Manela (2017)** —
10 equal-weighted portfolios in 6-month maturity buckets from 0 to 5 years — and the
replication is verified by automated tests against the published HKM data. As bonus
outputs for other downstream uses, the pipeline also computes on-the-run/off-the-run
("runness") status and GSW (Gürkaynak–Sack–Wright / Svensson) model-implied prices and
yields, and emits long-format `ftsfr_*` return datasets plus a published chartbook site.
This is one pipeline in the larger `ftsfr` monorepo.

## Quick Start

1. **Clone the repository**
   ```bash
   git clone https://github.com/ftsfr/crsp_treasury.git
   cd crsp_treasury
   ```

2. **Create a `.env` file** in the project root with your credentials:
   ```
   WRDS_USERNAME=your_wrds_username
   ```

3. Install [uv](https://docs.astral.sh/uv/getting-started/installation/). On the first run it installs Python and every
   package, at the versions in `uv.lock`

4. **Run the pipeline**
   ```bash
   uv run doit
   ```

## Pipeline

The DAG is defined in `dodo.py`; data flows through Parquet files in `_data/`, and final
HTML/site artifacts land in `_output/` and `docs/`. Running `uv run doit` executes the full chain:

1. **Pull** — TreasuryDirect auction stats, CRSP Treasury daily/info (WRDS), Fed yield-curve
   (GSW/Svensson) parameters, and He-Kelly-Manela factors.
2. **Runness** — derive on-the-run/off-the-run rank per term/type per business day, then
   merge that status onto the CRSP and auction data.
3. **GSW pricing** — price coupon bonds off the Svensson curve to get model-implied prices
   and yields (a bonus output, not needed for the HKM replication).
4. **Datasets** — emit the long-format `ftsfr_*` outputs.
5. **Test** — pytest checks: the rules on made-up bonds, GSW pricing sanity, and the HKM
   portfolio replication.
6. **Site** — build notebooks, charts, and the chartbook site (`docs/index.html`).

Run a single step with `uv run doit <task_name>` (see `uv run doit list`).

## Data Sources

- **CRSP Treasury Database** (via WRDS): Historical Treasury bond prices, yields, and characteristics
- **TreasuryDirect.gov**: Treasury auction data with bid-to-cover ratios, SOMA participation, and more
- **Federal Reserve yield curve parameters**: Gürkaynak–Sack–Wright (Svensson) parameters used for GSW model-implied bond pricing
- **He-Kelly-Manela factors and test portfolios**: intermediary asset-pricing factors and the published Treasury test portfolios used to verify the replication

## Outputs

The deliverables are long-format Parquet datasets with exactly three columns —
`unique_id`, `ds` (date), and `y` (value):

- `ftsfr_treas_bond_returns.parquet` — individual Treasury bond monthly returns
- `ftsfr_treas_bond_portfolio_returns.parquet` — returns of maturity-sorted portfolios
  (6-month maturity buckets). This is the HKM replication: it reconstructs the
  `US_bonds_01`–`US_bonds_10` test portfolios of He, Kelly, and Manela (2017), and
  `src/test_hkm_replication.py` asserts each portfolio matches the published HKM series
  (correlations of at least 0.9998 in the overlapping sample).

`crsp_treasury_daily.parquet` (daily quotes with runness and GSW prices) and
`treasury_auctions.parquet` are described in `docs_src/`.

The pipeline also publishes a chartbook site at `docs/index.html`.

## Method

He, Kelly, and Manela (2017, section 3) use the ten six-month portfolios of the file they
call CRSP's "Fama Bond Portfolios" (CRSP's name is "Fama Maturity Portfolios"). The rules
are therefore CRSP's (*Monthly US Government Bills, Notes, and Bonds* guide, 1998, section
4.2; *US Treasury Database Guide*, "Fama Maturity Portfolios"):

- **Return.** (Price + accrued interest at the end of the month + interest paid in it) /
  (price + accrued interest at the end of the last month) − 1. The price is the mean of bid
  and ask. Interest is not reinvested. An issue without a price at the end of both months
  has no return, so the month of issue and the month of maturity are left out.
- **Maturity.** Measured from the quote date that ends the month.
- **Issues.** Notes and bonds, without flower bonds. TIPS and bills are not in our pull.
- **Weights.** Equal.

Where we depart from CRSP, or CRSP is not clear:

- **Flower bonds.** The government accepted these bonds at par in payment of estate taxes,
  so they traded above the value of their cash flows. CRSP flags them in `iflwr`, which is
  **not in our pull**. We exclude the ten bonds listed in `FLOWER_BONDS` in
  `src/calc_treasury_bond_returns.py`. All ten are marked as redeemable at par in payment
  of estate taxes in the *Annual Report of the Secretary of the Treasury* for fiscal year
  1965 (Table 36, pp. 571-573, footnote 4;
  https://fraser.stlouisfed.org/files/docs/publications/treasar/AR_TREASURY_1965.pdf).
  The other non-callable bonds of that time that enter the buckets, such as the 4% of
  August 1973, are not. The flag should still replace the list at the next pull. The
  bond-level file keeps all ten.
- **Bucket edges.** CRSP says "1 to 6 months, 7 to 12 months, …" but not how it counts a
  month. We cut at multiples of half a year of 365.25 days. Months of 30.4 days, which CRSP
  uses in its bill files, fit HKM better: the share of returns equal to theirs at four
  decimals rises from 85% to 98%. That would move 475 of 6,750 portfolio returns by more
  than 1 bp, and none by more than 25 bp. We keep our edges, because no source states the
  rule.
- **Callable bonds.** The 1998 guide says only non-callable issues are included; the later
  guide says callable ones are too. HKM's file seems to follow the later guide: in
  February 1971 the only issue in their bucket 4 is the callable 2½% of September 1967-72.
  We leave callable bonds out; `CRSP_TFZ_consolidated.parquet` has only non-callable
  issues. Adding those that are not flower bonds would bring two bonds into the portfolios
  (that one and the 7½% of August 1988-93), change 74 returns (32 in 1970-72 and 42 in
  1988-92, three of them empty today), and move none by more than 17 bp.

HKM publish returns with four decimals, which alone gives a mean absolute difference of
about 0.25 bp. Their 12 blank months after February 1971 are months in which one of the ten
buckets is empty, and it is empty in our data too. (In February 1971 they have a return for
bucket 4 and we have none, because its only issue is a callable bond; see above.)

## What was wrong before December 2026

1. **Parts of months counted as months.** Daily returns were compounded over whatever days
   an issue had. That covered the month of issue and the month of maturity (3,668 of 125,370
   returns in the bond file), and 163 months with no daily return at all were stored as 0%.
2. **Interest was reinvested** by the compounding, unlike CRSP's return. This moved 7,599
   bond returns by more than 1 bp, and none by more than 44 bp.
3. **Flower bonds were in the portfolios** (575 bond-months, 1970 to 1998).
4. **GSW prices used wrong coupon dates.** The dates were stepped forward from a clipped
   date, so issues that mature at a month-end had coupons one to three days off, and 631
   rows lost a coupon (about $1 per $100). In 1,432 rows quoted before the dated date, a
   coupon that is never paid was counted. The 1,958 prices that moved by more than 10 cents
   were $1.20 from the market price on average, and are now $0.16 from it.
5. **Unmatched issues were called on-the-run** (`run = 0`): 249,920 of the 330,919 rows with
   `run = 0`. They now have `run = -1`. In the same way 1,880 of 2,312 auction rows had
   `run = 0` for securities that were not issued yet.

| | Before | After |
|---|---|---|
| Rows, `ftsfr_treas_bond_returns` | 125,370 | 121,702 |
| Rows, `ftsfr_treas_bond_portfolio_returns` | 6,759 | 6,750 |
| Lowest correlation with HKM | 0.9939 | 0.9998 |
| Mean absolute difference from HKM | 2.89 bp | 0.48 bp |
| Returns equal to HKM at four decimals | 50% | 85% |

Points 1 to 3 changed 1,767 portfolio returns by more than 1 bp (at most 141 bp). The nine
portfolio returns that are gone had only a flower bond or part of a month behind them.

Mean return in percent a year (monthly mean × 12, 1970 to June 2026), and mean absolute
difference from HKM in bp a month (February 1971 to 2012):

| Portfolio | Mean before | Mean after | Difference before | Difference after |
|---|---|---|---|---|
| 1 | 4.56 | 4.78 | 2.47 | 0.27 |
| 2 | 5.07 | 5.07 | 0.82 | 0.61 |
| 3 | 5.30 | 5.30 | 1.10 | 0.61 |
| 4 | 5.32 | 5.41 | 2.40 | 0.49 |
| 5 | 5.32 | 5.63 | 5.57 | 0.48 |
| 6 | 5.75 | 5.81 | 2.46 | 0.39 |
| 7 | 5.95 | 5.99 | 2.43 | 0.61 |
| 8 | 6.11 | 6.09 | 2.03 | 0.55 |
| 9 | 6.10 | 6.20 | 4.79 | 0.37 |
| 10 | 6.07 | 6.10 | 4.78 | 0.44 |

## Known limits

- The data were pulled on 2026-12-22. The CRSP data end in November 2026.
- TreasuryDirect renamed about half of its fields in 2026 and dropped the nominal term, which the
  pipeline now works out itself (`nominal_term` in `src/pull_treasury_auction_stats.py`).
- `load_CRSP_treasury_consolidated(with_runness=True)` (the default) and
  `load_treasury_auction_with_runness()` read files that the pipeline no longer writes. Read
  `crsp_treasury_daily.parquet` and `treasury_auctions.parquet` instead.

## Configuration

The pipeline uses environment variables for configuration. Create a `.env` file based on `.env.example`:

```
WRDS_USERNAME=your_wrds_username
```

## Requirements

- Python 3.12, which uv installs if it is missing
- WRDS account (for CRSP data access)
- Python packages: see `pyproject.toml` and `uv.lock`

## Key Features

- **Replicates the He-Kelly-Manela (2017) maturity-sorted Treasury test portfolios**,
  with automated tests verifying the match against the published data
- On-the-run/off-the-run ("runness") status calculated from TreasuryDirect auction data
- Bonus: GSW model-implied bond prices and yields off the Svensson curve, for uses
  beyond the replication
- Long-format `ftsfr_*` return datasets ready for downstream forecasting tooling

## References

- **He, Kelly, and Manela (2017)** — "Intermediary Asset Pricing: New Evidence from Many Asset Classes," *Journal of Financial Economics*. **Replication target**: this pipeline reconstructs their maturity-sorted U.S. Treasury bond test portfolios (`US_bonds_01`–`US_bonds_10`), which are CRSP Treasury portfolios in 6-month maturity buckets in the tradition of the Fama maturity-sorted bond portfolios.
- **Gürkaynak, Sack, and Wright (2007)** — "The U.S. Treasury Yield Curve: 1961 to the Present," *Journal of Monetary Economics*. Source of the Svensson parameters used for the bonus model-implied pricing columns.
