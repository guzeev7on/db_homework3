from datetime import datetime, timezone
from pymongo import MongoClient


MONGO_URI = "mongodb://localhost:27017/"
DB_NAME = "shopsmart"


def connect_db():
    client = MongoClient(MONGO_URI)
    db = client[DB_NAME]
    return client, db


def read_electronics_products(db):
    products = list(db.products.find({"category": "Электроника"}))

    print(f"Найдено товаров категории Электроника: {len(products)}")
    for product in products:
        print(product)

    return products


def update_customer_email(db):
    print("Обновление email клиента Ольга Кузнецова")

    new_email = "olga.kuznetsova.1@gmail.com"

    result = db.customers.update_one(
        {"name": "Ольга Кузнецова"},
        {"$set": {"email": new_email}}
    )

    updated_customer = db.customers.find_one({"name": "Ольга Кузнецова"})
    print(updated_customer)


def delete_incorrect_order(db):
    result = db.orders.delete_one({"_id": 1002})

    print(f"Удален заказ с _id = 1002: {result.deleted_count}")

    check_order = db.orders.find_one({"_id": 1002})
    print(check_order)


def add_new_order(db):
    customer = db.customers.find_one({"name": "Мария Сидорова"})
    if not customer:
        print("Клиент Мария Сидорова не найден.")
        return

    # Ищем ноутбук
    product = db.products.find_one({"name": "Ноутбук"})

    # Если ноутбука нет — создаём его
    if not product:
        last_product = db.products.find_one(sort=[("_id", -1)])
        new_product_id = 1 if last_product is None else last_product["_id"] + 1

        laptop_product = {
            "_id": new_product_id,
            "name": "Ноутбук",
            "category": "Электроника",
            "price": 75000.00,
            "stock": 10
        }

        db.products.insert_one(laptop_product)
        product = db.products.find_one({"_id": new_product_id})

        print("Товар Ноутбук не найден, поэтому был добавлен в базу.")
        print(product)

    last_order = db.orders.find_one(sort=[("_id", -1)])
    new_order_id = 1 if last_order is None else last_order["_id"] + 1

    new_order = {
        "_id": new_order_id,
        "customer_id": customer["_id"],
        "product_id": product["_id"],
        "quantity": 1,
        "order_date": datetime.now(timezone.utc)
    }

    result = db.orders.insert_one(new_order)

    print(f"Добавлен заказ с _id: {result.inserted_id}")
    print(db.orders.find_one({"_id": result.inserted_id}))


def main():
    client, db = connect_db()

    try:
        read_electronics_products(db)
        update_customer_email(db)
        delete_incorrect_order(db)
        add_new_order(db)
    finally:
        client.close()


if __name__ == "__main__":
    main()