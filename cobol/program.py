"""Python implementation of the BOOKFORUM COBOL transaction program.

Run from any directory; files are resolved relative to this script just as
the COBOL program's data paths are resolved from the cobol/ directory.
"""

from pathlib import Path


ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
INPUT = ROOT / "src" / "INPUT.DAT"


def records(path: Path, width: int) -> list[bytes]:
    content = path.read_bytes()
    if len(content) % width:
        raise ValueError(f"{path} does not contain complete {width}-byte records")
    return [content[offset : offset + width] for offset in range(0, len(content), width)]


def main() -> None:
    raw_input = INPUT.read_bytes().rstrip(b"\r\n")
    if not raw_input:
        print("Error: Input file is empty")
        return
    if len(raw_input) < 12:
        raise ValueError("Input record must contain buyer, seller, and book IDs")

    buyer, seller, book = raw_input[:4], raw_input[4:8], raw_input[8:12]
    amount_field = raw_input[12:22].strip() or b"0"
    if not amount_field.isdigit():
        raise ValueError("Input amount must contain digits")
    amount = int(amount_field)
    if amount > 9_999_999_999:
        raise ValueError("Input amount exceeds the COBOL field width")

    account_path = DATA / "ACCOUNTS.DAT"
    book_path = DATA / "BOOKS.DAT"
    transaction_path = DATA / "TRANSACTIONS.DAT"
    accounts = records(account_path, 34)
    books = records(book_path, 28)

    buyer_found = any(record[:4] == buyer for record in accounts)
    seller_found = any(record[:4] == seller for record in accounts)
    matching_books = [record for record in books if record[:4] == book]
    valid_owner = any(record[24:28] == seller for record in matching_books)

    print(" ")
    if not (buyer_found and seller_found and matching_books and valid_owner):
        print("Transaction failed due to validation errors")
        return

    updated_accounts = []
    for record in accounts:
        balance = int(record[24:34])
        if record[:4] == buyer:
            balance -= amount
        if record[:4] == seller:
            balance += amount
        if not 0 <= balance <= 9_999_999_999:
            raise ValueError("Account balance is outside the COBOL PIC 9(10) range")
        updated_accounts.append(record[:24] + f"{balance:010d}".encode("ascii"))
    account_path.write_bytes(b"".join(updated_accounts))

    updated_books = [
        record[:24] + buyer if record[:4] == book else record for record in books
    ]
    book_path.write_bytes(b"".join(updated_books))

    transaction = book + f"{amount:010d}".encode("ascii") + seller + buyer
    with transaction_path.open("ab") as output:
        output.write(transaction)

    print("Transaction completed successfully")


if __name__ == "__main__":
    main()
