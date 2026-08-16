import os
import csv
import random
import time
import statistics

from dotenv import load_dotenv
from neo4j import GraphDatabase

load_dotenv()

URI = os.getenv("COGNODB_URI")
USERNAME = os.getenv("COGNODB_USERNAME")
PASSWORD = os.getenv("COGNODB_PASSWORD")

RANDOM_SEED = 42
START_NODE_COUNT = 10
WARMUP_RUNS = 10
MEASURED_RUNS = 100

OUTPUT_FILE = "cognodb_point_lookup_results.csv"


def percentile(values, p):
    values = sorted(values)
    index = (len(values) - 1) * p / 100
    lower = int(index)
    upper = lower + 1

    if upper >= len(values):
        return values[lower]

    weight = index - lower

    return (
        values[lower]
        + weight * (values[upper] - values[lower])
    )


driver = GraphDatabase.driver(
    URI,
    auth=(USERNAME, PASSWORD)
)

try:

    driver.verify_connectivity()

    print("Connected to CognoDB successfully!")

    with driver.session() as session:

        records = session.run("""
            MATCH (a:Author)
            RETURN a.id AS id
        """)

        author_ids = [
            record["id"]
            for record in records
        ]

        random.seed(RANDOM_SEED)

        start_nodes = random.sample(
            author_ids,
            START_NODE_COUNT
        )

        print("Selected authors:")

        for node_id in start_nodes:
            print(node_id)

        query = """
            MATCH (a:Author {id: $start_id})
            RETURN a.id AS id
        """

        # Warm-up
        print("Running warm-up...")

        for node_id in start_nodes:

            for _ in range(WARMUP_RUNS):

                result = session.run(
                    query,
                    start_id=node_id
                )

                result.single()

        print("Warm-up completed.")

        # Measurement
        latencies = []

        for node_id in start_nodes:

            for _ in range(MEASURED_RUNS):

                start_time = time.perf_counter()

                result = session.run(
                    query,
                    start_id=node_id
                )

                result.single()

                elapsed_ms = (
                    time.perf_counter()
                    - start_time
                ) * 1000

                latencies.append(elapsed_ms)

        average = statistics.mean(latencies)

        p50 = percentile(latencies, 50)
        p95 = percentile(latencies, 95)

        minimum = min(latencies)
        maximum = max(latencies)

        throughput = 1000 / average

        print()
        print("CognoDB point lookup benchmark:")
        print(f"Measurements: {len(latencies)}")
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

    fields = [
        "database",
        "workload",
        "start_node_count",
        "warmup_runs",
        "measured_runs_per_node",
        "total_measured_runs",
        "average_ms",
        "p50_ms",
        "p95_ms",
        "min_ms",
        "max_ms",
        "throughput_qps"
    ]

    writer = csv.DictWriter(
        file,
        fieldnames=fields
    )

    writer.writeheader()

    writer.writerow({
        "database": "CognoDB",
        "workload": "point_lookup",
        "start_node_count": START_NODE_COUNT,
        "warmup_runs": WARMUP_RUNS,
        "measured_runs_per_node": MEASURED_RUNS,
        "total_measured_runs": len(latencies),
        "average_ms": round(average, 2),
        "p50_ms": round(p50, 2),
        "p95_ms": round(p95, 2),
        "min_ms": round(minimum, 2),
        "max_ms": round(maximum, 2),
        "throughput_qps": round(throughput, 2)
    })


print()
print("CognoDB point lookup benchmark completed!")
print(f"Results saved to: {OUTPUT_FILE}")