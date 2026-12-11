"""The CSV reader must not drop rows that would change the seat totals."""
import pytest

from src.apportionment import parse_shares, read_shares_from_csv


def test_headerless_csv_keeps_every_row(tmp_path):
    path = tmp_path / "votes.csv"
    path.write_text("Party_A,100\nParty_B,200\n", encoding="utf-8")
    assert read_shares_from_csv(str(path)) == {"Party_A": 100, "Party_B": 200}


def test_strips_whitespace_and_accepts_crlf_and_utf8(tmp_path):
    path = tmp_path / "votes.csv"
    path.write_bytes("Group,Votes\r\n  Café , 10 \r\nB,2\r\n".encode("utf-8"))
    assert read_shares_from_csv(str(path)) == {"Café": 10, "B": 2}


@pytest.mark.parametrize(
    "text,match",
    [
        ("Group,Votes\nA,1\nA,2\n", "appears twice"),
        ("Group,Votes\nA,1\nB,nope\nC,3\n", "whole number"),
        ("Group,Votes\nA,1,note\n", 'expected "Group,Votes"'),
        ("Group,Votes\n", "No data rows"),
        ("Group,Votes\n,5\n", "group name is empty"),
        ("Group,Votes\nA,-3\n", "whole number"),
        ("A,1\nB,two\n", "whole number"),
    ],
)
def test_malformed_csv_is_rejected(text, match):
    with pytest.raises(ValueError, match=match):
        parse_shares(text)


def test_quoted_commas_stay_in_the_name():
    assert parse_shares('Group,Votes\n"A, B",4\nC,1\n') == {"A, B": 4, "C": 1}
