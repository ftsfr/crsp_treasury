# Changelog

## December 2026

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
