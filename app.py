from neo4j import GraphDatabase
from tabulate import tabulate

import config
from generator import generate_network_data
from repository import (
    create_constraints,
    get_counts,
    get_friends,
    get_mutual_friends,
    get_network_analytics,
    load_network_batch,
    recommend_friends,
)


# Запуск сценария наполнения бд и вывода аналитики
def run():
    driver = GraphDatabase.driver(config.NEO4J_URI, auth=(config.NEO4J_USER, config.NEO4J_PASSWORD))
    try:
        driver.verify_connectivity()
        print("Подключение к Neo4j установлено.\n")

        with driver.session() as session:
            # Инициализация схемы и загрузка графа в бд
            create_constraints(session)
            users, friendships = generate_network_data(
                num_users=config.USERS_COUNT,
                avg_friends=config.AVG_FRIENDS,
                topic_weights=config.TOPIC_WEIGHTS,
                seed=config.RANDOM_SEED,
            )
            load_network_batch(session, users, friendships)

            # Состояние бд
            people_count, friendship_count = get_counts(session)
            db_table = [
                ["Пользователей в сети", people_count],
                ["Уникальных связей дружбы", friendship_count],
            ]
            print("Состояние бд:")
            print(tabulate(db_table, headers=["Показатель", "Значение"], tablefmt="simple_outline"))
            print()

            # Ближайшие связи для пользователя с id = 1
            target_id = 1
            target_user = next(u for u in users if u["id"] == target_id)
            target_topics = ", ".join(target_user["interests"])
            friends = get_friends(session, target_id)

            print(
                f"Ближайшие связи пользователя id-{target_id} "
                f"({target_user['name']}, {target_user['city']}, темы: {target_topics}) — всего {len(friends)}:"
            )
            friends_rows = [
                [f["id"], f["name"], f["city"], ", ".join(f["interests"])]
                for f in friends[:5]
            ]
            print(tabulate(friends_rows, headers=["ID", "ФИО", "Город", "Темы"], tablefmt="simple_outline"))


            # Рекомендации новых друзей
            recommendations = recommend_friends(session, target_id, limit=5)
            print(f"Рекомендации новых друзей для id{target_id}:")
            rec_rows = [
                [
                    rec["id"], rec["name"], rec["city"], ", ".join(rec["interests"]), rec["mutual_count"], ", ".join(rec["sample_mutuals"]),
                ]
                for rec in recommendations
            ]
            print(
                tabulate(
                    rec_rows,
                    headers=["ID", "ФИО", "Город", "Темы", "Общих друзей", "Примеры общих знакомых"],
                    tablefmt="simple_outline",
                )
            )
            print()

            # Совместные друзья с первым кандидатом
            if recommendations:
                candidate_id = recommendations[0]["id"]
                mutuals = get_mutual_friends(session, target_id, candidate_id)
                print(f"Совместные друзья между id{target_id} и id{candidate_id} ({recommendations[0]['name']}):")
                mutual_rows = [[m["id"], m["name"], m["city"]] for m in mutuals]
                print(tabulate(mutual_rows, headers=["ID", "ФИО", "Город"], tablefmt="simple_outline"))
                print()

            # Общая аналитика
            top_users, cities, topics = get_network_analytics(session)

            print("Топ-5 пользователей по количеству друзей:")
            top_rows = [
                [u["id"], u["name"], u["city"], ", ".join(u["interests"]), u["friends_count"]]
                for u in top_users
            ]
            print(
                tabulate(
                    top_rows,
                    headers=["ID", "ФИО", "Город", "Темы", "Друзей"],
                    tablefmt="simple_outline",
                )
            )
            print()

            print("Статистика по темам интересов:")
            topic_rows = [
                [t["topic"], t["users_count"], t["avg_friends"], t["max_friends"]]
                for t in topics
            ]
            print(
                tabulate(
                    topic_rows,
                    headers=["Тема", "Пользователей", "В среднем друзей", "Максимум друзей"],
                    tablefmt="simple_outline",
                )
            )
            print()

            print("Распределение пользователей по городам:")
            city_rows = [
                [c["city"], c["users_count"], c["avg_friends"]]
                for c in cities
            ]
            print(
                tabulate(
                    city_rows,
                    headers=["Город", "Пользователей", "В среднем друзей"],
                    tablefmt="simple_outline",
                )
            )

    finally:
        driver.close()


if __name__ == "__main__":
    run()
