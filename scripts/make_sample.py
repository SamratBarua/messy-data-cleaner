"""Generate the fictional messy sample file in sample_data/.

Every name, email and phone number is invented (555 numbers, example.com /
example.org mail domains). Run: python scripts/make_sample.py
"""
import csv
import random
from pathlib import Path

random.seed(42)
FIRST = ["Maya", "Leo", "Priya", "Daniel", "Aisha", "Tom", "Grace", "Omar", "Lena", "Victor",
         "Nora", "Ravi", "Chloe", "Marcus", "Ines", "Hugo", "Zara", "Eli", "Sofia", "Kai"]
LAST = ["Patel", "O'Neil", "Garcia", "Smith-Jones", "Nguyen", "Kim", "Okafor", "Rossi",
        "Brown", "Haddad", "Larsen", "Diaz", "Chen", "Walker", "Moreau"]
TYPES = ["Pothole", "Streetlight Out", "Missed Trash Pickup", "Graffiti", "Park Maintenance", "Noise Complaint"]
STATES = [("PA", ["PA", "pa", "Pennsylvania", "penn", "PA.", " Pa "]),
          ("NJ", ["NJ", "New Jersey", "nj"]), ("DE", ["DE", "Delaware"]), ("NY", ["NY", "new york"])]
ZIPS = {"PA": ["17011", "17101", "19103"], "NJ": ["08608", "07102"], "DE": ["19901"], "NY": ["10001"]}
STATUS = ["open", "Open", "NEW", "in progress", "WIP", "assigned", "closed", "Done", "resolved", "canceled"]
DATE_STYLES = ["%Y-%m-%d", "%m/%d/%Y", "%m/%d/%y", "%b %d, %Y", "%d-%b-%Y"]


def messy_name(first, last):
    r = random.random()
    if r < 0.15:
        return f"{last.upper()}, {first.lower()}"
    if r < 0.3:
        return f"  {first.lower()}   {last.lower()} "
    return f"{first} {last}"


def messy_phone():
    a, b = random.randint(200, 989), random.randint(0, 99)
    d = f"{a}55501{b:02d}"
    return random.choice([f"({d[:3]}) {d[3:6]}-{d[6:]}", f"{d[:3]}.{d[3:6]}.{d[6:]}", d, f"+1 {d[:3]}-{d[3:6]}-{d[6:]}", ""])


def main():
    from datetime import date, timedelta
    rows = []
    for i in range(1, 61):
        first, last = random.choice(FIRST), random.choice(LAST)
        code, variants = random.choice(STATES)
        day = date(2026, 1, 1) + timedelta(days=random.randint(0, 300))
        email = f"{first}.{last}".lower().replace("'", "") + random.choice(["@example.com", "@example.org"])
        if random.random() < 0.2:
            email = email.upper()
        cost = random.choice(["", f"${random.randint(50, 900)}.00", f"{random.randint(50, 900)}", f"${random.randint(1, 3)},{random.randint(100, 999)}.50"])
        zip_code = random.choice(ZIPS[code])
        rows.append({
            "Request ID": f"SR-{1000 + i}" if random.random() > 0.1 else f"sr-{1000 + i}",
            "Requester Name": messy_name(first, last),
            "Email": email,
            "Phone": messy_phone(),
            "Request Type": random.choice(TYPES) + random.choice(["", " ", "  "]),
            "Date Opened": day.strftime(random.choice(DATE_STYLES)),
            "State": random.choice(variants),
            "ZIP": zip_code.lstrip("0") if random.random() < 0.3 else zip_code,
            "Status": random.choice(STATUS),
            "Est Cost": cost,
        })
    # Planted problems a reviewer should catch.
    rows[3]["Email"] = "leo.kim(at)example.com"
    rows[7]["Email"] = "no-email-given"
    rows[9]["Phone"] = "555-01"
    rows[12]["Date Opened"] = "13/45/2026"
    rows[15]["State"] = "Atlantis"
    rows[18]["Status"] = "pending vendor"
    rows[21]["Requester Name"] = "N/A"
    rows[24]["Email"] = "grace.walker@example.con"
    rows[27]["ZIP"] = "1910"
    rows[30]["Est Cost"] = "about 200"
    # Exact duplicates (an import run twice) and a later update of the same request.
    rows.append(dict(rows[5]))
    rows.append(dict(rows[11]))
    update = dict(rows[2]); update["Status"] = "closed"; update["Date Opened"] = "2026-12-01"
    rows.append(update)
    random.shuffle(rows)

    out = Path(__file__).resolve().parent.parent / "sample_data" / "service_requests_raw.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"Wrote {len(rows)} rows to {out}")


if __name__ == "__main__":
    main()
