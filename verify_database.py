import os

from dotenv import load_dotenv
from neo4j import GraphDatabase


load_dotenv()

URI = os.getenv("COGNODB_URI")
USERNAME = os.getenv("COGNODB_USERNAME")
PASSWORD = os.getenv("COGNODB_PASSWORD")


driver = GraphDatabase.driver(
    URI,
    auth=(USERNAME, PASSWORD)
)


try:
    driver.verify_connectivity()

    with driver.session() as session:

        # Count Author nodes
        result = session.run("""
            MATCH (a:Author)
            RETURN count(a) AS node_count
        """)

        node_count = result.single()["node_count"]

        # Count DISTINCT relationships
        result = session.run("""
            MATCH ()-[r:COLLABORATED_WITH]-()
            RETURN count(DISTINCT r) AS relationship_count
        """)

        relationship_count = result.single()["relationship_count"]

        print("Author nodes:", node_count)
        print(
            "Distinct COLLABORATED_WITH relationships:",
            relationship_count
        )

finally:
    driver.close()