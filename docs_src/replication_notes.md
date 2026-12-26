# Replication notes: CRSP Treasury returns

The method in detail, comparisons with the papers, and limits of the data. For how to get the data, see the [README](../README.md).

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

## Comparison with the published portfolios

Our ten portfolios against `US_bonds_01` to `US_bonds_10`, which He, Kelly, and Manela post, February 1971 to December
2012, 4,909 returns in all:

| | |
|---|---|
| Lowest correlation of a portfolio | 0.9998 |
| Mean absolute difference | 0.48 basis points a month |
| Largest difference | 25 basis points |
| Returns equal at the four decimals that they publish | 85% |

`src/test_hkm_replication.py` repeats this comparison in every build.

## Known limits

- The data were pulled on 2026-12-22. The CRSP data end in November 2026.
- TreasuryDirect renamed about half of its fields in 2026 and dropped the nominal term, which the
  pipeline now works out itself (`nominal_term` in `src/pull_treasury_auction_stats.py`).
- `load_CRSP_treasury_consolidated(with_runness=True)` (the default) and
  `load_treasury_auction_with_runness()` read files that the pipeline no longer writes. Read
  `crsp_treasury_daily.parquet` and `treasury_auctions.parquet` instead.
