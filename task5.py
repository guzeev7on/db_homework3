from datetime import datetime, timezone
from pymongo import MongoClient


MONGO_URI = "mongodb://localhost:27017/"
DB_NAME = "shopsmart"


def main():
    client = MongoClient(MONGO_URI)
    db = client[DB_NAME]

    try:
        customers = db.customers
        orders = db.orders

        result_init = customers.update_many(
            {"order_history": {"$exists": False}},
            {"$set": {"order_history": []}}
        )
        print(f"обавляем поле order_history всем клиентам, если его нет: {result_init.modified_count}")

        customer = customers.find_one({"name": "Мария Сидорова"})
        if not customer:
            print("Клиент 'Мария Сидорова' не найден.")
            return

        order = orders.find_one(
            {"customer_id": customer["_id"]},
            sort=[("_id", -1)]
        )

        if not order:
            print("У Марии Сидоровой пока нет заказа в коллекции orders.")
            return

        order_sum = None
        product = db.products.find_one({"_id": order["product_id"]})
        if product:
            order_sum = round(product["price"] * order["quantity"], 2)

        history_item = {
            "order_id": order["_id"],
            "order_date": order["order_date"],
            "amount": order_sum
        }

        print("Добавляем в историю запись:")
        print(history_item)

        result_push = customers.update_one(
            {"_id": customer["_id"]},
            {"$push": {"order_history": history_item}}
        )
        print(f"Добавлена запись через $push: {result_push.modified_count}")

        updated_customer = customers.find_one(
            {"_id": customer["_id"]},
            {"name": 1, "email": 1, "order_history": 1}
        )
        print("Проверка результата", updated_customer)

    finally:
        client.close()


if __name__ == "__main__":
    main()