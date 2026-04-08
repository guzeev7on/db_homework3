from pymongo import MongoClient
from pymongo.errors import PyMongoError


MONGO_URI = "mongodb://localhost:27017/?replicaSet=rs0"
DB_NAME = "shopsmart"


def check_replica_set(client: MongoClient) -> None:
    """
    Проверяем, что MongoDB запущена как replica set.
    Иначе транзакции работать не будут.
    """
    hello = client.admin.command("hello")

    if not hello.get("setName"):
        raise RuntimeError(
            "MongoDB запущена не как replica set. "
            "Для транзакций нужно запустить mongod с --replSet и выполнить rs.initiate()."
        )


def cancel_order_transaction(db, order_id: int) -> None:
    client = db.client

    def transaction_body(session):
        orders = db.orders
        products = db.products

        order = orders.find_one({"_id": order_id}, session=session)
        if order is None:
            raise ValueError(f"Заказ с _id={order_id} не найден.")

        if order.get("status") == "отменён":
            raise ValueError(f"Заказ с _id={order_id} уже отменён.")

        product_id = order["product_id"]
        quantity = order["quantity"]

        update_order_result = orders.update_one(
            {"_id": order_id},
            {"$set": {"status": "отменён"}},
            session=session
        )

        if update_order_result.modified_count != 1:
            raise RuntimeError("Не удалось обновить статус заказа.")

        update_product_result = products.update_one(
            {"_id": product_id},
            {"$inc": {"stock": quantity}},
            session=session
        )

        if update_product_result.modified_count != 1:
            raise RuntimeError("Не удалось вернуть товар на склад.")

    with client.start_session() as session:
        session.with_transaction(transaction_body)


def main():
    client = MongoClient(MONGO_URI)

    try:
        check_replica_set(client)

        db = client[DB_NAME]

        order_id = 1001  # можно поменять на любой существующий заказ

        print("До транзакции:")
        order_before = db.orders.find_one({"_id": order_id})
        print("Заказ:", order_before)

        if order_before is None:
            print("Такого заказа нет.")
            return

        product_before = db.products.find_one({"_id": order_before["product_id"]})
        print("Товар до:", product_before)

        cancel_order_transaction(db, order_id)

        print("\nПосле транзакции:")
        order_after = db.orders.find_one({"_id": order_id})
        print("Заказ:", order_after)

        product_after = db.products.find_one({"_id": order_after["product_id"]})
        print("Товар после:", product_after)

    except PyMongoError as e:
        print("Ошибка MongoDB:", e)
    except Exception as e:
        print("Ошибка:", e)
    finally:
        client.close()


if __name__ == "__main__":
    main()