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

        result = session.run("""
            MATCH (a:Author)-[:COLLABORATED_WITH]-(b:Author)
            RETURN a.id AS author_id,
                   count(DISTINCT b) AS collaborators
            ORDER BY collaborators DESC
            LIMIT 10
        """)

        print("Top 10 authors by number of collaborators:")

        for record in result:
            print(
                f"Author {record['author_id']}: "
                f"{record['collaborators']} collaborators"
            )

finally:
    driver.close()