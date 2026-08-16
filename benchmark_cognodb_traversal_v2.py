import os
import csv
import random
import time
import statistics

from dotenv import load_dotenv
from neo4j import GraphDatabase


# ==================================================
# CONFIGURATION
# ==================================================

load_dotenv()

URI = os.getenv("COGNODB_URI")
USERNAME = os.getenv("COGNODB_USERNAME")
PASSWORD = os.getenv("COGNODB_PASSWORD")

DATABASE = "neo4j"

RANDOM_SEED = 42

START_NODE_COUNT = 10

WARMUP_RUNS = 10

MEASURED_RUNS = 100

OUTPUT_FILE = "cognodb_traversal_v2_results.csv"


# ==================================================
# SELECT STARTING AUTHORS
# ==================================================

START_NODE_QUERY = """
MATCH (a:Author)
WHERE EXISTS {
    MATCH (a)-[:COLLABORATED_WITH]-()
}
RETURN a.id AS id
"""


# ==================================================
# TRAVERSAL QUERIES
# ==================================================

QUERIES = {

    "1-hop": """
        MATCH (a:Author {id: $start_id})
              -[:COLLABORATED_WITH]-
              (b:Author)

        RETURN count(DISTINCT b) AS result_count
    """,

    "2-hop": """
        MATCH (a:Author {id: $start_id})
              -[:COLLABORATED_WITH]-
              (b:Author)
              -[:COLLABORATED_WITH]-
              (c:Author)

        RETURN count(DISTINCT c) AS result_count
    """,

    "3-hop": """
        MATCH (a:Author {id: $start_id})
              -[:COLLABORATED_WITH]-
              (b:Author)
              -[:COLLABORATED_WITH]-
              (c:Author)
              -[:COLLABORATED_WITH]-
              (d:Author)

        RETURN count(DISTINCT d) AS result_count
    """
}


# ==================================================
# PERCENTILE FUNCTION
# ==================================================

def percentile(values, percentile_value):

    values = sorted(values)

    index = (
        (len(values) - 1)
        * percentile_value
        / 100
    )

    lower = int(index)
    upper = lower + 1

    if upper >= len(values):
        return values[lower]

    weight = index - lower

    return (
        values[lower]
        + weight
        * (values[upper] - values[lower])
    )


# ==================================================
# CONNECT
# ==================================================

driver = GraphDatabase.driver(
    URI,
    auth=(USERNAME, PASSWORD)
)


results = []


try:

    driver.verify_connectivity()

    print("Connected to CognoDB successfully!")
    print()

    with driver.session() as session:

        # ------------------------------------------
        # Get available authors
        # ------------------------------------------

        records = session.run(
            START_NODE_QUERY
        )

        author_ids = [
            record["id"]
            for record in records
        ]

        print(
            f"Authors available for selection: "
            f"{len(author_ids)}"
        )

        # ------------------------------------------
        # SAME RANDOM SEED AS NEO4J
        # ------------------------------------------

        random.seed(RANDOM_SEED)

        start_nodes = random.sample(
            author_ids,
            START_NODE_COUNT
        )

        print("Selected starting authors:")

        for node_id in start_nodes:
            print(node_id)

        print()

        # ------------------------------------------
        # Run each traversal
        # ------------------------------------------

        for hop, query in QUERIES.items():

            print("=" * 50)
            print(f"Benchmark: {hop}")
            print("=" * 50)

            all_latencies = []

            result_counts = []

            # --------------------------------------
            # Warm-up
            # --------------------------------------

            print(
                f"Warm-up: "
                f"{WARMUP_RUNS} runs per start node"
            )

            for start_id in start_nodes:

                for _ in range(WARMUP_RUNS):

                    result = session.run(
                        query,
                        start_id=start_id
                    )

                    result.single()

            print("Warm-up completed.")

            # --------------------------------------
            # Measurement
            # --------------------------------------

            print(
                f"Measurement: "
                f"{MEASURED_RUNS} runs per start node"
            )

            for start_id in start_nodes:

                node_latencies = []

                for _ in range(MEASURED_RUNS):

                    start_time = time.perf_counter()

                    result = session.run(
                        query,
                        start_id=start_id
                    )

                    record = result.single()

                    elapsed = (
                        time.perf_counter()
                        - start_time
                    ) * 1000

                    node_latencies.append(
                        elapsed
                    )

                    all_latencies.append(
                        elapsed
                    )

                    result_counts.append(
                        record["result_count"]
                    )

                print(
                    f"Author {start_id}: "
                    f"p50={percentile(node_latencies, 50):.2f} ms, "
                    f"p95={percentile(node_latencies, 95):.2f} ms"
                )

            # --------------------------------------
            # Statistics
            # --------------------------------------

            p50 = percentile(
                all_latencies,
                50
            )

            p95 = percentile(
                all_latencies,
                95
            )

            average = statistics.mean(
                all_latencies
            )

            minimum = min(
                all_latencies
            )

            maximum = max(
                all_latencies
            )

            throughput = (
                1000 / average
            )

            result_count = max(
                set(result_counts),
                key=result_counts.count
            )

            total_runs = len(
                all_latencies
            )

            print()
            print(f"Total measured runs: {total_runs}")
            print(f"Result count: {result_count}")
            print(f"Average: {average:.2f} ms")
            print(f"p50: {p50:.2f} ms")
            print(f"p95: {p95:.2f} ms")
            print(f"Min: {minimum:.2f} ms")
            print(f"Max: {maximum:.2f} ms")
            print(f"Throughput: {throughput:.2f} q/s")
            print()

            results.append({

                "database": "CognoDB",

                "hop": hop,

                "start_node_count":
                    START_NODE_COUNT,

                "warmup_runs":
                    WARMUP_RUNS,

                "measured_runs_per_node":
                    MEASURED_RUNS,

                "total_measured_runs":
                    total_runs,

                "result_count":
                    result_count,

                "average_ms":
                    round(average, 2),

                "p50_ms":
                    round(p50, 2),

                "p95_ms":
                    round(p95, 2),

                "min_ms":
                    round(minimum, 2),

                "max_ms":
                    round(maximum, 2),

                "throughput_qps":
                    round(throughput, 2)
            })


finally:

    driver.close()


# ==================================================
# SAVE RESULTS
# ==================================================

fieldnames = [

    "database",
    "hop",
    "start_node_count",
    "warmup_runs",
    "measured_runs_per_node",
    "total_measured_runs",
    "result_count",
    "average_ms",
    "p50_ms",
    "p95_ms",
    "min_ms",
    "max_ms",
    "throughput_qps"
]


with open(
    OUTPUT_FILE,
    "w",
    newline="",
    encoding="utf-8"
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=fieldnames
    )

    writer.writeheader()

    writer.writerows(results)


print("=" * 50)
print("CognoDB traversal benchmark completed!")
print(f"Results saved to: {OUTPUT_FILE}")
print("=" * 50)