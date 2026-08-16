import os
import csv
import time
import statistics
from dotenv import load_dotenv
from neo4j import GraphDatabase

load_dotenv()

URI = os.getenv("COGNODB_URI")
USERNAME = os.getenv("COGNODB_USERNAME")
PASSWORD = os.getenv("COGNODB_PASSWORD")

WARMUP_RUNS = 10
MEASURED_RUNS = 100

OUTPUT_FILE = "cognodb_aggregation_results.csv"


def percentile(values, p):
    values = sorted(values)
    index = (len(values) - 1) * p / 100
    return values[int(index)]


query = """
MATCH (a:Author)-[:COLLABORATED_WITH]-(b:Author)
RETURN a.id AS author_id, count(DISTINCT b) AS collaborators
ORDER BY collaborators DESC
"""


driver = GraphDatabase.driver(
    URI,
    auth=(USERNAME, PASSWORD)
)

try:

    driver.verify_connectivity()

    with driver.session() as session:

        print("Connected to CognoDB successfully!")

        print("Warm-up...")

        for _ in range(WARMUP_RUNS):

            result = session.run(query)
            result.consume()

        print("Warm-up completed.")

        latencies = []

        print("Running aggregation benchmark...")

        for i in range(MEASURED_RUNS):

            start = time.perf_counter()

            result = session.run(query)
            records = list(result)

            elapsed = (
                time.perf_counter() - start
            ) * 1000

            latencies.append(elapsed)

        average = statistics.mean(latencies)

        p50 = percentile(latencies, 50)
        p95 = percentile(latencies, 95)

        minimum = min(latencies)
        maximum = max(latencies)

        throughput = 1000 / average

        print()
        print("CognoDB aggregation:")
        print("Rows returned:", len(records))
        print(f"Average: {average:.2f} ms")
        print(f"p50: {p50:.2f} ms")
        print(f"p95: {p95:.2f} ms")
        print(f"Min: {minimum:.2f} ms")
        print(f"Max: {maximum:.2f} ms")
        print(f"Throughput: {throughput:.2f} q/s")

finally:

    driver.close()


with open(
    OUTPUT_FILE,
    "w",
    newline="",
    encoding="utf-8"
) as file:

    writer = csv.writer(file)

    writer.writerow([
        "database",
        "workload",
        "warmup_runs",
        "measured_runs",
        "rows_returned",
        "average_ms",
        "p50_ms",
        "p95_ms",
        "min_ms",
        "max_ms",
        "throughput_qps"
    ])

    writer.writerow([
        "CognoDB",
        "aggregation",
        WARMUP_RUNS,
        MEASURED_RUNS,
        len(records),
        round(average, 2),
        round(p50, 2),
        round(p95, 2),
        round(minimum, 2),
        round(maximum, 2),
        round(throughput, 2)
    ])


print("CognoDB aggregation benchmark completed!")