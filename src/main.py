import argparse
import json
import os
import sys

from src.apportionment import huntington_hill, read_shares_from_csv
from src.crypto import decrypt_data, encrypt_data, generate_key


def _write_private(path: str, data: bytes) -> None:
    """Write bytes that are owner-readable and owner-writable only."""
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        view = memoryview(data)
        while view:
            written = os.write(fd, view)
            if written == 0:
                raise OSError(f"Could not write {path}")
            view = view[written:]
    finally:
        os.close(fd)
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Secure Parliamentary Seat Apportionment")
    parser.add_argument("csv_file", help="Path to CSV with vote totals (columns: Group,Votes)")
    parser.add_argument("--seats", type=int, required=True, help="Total seats to allocate")
    parser.add_argument("--output", default="results.json", help="Base name for output files")
    args = parser.parse_args(argv)

    try:
        votes = read_shares_from_csv(args.csv_file)
        key = generate_key()
        # Round-trip the votes in memory so the encrypt/decrypt path is exercised.
        # The encrypted votes are not saved; see docs/HOW_IT_WORKS.md.
        votes_bytes = json.dumps(votes).encode("utf-8")
        decrypted_votes = json.loads(
            decrypt_data(encrypt_data(votes_bytes, key), key).decode("utf-8")
        )
        results = huntington_hill(decrypted_votes, args.seats)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print("Apportionment Results:")
    print(results)

    try:
        encrypted_results = encrypt_data(json.dumps(results).encode("utf-8"), key)
        out_path = f"{args.output}.enc"
        with open(out_path, "wb") as handle:
            handle.write(encrypted_results)
        _write_private("key.bin", key)
    except OSError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(f"Encrypted results saved to {out_path}")
    print("Key saved to key.bin (keep secure!)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
