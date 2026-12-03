import random
from faker import Faker


# Генерация пользователей с темами интересов и связей дружбы
def generate_network_data(num_users, avg_friends, topic_weights, seed):
    fake = Faker("ru_RU")
    fake.seed_instance(seed)
    rng = random.Random(seed)
    cities_pool = [fake.city_name() for _ in range(12)]
    topics_list = list(topic_weights.keys())

    users = []
    user_activity = {}
    # добавление интересов
    for user_id in range(1, num_users + 1):
        user_topics = rng.sample(topics_list, k=rng.randint(1, 3))
        activity_score = sum(topic_weights[topic] for topic in user_topics) / len(user_topics)

        users.append({
            "id": user_id,
            "name": fake.name(),
            "city": rng.choice(cities_pool),
            "interests": user_topics,
        })
        user_activity[user_id] = activity_score

    # Группировка идентификаторов по городам и темам
    by_city = {}
    by_topic = {}
    for user in users:
        by_city.setdefault(user["city"], []).append(user["id"])
        for topic in user["interests"]:
            by_topic.setdefault(topic, []).append(user["id"])

    all_ids = [user["id"] for user in users]
    all_weights = [user_activity[uid] for uid in all_ids]

    friendships_set = set()
    target_edges = (num_users * avg_friends) // 2

    while len(friendships_set) < target_edges:
        # Выбор первого пользователя с учётом активности его тем
        first_id = rng.choices(all_ids, weights=all_weights, k=1)[0]
        first_user = users[first_id - 1]

        roll = rng.random()
        if roll < 0.5:
            # Поиск друга по общей теме с учётом весов активности
            chosen_topic = rng.choice(first_user["interests"])
            candidates = by_topic[chosen_topic]
            cand_weights = [user_activity[uid] for uid in candidates]
            second_id = rng.choices(candidates, weights=cand_weights, k=1)[0]
        elif roll < 0.8:
            # Поиск друга в том же городе с учётом весов активности
            candidates = by_city[first_user["city"]]
            cand_weights = [user_activity[uid] for uid in candidates]
            second_id = rng.choices(candidates, weights=cand_weights, k=1)[0]
        else:
            # Случайный пользователь из всей сети с учётом весов активности
            second_id = rng.choices(all_ids, weights=all_weights, k=1)[0]

        if first_id == second_id:
            continue

        # Упорядочивание пары идентификаторов для исключения дублирующих встречных связей
        pair = tuple(sorted((first_id, second_id)))
        friendships_set.add(pair)

    friendships = [{"left_id": left, "right_id": right} for left, right in sorted(friendships_set)]
    return users, friendships