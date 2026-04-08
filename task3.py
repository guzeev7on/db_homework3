from pymongo import MongoClient


MONGO_URI = "mongodb://localhost:27017/"
DB_NAME = "shopsmart"


def main():
    client = MongoClient(MONGO_URI)
    db = client[DB_NAME]

    try:
        print("Общая сумма продаж по категориям")

        pipeline_sales_by_category = [
            {
                "$lookup": {
                    "from": "products",
                    "localField": "product_id",
                    "foreignField": "_id",
                    "as": "product_info"
                }
            },
            {
                "$unwind": "$product_info"
            },
            {
                "$group": {
                    "_id": "$product_info.category",
                    "total_sales": {
                        "$sum": {
                            "$multiply": ["$quantity", "$product_info.price"]
                        }
                    },
                    "total_items_sold": {
                        "$sum": "$quantity"
                    },
                    "orders_count": {
                        "$sum": 1
                    }
                }
            },
            {
                "$sort": {"total_sales": -1}
            }
        ]

        sales_by_category = list(db.orders.aggregate(pipeline_sales_by_category))

        for item in sales_by_category:
            print(
                f"Категория: {item['_id']}, "
                f"сумма продаж: {item['total_sales']}, "
                f"продано штук: {item['total_items_sold']}, "
                f"число заказов: {item['orders_count']}"
            )

        print("Самый часто заказываемый товар")

        pipeline_most_popular_product = [
            {
                "$group": {
                    "_id": "$product_id",
                    "total_ordered_quantity": {"$sum": "$quantity"},
                    "orders_count": {"$sum": 1}
                }
            },
            {
                "$sort": {
                    "total_ordered_quantity": -1,
                    "orders_count": -1
                }
            },
            {
                "$limit": 1
            },
            {
                "$lookup": {
                    "from": "products",
                    "localField": "_id",
                    "foreignField": "_id",
                    "as": "product_info"
                }
            },
            {
                "$unwind": "$product_info"
            },
            {
                "$project": {
                    "_id": 0,
                    "product_id": "$product_info._id",
                    "product_name": "$product_info.name",
                    "category": "$product_info.category",
                    "price": "$product_info.price",
                    "total_ordered_quantity": 1,
                    "orders_count": 1
                }
            }
        ]

        most_popular_product = list(db.orders.aggregate(pipeline_most_popular_product))

        if most_popular_product:
            product = most_popular_product[0]
            print(f"ID товара: {product['product_id']}")
            print(f"Название товара: {product['product_name']}")
            print(f"Категория: {product['category']}")
            print(f"Цена: {product['price']}")
            print(f"Общее заказанное количество: {product['total_ordered_quantity']}")
            print(f"Количество заказов: {product['orders_count']}")
        else:
            print("Не удалось найти данные по самому популярному товару.")

    finally:
        client.close()


if __name__ == "__main__":
    main()