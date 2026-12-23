"""The auction table keeps its column names after TreasuryDirect's renaming. Made-up auctions."""

import pandas as pd
import pytest

from pull_treasury_auction_stats import FIELDS, SAME_FIELDS, clean, nominal_term, standard_names


def raw(**values):
    names = set(SAME_FIELDS) | {"datedDateDifferentFromIssueDate"}
    names |= {f for v in FIELDS.values() for f in ([v] if isinstance(v, str) else v)}
    return pd.DataFrame([{**dict.fromkeys(names, ""), **values}])


@pytest.mark.parametrize(
    "kind, left, first_sold, term",
    [
        ("Note", "10-Year", "", "10-Year"),
        ("Note", "9-Year 11-Month", "10-Year", "10-Year"),
        ("Bond", "29-Year 6-Month", "30-Year", "30-Year"),
        ("Note", "5-Year 2-Month", "", "5-Year"),
        ("Note", "2-Year", "5-Year", "2-Year"),  # sold as a new 2-year note, with an old CUSIP
        ("Bill", "4-Week", "17-Week", "4-Week"),
        ("CMB", "42-Day", "", ""),
    ],
)
def test_nominal_term(kind, left, first_sold, term):
    df = raw(type=kind, securityTerm=left, originalSecurityTerm=first_sold)
    assert nominal_term(df).tolist() == [term]


def test_names_and_types():
    df = raw(
        issueDate="2026-02-17T00:00:00",
        competitiveAuctionCloseDate="2026-02-10T00:00:00",
        allottedAtHighYieldPercentage="34.72",
        grandTotalParAwarded="1000",
        reopening="Yes",
        securityTerm="3-Year",
        type="Note",
    )
    out = clean(standard_names(df)).iloc[0]
    assert out["auctionDate"] == pd.Timestamp("2026-02-10")
    assert out["allocationPercentage"] == 34.72
    assert out["totalAccepted"] == 1000
    assert bool(out["reopening"]) is True


def test_a_field_that_disappears_is_named():
    with pytest.raises(ValueError, match="grandTotalParAwarded"):
        standard_names(raw().drop(columns="grandTotalParAwarded"))
