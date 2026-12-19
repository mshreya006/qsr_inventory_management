
import csv
import logging
from collections import defaultdict
from contextlib import redirect_stdout
import os

# LOGGING CONFIGURATION
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)

logger = logging.getLogger(__name__)


# PARENT CLASS
class Inventory:

    def __init__(self, item, initial_stock):
        self.item = item
        self.initial_stock = initial_stock
        self.transactions = []

    def calculate_expected_stock(self):
        stock = self.initial_stock

        for t in self.transactions:
            if t["type"] == "IN":
                stock += t["quantity"]

            elif t["type"] == "OUT":
                stock -= t["quantity"]

            else:
                print("Invalid")

        return stock


# CHILD CLASS
class QSR(Inventory):

    def add_transaction(self, transaction_id, transaction_type,
                        quantity, reason="Normal"):

        transaction_type = transaction_type.upper()

        if transaction_type not in ["IN", "OUT"]:
            raise ValueError(
                f"Invalid transaction type: {transaction_type}"
            )

        self.transactions.append({
            "id": transaction_id,
            "type": transaction_type,
            "quantity": quantity,
            "reason": reason
        })

    def detect_duplicates(self):
        seen = []
        duplicates = []

        for t in self.transactions:
            if t["id"] in seen:
                if t["id"] not in [d["id"] for d in duplicates]:
                    duplicates.append({
                        "id": t["id"],
                        "type": t["type"]
                    })
            else:
                seen.append(t["id"])
            if len(duplicates) != 0:
                print("Duplicates detected")

        return duplicates

    def detect_missing_transactions(self, expected_transactions):

        recorded_ids = [t["id"] for t in self.transactions]
        missing = []

        for t in expected_transactions:
            if t["id"] not in recorded_ids:
                missing.append(t)

        return missing

    
    def detect_unusual_consumption(self):

        outgoing = [
            t["quantity"] for t in self.transactions
            if t["type"] == "OUT"
        ]

        if len(outgoing) < 2:
            return []

        average = sum(outgoing) / len(outgoing)

        variance = sum(
            (quantity - average) ** 2 for quantity in outgoing
        ) / len(outgoing)

        standard_deviation = variance ** 0.5

        k = 1.5
        threshold = average + (k * standard_deviation)

        unusual = []

        for t in self.transactions:
            if (t["type"] == "OUT"
                    and t["quantity"] > threshold):
                unusual.append(t)

        return unusual


    def generate_report(self, physical_stock, stock_details,
                        expected_transactions=None):

        if expected_transactions is None:
            expected_transactions = []

        expected = self.calculate_expected_stock()
        mismatch = expected - physical_stock

        duplicates = self.detect_duplicates()

        missing = self.detect_missing_transactions(
            expected_transactions
        )

        unusual = self.detect_unusual_consumption()

        print("\n========== INVENTORY REPORT ==========")
        print("Item:", self.item)
        print("Opening Stock:", self.initial_stock)
        print("Expected Stock:", expected)
        print("Physical Stock:", physical_stock)
        print("Mismatch:", abs(mismatch))

        if mismatch == 0:
            print("\nStatus: STOCK MATCHED")

        elif mismatch > 0:
            print("\nStatus: STOCK SHORTAGE")

        else:
            print("\nStatus: STOCK SURPLUS")

        if missing:
            print("\nMissing Transactions:")

            for t in missing:
                print(t["id"], "-", t["type"])

        if duplicates:
            print("\nDuplicate Transactions:")

            for t in duplicates:
                print(t["id"], "-", t["type"])

        reasons = []

        if mismatch > 0:

            if stock_details["actual_usage"] > stock_details["standard_usage"]:
                reasons.append("Recipe portion variation")

            if stock_details["complimentary_unrecorded"] > 0:
                reasons.append("Unrecorded complimentary orders")

            if stock_details["cancelled_prepared"] > 0:
                reasons.append("Cancelled orders after preparation")

            if stock_details["spill_quantity"] > 0:
                reasons.append("Spillage or leakage")

            if stock_details["misplaced_stock"] > 0:
                reasons.append("Misplaced stock during storage")

            if stock_details["combo_difference"] > 0:
                reasons.append("Combo meal miscalculation")

            if stock_details["unit_error"]:
                reasons.append("Unit conversion error")

            if stock_details["received_quantity"] < stock_details["invoiced_quantity"]:
                reasons.append("Short supplier delivery")

            for t in missing:
                if t["type"] == "OUT":
                    reasons.append("Missing outgoing transaction")

            for t in duplicates:
                if t["type"] == "IN":
                    reasons.append("Duplicate incoming transaction")

        elif mismatch < 0:

            if stock_details["unrecorded_incoming"] > 0:
                reasons.append("Unrecorded supplier delivery")

            if stock_details["unrecorded_return"] > 0:
                reasons.append("Unrecorded stock return")

            if stock_details["initial_stock_error"]:
                reasons.append("Incorrect opening stock record")

            for t in missing:
                if t["type"] == "IN":
                    reasons.append("Missing incoming transaction")

            for t in duplicates:
                if t["type"] == "OUT":
                    reasons.append("Duplicate outgoing transaction")

        if mismatch != 0:
            print("\nPossible Reasons:")

            if reasons:
                for reason in dict.fromkeys(reasons):
                    print("-", reason)
            else:
                print("- No specific reason identified")

        if unusual:
            print("\nUnusual Consumption:")

            for t in unusual:
                print(
                    "Transaction:", t["id"],
                    "| Quantity:", t["quantity"]
                )
                logger.warning(
                    "Unusual consumption detected for %s: "
                    "transaction %s, quantity %s",
                    self.item, t["id"], t["quantity"]
                )

        if mismatch != 0:

            print("\nRecommended Actions:")
            print("- Recount the physical inventory.")

            if mismatch > 0:
                print("- Verify stock usage, wastage and supplier deliveries.")
                print("- Check missing outgoing and duplicate incoming records.")

            else:
                print("- Verify unrecorded deliveries and stock returns.")
                print("- Check missing incoming and duplicate outgoing records.")

            print("- Review transaction records and correct them after verification.")

        else:
            print("\nAction: No inventory correction required.")


def parse_quantity(value):
    value = value.strip().upper()

    if value == "TRUE":
        return 1
    elif value == "FALSE":
        return 0
    elif value == "":
        return 0
    else:
        return int(value)


def make_stock_details(row):

    return {
        "actual_usage": parse_quantity(row["actual_usage"]),
        "standard_usage": parse_quantity(row["standard_usage"]),
        "complimentary_unrecorded": parse_quantity(row["complimentary_unrecorded"]),
        "cancelled_prepared": parse_quantity(row["cancelled_prepared"]),
        "spill_quantity": parse_quantity(row["spill_quantity"]),
        "misplaced_stock": parse_quantity(row["misplaced_stock"]),
        "combo_difference": parse_quantity(row["combo_difference"]),
        "unit_error": row["unit_error"].strip().lower() == "true",
        "received_quantity": parse_quantity(row["received_quantity"]),
        "invoiced_quantity": parse_quantity(row["invoiced_quantity"]),
        "unrecorded_incoming": parse_quantity(row["unrecorded_incoming"]),
        "unrecorded_return": parse_quantity(row["unrecorded_return"]),
        "initial_stock_error": row["initial_stock_error"].strip().lower() == "true"
    }

def process_inventory(csv_file, report_file):

    inventory = defaultdict(lambda: {
        "qsr": None,
        "physical_stock": None,
        "expected_transactions": [],
        "stock_details": None
    })

    logger.info("Reading CSV file: %s", csv_file)

    with open(csv_file, "r", newline="", encoding="utf-8-sig") as file:

        reader = csv.reader(file)

        headers = next(reader, None)

        if not headers:
            raise ValueError("CSV file is empty or has no headers.")

        headers = [name.strip().lower() for name in headers]

        if any(not name for name in headers):
            raise ValueError("CSV contains an empty column header.")

        if len(headers) != len(set(headers)):
            raise ValueError("CSV contains duplicate column headers.")

        required_columns = [
            "item", "opening_stock", "physical_stock",
            "record_type", "transaction_id", "transaction_type",
            "quantity", "reason", "actual_usage", "standard_usage",
            "complimentary_unrecorded", "cancelled_prepared",
            "spill_quantity", "misplaced_stock", "combo_difference",
            "unit_error", "received_quantity", "invoiced_quantity",
            "unrecorded_incoming", "unrecorded_return",
            "initial_stock_error"
        ]

        missing_columns = [
            col for col in required_columns if col not in headers
        ]

        if missing_columns:
            raise ValueError(
                f"Missing CSV columns in header: {missing_columns}"
            )

        for row in reader:

            # Ignore completely empty lines in the CSV.
            if not row or all(value.strip() == "" for value in row):
                continue
            physical_line = reader.line_num
            if len(row) < len(headers):
                missing_fields = headers[len(row):]
                raise ValueError(
                    f"CSV line {physical_line} has {len(row)} values, "
                    f"but the header has {len(headers)} columns. "
                    f"Missing columns: {missing_fields}. "
                    "Check for a missing delimiter or an incomplete row."
                )

            if len(row) > len(headers):
                extra_values = row[len(headers):]
                raise ValueError(
                    f"CSV line {physical_line} has {len(row)} values, "
                    f"but the header has {len(headers)} columns. "
                    f"Extra values: {extra_values}. "
                    "Check for an extra comma or an unquoted comma in a field."
                )

            row = dict(zip(headers, row))

            try:
                item = row["item"].strip()

                if not item:
                    raise ValueError("Item name cannot be empty.")

                data = inventory[item]

                if data["qsr"] is None:

                    data["qsr"] = QSR(
                        item,
                        int(row["opening_stock"])
                    )

                    data["physical_stock"] = int(row["physical_stock"])
                    data["stock_details"] = make_stock_details(row)

                record_type = row["record_type"].strip().upper()

                if record_type == "TRANSACTION":

                    data["qsr"].add_transaction(
                        row["transaction_id"].strip(),
                        row["transaction_type"].strip(),
                        int(row["quantity"]),
                        row["reason"].strip()
                    )

                elif record_type == "EXPECTED":

                    transaction_type = row["transaction_type"].strip().upper()

                    if transaction_type not in ["IN", "OUT"]:
                        raise ValueError("Invalid expected transaction type.")

                    data["expected_transactions"].append({
                        "id": row["transaction_id"].strip(),
                        "type": transaction_type
                    })

                else:
                    raise ValueError(
                        f"Invalid record type: {record_type}"
                    )

            except (ValueError, KeyError, TypeError) as e:
                raise ValueError(
                    f"Invalid data on CSV line {physical_line}: {e}"
                ) from e

    if not inventory:
        raise ValueError("CSV file contains no inventory records.")

    logger.info("Processing inventory transactions...")
    logger.info("Analyzing stock discrepancies...")

    with open(report_file, "w", encoding="utf-8") as file:

        with redirect_stdout(file):

            print("DAILY INVENTORY MONITORING REPORT")
            print("======================================")

            for item, data in inventory.items():

                data["qsr"].generate_report(
                    data["physical_stock"],
                    data["stock_details"],
                    data["expected_transactions"]
                )

    logger.info("Report generated successfully.")
    logger.info("Output file: %s", report_file)


if __name__ == "__main__":

    input_file = os.getenv("INPUT_FILE", "daily_inventory.csv")
    output_file = os.getenv("OUTPUT_FILE", "inventory_report.txt")

    try:
        process_inventory(input_file, output_file)

    except FileNotFoundError:
        logger.error("CSV input file not found: %s", input_file)

    except PermissionError:
        logger.error("Permission denied. Check file access.")

    except csv.Error as e:
        logger.error("Invalid CSV format: %s", e)

    except ValueError as e:
        logger.error("Invalid input data: %s", e)

    except OSError as e:
        logger.error("File operation failed: %s", e)

    except Exception:
        logger.exception("Unexpected error occurred.")