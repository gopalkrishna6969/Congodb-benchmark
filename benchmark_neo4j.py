import csv
import time

from neo4j import GraphDatabase


# --------------------------------------------------
# Configuration
# --------------------------------------------------

URI = "neo4j://127.0.0.1:7687"
USERNAME = "neo4j"
PASSWORD = "Gopal@156"

DATABASE = "neo4j"

START_NODE = 65696

RUNS = 10

OUTPUT_FILE = "neo4j_benchmark_results.csv"


# --------------------------------------------------
# Cypher queries
# --------------------------------------------------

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


# --------------------------------------------------
# Connect to Neo4j
# --------------------------------------------------

driver = GraphDatabase.driver(
    URI,
    auth=(USERNAME, PASSWORD)
)

results = []

try:

    driver.verify_connectivity()

    print("Connected to local Neo4j successfully!")
    print(f"Starting author: {START_NODE}")
    print(f"Runs per query: {RUNS}")
    print()

    with driver.session(database=DATABASE) as session:

        for hop, query in QUERIES.items():

            print(f"Running {hop} benchmark...")

            latencies = []
            result_count = None

            for run_number in range(1, RUNS + 1):

                start_time = time.perf_counter()

                result = session.run(
                    query,
                    start_id=START_NODE
                )

                record = result.single()

                end_time = time.perf_counter()

                elapsed_ms = (
                    end_time - start_time
                ) * 1000

                latencies.append(elapsed_ms)

                result_count = record["result_count"]

                print(
                    f"  Run {run_number}: "
                    f"{elapsed_ms:.2f} ms"
                )

            # Calculate statistics
            min_latency = min(latencies)
            max_latency = max(latencies)
            avg_latency = sum(latencies) / len(latencies)

            throughput = 1000 / avg_latency

            print(
                f"  Result count: {result_count}"
            )

            print(
                f"  Min: {min_latency:.2f} ms"
            )

            print(
                f"  Average: {avg_latency:.2f} ms"
            )

            print(
                f"  Max: {max_latency:.2f} ms"
            )

            print(
                f"  Throughput: {throughput:.2f} queries/sec"
            )

            print()

            results.append({
                "database": "Neo4j",
                "start_node": START_NODE,
                "hop": hop,
                "runs": RUNS,
                "result_count": result_count,
                "min_ms": round(min_latency, 2),
                "average_ms": round(avg_latency, 2),
                "max_ms": round(max_latency, 2),
                "throughput_qps": round(throughput, 2)
            })

finally:
    driver.close()


# --------------------------------------------------
# Save results
# --------------------------------------------------

with open(
    OUTPUT_FILE,
    "w",
    newline="",
    encoding="utf-8"
) as file:

    fieldnames = [
        "database",
        "start_node",
        "hop",
        "runs",
        "result_count",
        "min_ms",
        "average_ms",
        "max_ms",
        "throughput_qps"
    ]

    writer = csv.DictWriter(
        file,
        fieldnames=fieldnames
    )

    writer.writeheader()
    writer.writerows(results)


print("Benchmark completed!")
print(f"Results saved to: {OUTPUT_FILE}")