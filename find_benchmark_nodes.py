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

    print("Connected to CognoDB successfully!")

    with driver.session() as session:

        result = session.run("""
            MATCH (a:Author)-[:COLLABORATED_WITH]-(b:Author)
            WITH a, count(DISTINCT b) AS collaborators
            WHERE collaborators >= 10
              AND collaborators <= 30
            RETURN a.id AS author_id,
                   collaborators
            ORDER BY collaborators DESC
            LIMIT 20
        """)

        print("\nCandidate benchmark authors:")

        for record in result:
            print(
                f"Author {record['author_id']}: "
                f"{record['collaborators']} collaborators"
            )

finally:
    driver.close()