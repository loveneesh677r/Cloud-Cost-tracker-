import csv
import random
from datetime import date, timedelta

services = ["aws", "gcp", "azure", "databricks", "snowflake"]
ranges = {
    "aws": (40, 80),
    "gcp": (20, 45),
    "azure": (18, 40),
    "databricks": (70, 120),
    "snowflake": (55, 100),
}

start = date(2025, 1, 1)
end = date(2025, 12, 31)

with open("cloud_cost_1_year.csv", "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["service", "date", "amount", "currency"])

    d = start
    while d <= end:
        service = random.choice(services)
        low, high = ranges[service]
        amount = round(random.uniform(low, high), 2)
        writer.writerow([service, d.isoformat(), amount, "USD"])
        d += timedelta(days=1)

print("✅ cloud_cost_1_year.csv generated")
