"""Input validation for vote data."""


def _bad_count(value) -> bool:
    return isinstance(value, bool) or not isinstance(value, int)


def validate_csv_data(data_dict):
    """
    Validate vote data before processing.

    Args:
        data_dict: Dictionary with party names as keys, vote counts as values.

    Returns:
        tuple: (is_valid, error_message)
    """
    if not data_dict:
        return False, "No data provided"

    for party, votes in data_dict.items():
        if _bad_count(votes) or votes < 0:
            return False, (
                f"Invalid vote count for {party}: must be a non-negative integer"
            )

    if sum(data_dict.values()) == 0:
        return False, "Total votes cannot be zero"

    return True, "Data is valid"


def validate_seats_allocation(total_seats, num_parties):
    """
    Validate seat allocation parameters.

    `num_parties` is the number of parties that must receive a seat
    (parties with at least one vote), not a count that includes zero-vote rows.

    Args:
        total_seats: Total seats to allocate.
        num_parties: Number of parties with votes.

    Returns:
        tuple: (is_valid, error_message)
    """
    if _bad_count(total_seats) or total_seats <= 0:
        return False, "Total seats must be a positive integer."

    if _bad_count(num_parties) or num_parties < 1:
        return False, "At least one party with votes is required."

    if total_seats < num_parties:
        return False, f"Need at least {num_parties} seats for {num_parties} parties"

    if total_seats > 1000:
        return False, "Seat allocation exceeds safe limits"

    return True, "Parameters valid"
