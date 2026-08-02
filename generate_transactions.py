"""
Synthetic corporate spend transaction generator.

Generates realistic-looking corporate card transactions for a fictional
~40-person startup, including a handful of deliberately injected anomalies
(duplicate charges, spend spikes, off-hours transactions) so the downstream
anomaly detection logic has real signal to find.

Run:
    python generate_transactions.py

Output:
    transactions.csv
"""

import random
from datetime import datetime, timedelta
import pandas as pd

random.seed(42)

# ---------------------------------------------------------------------------
# Reference data: vendors mapped to realistic categories + typical spend range
# ---------------------------------------------------------------------------
VENDORS = {
    # (vendor_name): (category, low_amount, high_amount)
    "AWS": ("Software & Infrastructure", 200, 4500),
    "Notion Labs": ("Software & Infrastructure", 8, 400),
    "Figma": ("Software & Infrastructure", 12, 300),
    "Slack": ("Software & Infrastructure", 50, 900),
    "Zoom": ("Software & Infrastructure", 15, 250),
    "GitHub": ("Software & Infrastructure", 4, 210),
    "Datadog": ("Software & Infrastructure", 100, 2000),
    "United Airlines": ("Travel", 150, 1200),
    "Delta Air Lines": ("Travel", 150, 1300),
    "Marriott": ("Travel", 120, 800),
    "Airbnb": ("Travel", 80, 650),
    "Uber": ("Travel", 8, 90),
    "Lyft": ("Travel", 8, 85),
    "Sweetgreen": ("Meals & Entertainment", 10, 45),
    "Chipotle": ("Meals & Entertainment", 8, 40),
    "DoorDash": ("Meals & Entertainment", 15, 120),
    "Local Bistro": ("Meals & Entertainment", 40, 400),
    "Starbucks": ("Meals & Entertainment", 4, 25),
    "Staples": ("Office Supplies", 10, 300),
    "Amazon Business": ("Office Supplies", 10, 600),
    "WeWork": ("Office & Facilities", 300, 3500),
    "Verizon": ("Office & Facilities", 60, 500),
    "LinkedIn Ads": ("Marketing", 100, 3000),
    "Google Ads": ("Marketing", 100, 5000),
    "Meta Ads": ("Marketing", 100, 4500),
    "Mailchimp": ("Marketing", 20, 600),
}

EMPLOYEES = [
    ("E001", "Engineering"), ("E002", "Engineering"), ("E003", "Engineering"),
    ("E004", "Sales"), ("E005", "Sales"), ("E006", "Marketing"),
    ("E007", "Marketing"), ("E008", "Finance"), ("E009", "Operations"),
    ("E010", "Executive"), ("E011", "Engineering"), ("E012", "Sales"),
    ("E013", "People/HR"), ("E014", "Engineering"), ("E015", "Operations"),
]

START_DATE = datetime(2026, 1, 1)
END_DATE = datetime(2026, 6, 30)
N_NORMAL_TRANSACTIONS = 1800


def random_date(start, end):
    delta = end - start
    random_seconds = random.randint(0, int(delta.total_seconds()))
    return start + timedelta(seconds=random_seconds)


def make_transaction(txn_id, forced_vendor=None, forced_date=None,
                      forced_amount=None, forced_employee=None, note=""):
    vendor = forced_vendor or random.choice(list(VENDORS.keys()))
    category, low, high = VENDORS[vendor]
    amount = forced_amount if forced_amount is not None else round(random.uniform(low, high), 2)
    date = forced_date or random_date(START_DATE, END_DATE)
    employee_id, dept = forced_employee or random.choice(EMPLOYEES)

    return {
        "transaction_id": f"T{txn_id:05d}",
        "date": date.strftime("%Y-%m-%d %H:%M:%S"),
        "employee_id": employee_id,
        "department": dept,
        "vendor": vendor,
        "category": category,
        "amount": amount,
        "note": note,
    }


def generate_dataset():
    rows = []
    txn_id = 1

    # 1. Normal, realistic day-to-day transactions
    for _ in range(N_NORMAL_TRANSACTIONS):
        rows.append(make_transaction(txn_id))
        txn_id += 1

    # 2. Injected anomaly: duplicate charges (same vendor/employee/amount,
    #    minutes apart) -- classic "accidentally charged twice" pattern
    for _ in range(6):
        vendor = random.choice(list(VENDORS.keys()))
        employee = random.choice(EMPLOYEES)
        base_date = random_date(START_DATE, END_DATE)
        category, low, high = VENDORS[vendor]
        amount = round(random.uniform(low, high), 2)

        rows.append(make_transaction(txn_id, forced_vendor=vendor, forced_date=base_date,
                                      forced_amount=amount, forced_employee=employee,
                                      note="duplicate_pair"))
        txn_id += 1
        rows.append(make_transaction(
            txn_id, forced_vendor=vendor,
            forced_date=base_date + timedelta(minutes=random.randint(2, 15)),
            forced_amount=amount, forced_employee=employee,
            note="duplicate_pair"
        ))
        txn_id += 1

    # 3. Injected anomaly: spend spikes (amount far outside normal vendor range)
    for _ in range(8):
        vendor = random.choice(list(VENDORS.keys()))
        category, low, high = VENDORS[vendor]
        spike_amount = round(high * random.uniform(3, 6), 2)
        rows.append(make_transaction(txn_id, forced_vendor=vendor,
                                      forced_amount=spike_amount,
                                      note="spend_spike"))
        txn_id += 1

    # 4. Injected anomaly: off-hours / weekend transactions (potential misuse flag)
    for _ in range(7):
        vendor = random.choice(list(VENDORS.keys()))
        random_day = random_date(START_DATE, END_DATE)
        odd_hour = random_day.replace(hour=random.choice([1, 2, 3, 4]),
                                       minute=random.randint(0, 59))
        rows.append(make_transaction(txn_id, forced_vendor=vendor,
                                      forced_date=odd_hour,
                                      note="off_hours"))
        txn_id += 1

    df = pd.DataFrame(rows)
    df = df.sort_values("date").reset_index(drop=True)
    return df


if __name__ == "__main__":
    df = generate_dataset()
    df.to_csv("transactions.csv", index=False)
    print(f"Generated {len(df)} transactions -> transactions.csv")
    print(f"  Normal:      {N_NORMAL_TRANSACTIONS}")
    print(f"  Anomalies:   {len(df) - N_NORMAL_TRANSACTIONS} (labeled in 'note' column for your own validation later)")
    print("\nPreview:")
    print(df.head(10).to_string(index=False))
