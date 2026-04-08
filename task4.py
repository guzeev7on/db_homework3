from pprint import pprint
from pymongo import MongoClient, ASCENDING


MONGO_URI = "mongodb://localhost:27017/"
DB_NAME = "shopsmart"


def get_stage_name(explain_result: dict) -> str:
    query_planner = explain_result.get("queryPlanner", {})
    winning_plan = query_planner.get("winningPlan", {})

    def find_stage(node):
        if isinstance(node, dict):
            if "stage" in node:
                return node["stage"]
            for value in node.values():
                result = find_stage(value)
                if result:
                    return result
        elif isinstance(node, list):
            for item in node:
                result = find_stage(item)
                if result:
                    return result
        return None

    found = find_stage(winning_plan)
    return found if found else "UNKNOWN"


def get_execution_stats(explain_result: dict) -> dict:
    stats = explain_result.get("executionStats", {})
    return {
        "nReturned": stats.get("nReturned"),
        "executionTimeMillis": stats.get("executionTimeMillis"),
        "totalDocsExamined": stats.get("totalDocsExamined"),
        "totalKeysExamined": stats.get("totalKeysExamined"),
    }


def run_explain_execution_stats(db, collection_name: str, query: dict) -> dict:
    return db.command(
        "explain",
        {
            "find": collection_name,
            "filter": query,
        },
        verbosity="executionStats",
    )


def main():
    client = MongoClient(MONGO_URI)
    db = client[DB_NAME]
    orders = db.orders

    try:
        first_order = orders.find_one(sort=[("order_date", 1)])
        if not first_order:
            print("Коллекция orders пуста.")
            return

        query = {
            "order_date": {
                "$gte": first_order["order_date"]
            }
        }

        print("EXPLAIN ДО СОЗДАНИЯ ИНДЕКСА")
        explain_before = run_explain_execution_stats(db, "orders", query)
        stage_before = get_stage_name(explain_before)
        stats_before = get_execution_stats(explain_before)

        print("Ключевая стадия плана до индекса:", stage_before)
        pprint(stats_before)

        print("\nСОЗДАНИЕ ИНДЕКСА ПО order_date")
        index_name = orders.create_index([("order_date", ASCENDING)])
        print("Индекс создан:", index_name)

        print("\nEXPLAIN ПОСЛЕ СОЗДАНИЯ ИНДЕКСА")
        explain_after = run_explain_execution_stats(db, "orders", query)
        stage_after = get_stage_name(explain_after)
        stats_after = get_execution_stats(explain_after)

        print("Ключевая стадия плана после индекса:", stage_after)
        pprint(stats_after)

        print("\nСРАВНЕНИЕ")
        print(f"До индекса: stage = {stage_before}")
        print(f"После индекса: stage = {stage_after}")
        print(
            f"Docs examined: {stats_before['totalDocsExamined']} -> {stats_after['totalDocsExamined']}"
        )
        print(
            f"Keys examined: {stats_before['totalKeysExamined']} -> {stats_after['totalKeysExamined']}"
        )
        print(
            f"Execution time: {stats_before['executionTimeMillis']} ms -> {stats_after['executionTimeMillis']} ms"
        )

        print("\nСПИСОК ИНДЕКСОВ КОЛЛЕКЦИИ orders")
        for idx in orders.list_indexes():
            pprint(idx)

    finally:
        client.close()


if __name__ == "__main__":
    main()