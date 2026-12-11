"""Huntington-Hill apportionment and CSV parsing."""

import csv
import heapq
import io
import re
from fractions import Fraction

# ASCII digits only. str.isdigit() is True for characters such as "²".
_DIGITS = re.compile(r"[0-9]+")


def huntington_hill(shares: dict[str, int], total_seats: int) -> dict[str, int]:
    """
    Allocate `total_seats` by the Huntington-Hill method.

    Every group with at least one vote starts with one seat. Each remaining
    seat goes to the group with the highest priority

        votes / sqrt(n * (n + 1))

    where `n` is the number of seats that group holds. Comparisons use the
    squared form votes² / (n * (n + 1)), which ranks groups the same way and
    does not round. An exact tie goes to the name that sorts first.

    Raises:
        ValueError: seats are not a positive integer, a vote count is not a
            non-negative integer, nobody has any votes, or there are fewer
            seats than groups that must receive one.
    """
    if isinstance(total_seats, bool) or not isinstance(total_seats, int) or total_seats <= 0:
        raise ValueError("Total seats must be a positive integer.")
    if not shares:
        return {}

    for group, share in shares.items():
        if isinstance(share, bool) or not isinstance(share, int) or share < 0:
            raise ValueError(
                f"Invalid vote count for {group}: must be a non-negative integer."
            )

    eligible = [(group, share) for group, share in shares.items() if share > 0]
    if not eligible:
        raise ValueError("No groups with votes to receive seats.")
    if len(eligible) > total_seats:
        raise ValueError(
            f"Need at least {len(eligible)} seats: every group with votes gets one."
        )

    allocations = {group: 0 for group in shares}
    pq: list[tuple[Fraction, str]] = []
    for group, share in eligible:
        allocations[group] = 1
        # Priority of the next seat. Negated because heapq is a min-heap.
        heapq.heappush(pq, (-Fraction(share * share, 2), group))

    remaining = total_seats - len(eligible)
    while remaining > 0:
        _, group = heapq.heappop(pq)
        allocations[group] += 1
        held = allocations[group]
        share = shares[group]
        heapq.heappush(pq, (-Fraction(share * share, held * (held + 1)), group))
        remaining -= 1

    return allocations


def parse_shares(text: str) -> dict[str, int]:
    """
    Parse a Group,Votes table.

    A header row is skipped only when the first non-empty row's second column
    is not a whole number. Blank lines are ignored. Any other malformed row,
    empty name, or repeated name is an error: dropping it would change the
    seat totals without warning.
    """
    if text.startswith("\ufeff"):
        text = text[1:]

    shares: dict[str, int] = {}
    seen_record = False
    for line_no, row in enumerate(csv.reader(io.StringIO(text)), start=1):
        if not row or all(not cell.strip() for cell in row):
            continue
        if len(row) != 2:
            raise ValueError(f'Line {line_no}: expected "Group,Votes".')
        name = row[0].strip()
        raw = row[1].strip()
        if not seen_record and not _DIGITS.fullmatch(raw):
            seen_record = True
            continue
        seen_record = True
        if not name:
            raise ValueError(f"Line {line_no}: group name is empty.")
        if "\n" in name or "\r" in name:
            raise ValueError(f"Line {line_no}: group name cannot contain a line break.")
        if not _DIGITS.fullmatch(raw):
            raise ValueError(
                f"Line {line_no}: votes must be a whole number of 0 or more."
            )
        if name in shares:
            raise ValueError(f'Line {line_no}: "{name}" appears twice.')
        shares[name] = int(raw)

    if not shares:
        raise ValueError("No data rows found.")
    return shares


def read_shares_from_csv(file_path: str) -> dict[str, int]:
    """Read a UTF-8 Group,Votes file. See parse_shares()."""
    try:
        with open(file_path, "r", encoding="utf-8-sig", newline="") as handle:
            text = handle.read()
    except UnicodeDecodeError as exc:
        raise ValueError("CSV must be UTF-8.") from exc
    return parse_shares(text)
