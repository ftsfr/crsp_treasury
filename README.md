# CRSP Treasury

Monthly returns of US Treasury notes and bonds, and of ten portfolios sorted on maturity, from January 1970 to November 2026.

**Replication.** It replicates the ten Treasury portfolios of He, Kelly, and Manela (2017), each with a correlation above 0.9997 with the published series (see the [replication notes](docs_src/replication_notes.md#comparison-with-the-published-portfolios)).

## What you get

| File in `_data/` | Content |
|---|---|
| `ftsfr_treas_bond_portfolio_returns.parquet` | Ten portfolios in 6-month maturity steps, from 0 to 5 years |
| `ftsfr_treas_bond_returns.parquet` | One series per bond |
| `crsp_treasury_daily.parquet` | Daily quotes, with [on-the-run status and model prices](docs_src/crsp_treasury_daily.md) |
| `treasury_auctions.parquet` | [Treasury auction results](docs_src/treasury_auctions.md) since 1979 |

The two `ftsfr_` files have the columns `unique_id`, `ds` (date) and `y` (return, as a decimal).

## Quickstart

You need [uv](https://docs.astral.sh/uv/getting-started/installation/) and a WRDS account with CRSP Treasury data. Keep your WRDS password in `~/.pgpass`.

```bash
git clone https://github.com/ftsfr/crsp_treasury.git
cd crsp_treasury
cp .env.example .env
```

Set `WRDS_USERNAME` in `.env`, then pull the data and build everything:

```bash
uv run doit
```

The files are written to `_data/`, and a site with charts and documentation to `docs/index.html`.

### Check that your data match ours

To match the data used on the current version of the FTSFR website, run:

```bash
uv run chartbook lock --check
```

It compares your files with the hashes in `chartbook.lock`. They match if every line has a ✓: `exact match`, or
`rows match through <date>` if your pull has newer rows. A ✗ names the dates that differ, for example because the source
has revised its data.

## Before you use the data

- **Only notes and bonds are included.** There are no bills, TIPS or callable bonds. Flower bonds are left out of the portfolios but kept in the bond file.
- **An issue has no return in the month of issue or the month of maturity,** because it has no price at both ends.
- **On-the-run status is `run = -1` where it is unknown.**

## Method

The portfolios replicate the ten Treasury portfolios of He, Kelly, and Manela (2017), which are CRSP's Fama maturity portfolios. The return is the change in price plus accrued and paid interest, and the bonds have equal weights.

## Data sources

- **CRSP Treasury (WRDS):** prices, yields and bond characteristics
- **TreasuryDirect:** auction results
- **Federal Reserve:** yield curve parameters of Gürkaynak, Sack, and Wright, for the model prices
- **[Asaf Manela's website](https://asaf.manela.org/papers/hkm/intermediarycapitalrisk/):** the published portfolios, used as a check

## References

- He, Z., B. Kelly, and A. Manela (2017). "Intermediary Asset Pricing: New Evidence from Many Asset Classes." *Journal of Financial Economics* 126(1), 1-35.
- Gürkaynak, R., B. Sack, and J. Wright (2007). "The U.S. Treasury Yield Curve: 1961 to the Present." *Journal of Monetary Economics* 54(8), 2291-2304.

## More

- [Replication notes](docs_src/replication_notes.md): the method in detail, comparisons with the papers, and limits of the data
- [Changelog](CHANGELOG.md): changes to the data
