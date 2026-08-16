import os
import csv
import random
import time
import statistics

from dotenv import load_dotenv
from neo4j import GraphDatabase
from neo4j.exceptions import ServiceUnavailable, TransientError


# ==================================================
# CONFIGURATION
# ==================================================

load_dotenv()

URI = os.getenv("COGNODB_URI")
USERNAME = os.getenv("COGNODB_USERNAME")
PASSWORD = os.getenv("COGNODB_PASSWORD")

RANDOM_SEED = 42

START_NODE_COUNT = 10
WARMUP_RUNS = 10
MEASURED_RUNS = 100

OUTPUT_FILE = "cognodb_traversal_v3_results.csv"
FAILURE_FILE = "cognodb_traversal_v3_failures.csv"


# ==================================================
# QUERIES
# ==================================================

START_NODE_QUERY = """
MATCH (a:Author)
WHERE EXISTS {
    MATCH (a)-[:COLLABORATED_WITH]-()
}
RETURN a.id AS id
"""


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
# PERCENTILE
# ==================================================

def percentile(values, p):

    values = sorted(values)

    if not values:
        return None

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


# ==================================================
# DRIVER
# ==================================================

def create_driver():

    return GraphDatabase.driver(
        URI,
        auth=(USERNAME, PASSWORD)
    )


driver = create_driver()

results = []
failures = []


# ==================================================
# INITIAL CONNECTION
# ==================================================

try:

    driver.verify_connectivity()

    print("Connected to CognoDB successfully!")
    print()

except Exception as e:

    print("Initial connection failed:")
    print(e)
    driver.close()
    raise SystemExit


# ==================================================
# GET START NODES
# ==================================================

try:

    with driver.session() as session:

        records = session.run(
            START_NODE_QUERY
        )

        author_ids = [
            record["id"]
            for record in records
        ]

except Exception as e:

    print("Could not retrieve authors:")
    print(e)

    driver.close()
    raise SystemExit


random.seed(RANDOM_SEED)

start_nodes = random.sample(
    author_ids,
    START_NODE_COUNT
)


print(
    f"Authors available: {len(author_ids)}"
)

print("Selected starting authors:")

for node_id in start_nodes:
    print(node_id)

print()


# ==================================================
# BENCHMARK
# ==================================================

for hop, query in QUERIES.items():

    print("=" * 60)
    print(f"Benchmark: {hop}")
    print("=" * 60)

    latencies = []
    result_counts = []

    # ----------------------------------------------
    # WARM-UP
    # ----------------------------------------------

    print(
        f"Warm-up: {WARMUP_RUNS} runs per author"
    )

    for start_id in start_nodes:

        for warmup in range(WARMUP_RUNS):

            success = False

            for attempt in range(3):

                try:

                    with driver.session() as session:

                        result = session.run(
                            query,
                            start_id=start_id
                        )

                        result.single()

                    success = True
                    break

                except (
                    ServiceUnavailable,
                    TransientError,
                    OSError
                ) as e:

                    print(
                        f"Warm-up connection problem "
                        f"(attempt {attempt + 1}/3): {e}"
                    )

                    try:
                        driver.close()
                    except Exception:
                        pass

                    time.sleep(2)

                    driver = create_driver()

            if not success:

                failures.append({
                    "hop": hop,
                    "phase": "warmup",
                    "start_id": start_id,
                    "run": warmup + 1,
                    "error": "connection failure"
                })

    print("Warm-up completed.")
    print()


    # ----------------------------------------------
    # MEASURED RUNS
    # ----------------------------------------------

    print(
        f"Measurement: {MEASURED_RUNS} runs per author"
    )

    for start_id in start_nodes:

        node_latencies = []

        for run_number in range(
            1,
            MEASURED_RUNS + 1
        ):

            success = False

            for attempt in range(3):

                try:

                    start_time = time.perf_counter()

                    with driver.session() as session:

                        result = session.run(
                            query,
                            start_id=start_id
                        )

                        record = result.single()

                    elapsed_ms = (
                        time.perf_counter()
                        - start_time
                    ) * 1000

                    latency = elapsed_ms

                    node_latencies.append(
                        latency
                    )

                    latencies.append(
                        latency
                    )

                    result_counts.append(
                        record["result_count"]
                    )

                    success = True

                    break

                except (
                    ServiceUnavailable,
                    TransientError,
                    OSError
                ) as e:

                    print(
                        f"Connection failure "
                        f"{hop}, author {start_id}, "
                        f"run {run_number}, "
                        f"attempt {attempt + 1}/3"
                    )

                    if attempt == 2:

                        failures.append({
                            "hop": hop,
                            "phase": "measurement",
                            "start_id": start_id,
                            "run": run_number,
                            "error": str(e)
                        })

                    try:
                        driver.close()
                    except Exception:
                        pass

                    time.sleep(2)

                    driver = create_driver()

                except Exception as e:

                    failures.append({
                        "hop": hop,
                        "phase": "measurement",
                        "start_id": start_id,
                        "run": run_number,
                        "error": str(e)
                    })

                    print(
                        f"Query failure: {e}"
                    )

                    break

        if node_latencies:

            print(
                f"Author {start_id}: "
                f"successful={len(node_latencies)}, "
                f"p50={percentile(node_latencies, 50):.2f} ms, "
                f"p95={percentile(node_latencies, 95):.2f} ms"
            )

        else:

            print(
                f"Author {start_id}: "
                f"no successful measurements"
            )


    # ----------------------------------------------
    # STATISTICS
    # ----------------------------------------------

    if latencies:

        average = statistics.mean(
            latencies
        )

        p50 = percentile(
            latencies,
            50
        )

        p95 = percentile(
            latencies,
            95
        )

        minimum = min(
            latencies
        )

        maximum = max(
            latencies
        )

        throughput = (
            1000 / average
        )

        result_count = max(
            set(result_counts),
            key=result_counts.count
        )

        print()
        print(f"Successful measurements: {len(latencies)}")
        print(f"Failed measurements: {len(result_counts) != len(latencies)}")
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

            "target_measured_runs_per_node":
                MEASURED_RUNS,

            "successful_measurements":
                len(latencies),

            "failed_measurements":
                len([
                    x for x in failures
                    if x["hop"] == hop
                    and x["phase"] == "measurement"
                ]),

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


# ==================================================
# CLOSE
# ==================================================

driver.close()


# ==================================================
# SAVE RESULTS
# ==================================================

result_fields = [

    "database",
    "hop",
    "start_node_count",
    "warmup_runs",
    "target_measured_runs_per_node",
    "successful_measurements",
    "failed_measurements",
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
        fieldnames=result_fields
    )

    writer.writeheader()
    writer.writerows(results)


# ==================================================
# SAVE FAILURES
# ==================================================

failure_fields = [
    "hop",
    "phase",
    "start_id",
    "run",
    "error"
]


with open(
    FAILURE_FILE,
    "w",
    newline="",
    encoding="utf-8"
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=failure_fields
    )

    writer.writeheader()
    writer.writerows(failures)


print("=" * 60)
print("CognoDB V3 traversal benchmark completed!")
print(f"Results: {OUTPUT_FILE}")
print(f"Failures: {FAILURE_FILE}")
print("=" * 60)