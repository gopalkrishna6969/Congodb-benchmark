import os

from dotenv import load_dotenv
from neo4j import GraphDatabase


load_dotenv()

URI = os.getenv("COGNODB_URI")
USERNAME = os.getenv("COGNODB_USERNAME")
PASSWORD = os.getenv("COGNODB_PASSWORD")

START_NODE = 65696


driver = GraphDatabase.driver(
    URI,
    auth=(USERNAME, PASSWORD)
)

try:
    driver.verify_connectivity()

    with driver.session() as session:

        # 1-hop
        result = session.run("""
            MATCH (a:Author {id: $start_id})
                  -[:COLLABORATED_WITH]-
                  (b:Author)
            RETURN count(DISTINCT b) AS result_count
        """, start_id=START_NODE)

        print(
            "1-hop:",
            result.single()["result_count"]
        )


        # 2-hop
        result = session.run("""
            MATCH (a:Author {id: $start_id})
                  -[:COLLABORATED_WITH]-
                  (b:Author)
                  -[:COLLABORATED_WITH]-
                  (c:Author)
            RETURN count(DISTINCT c) AS result_count
        """, start_id=START_NODE)

        print(
            "2-hop:",
            result.single()["result_count"]
        )


        # 3-hop
        result = session.run("""
            MATCH (a:Author {id: $start_id})
                  -[:COLLABORATED_WITH]-
                  (b:Author)
                  -[:COLLABORATED_WITH]-
                  (c:Author)
                  -[:COLLABORATED_WITH]-
                  (d:Author)
            RETURN count(DISTINCT d) AS result_count
        """, start_id=START_NODE)

        print(
            "3-hop:",
            result.single()["result_count"]
        )

finally:
    driver.close()