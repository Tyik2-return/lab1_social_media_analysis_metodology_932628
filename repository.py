# Ограничение уникальности для id пользователя
def create_constraints(session):
    query = (
        "CREATE CONSTRAINT person_id_unique IF NOT EXISTS "
        "FOR (person:Person) "
        "REQUIRE person.id IS UNIQUE"
    )
    session.run(query).consume()


# Пакетная загрузка пользователей и связей в бд
def load_network_batch(session, users, friendships):
    users_query = (
        "UNWIND $users AS row "
        "MERGE (person:Person {id: row.id}) "
        "SET person.name = row.name, "
        "    person.city = row.city, "
        "    person.interests = row.interests"
    )
    session.run(users_query, users=users).consume()

    friendships_query = (
        "UNWIND $friendships AS pair "
        "MATCH (left:Person {id: pair.left_id}) "
        "MATCH (right:Person {id: pair.right_id}) "
        "WHERE left <> right AND NOT (left)-[:FRIEND]-(right) "
        "MERGE (left)-[:FRIEND]->(right)"
    )
    session.run(friendships_query, friendships=friendships).consume()


# Общее количество пользователей и связей в бд
def get_counts(session):
    people = session.run(
        "MATCH (person:Person) RETURN count(person) AS total"
    ).single()["total"]

    friendships = session.run(
        "MATCH ()-[friendship:FRIEND]->() RETURN count(friendship) AS total"
    ).single()["total"]

    return people, friendships


# Ближайшие связи пользователя (прямые друзья)
def get_friends(session, person_id):
    query = (
        "MATCH (:Person {id: $person_id})-[:FRIEND]-(friend:Person) "
        "RETURN friend.id AS id, "
        "       friend.name AS name, "
        "       friend.city AS city, "
        "       friend.interests AS interests "
        "ORDER BY name, id"
    )
    result = session.run(query, person_id=person_id)
    return [dict(record) for record in result]


# Совместные друзья двух пользователей
def get_mutual_friends(session, first_id, second_id):
    query = (
        "MATCH (:Person {id: $first_id})-[:FRIEND]-(mutual:Person)-[:FRIEND]-(:Person {id: $second_id}) "
        "RETURN mutual.id AS id, "
        "       mutual.name AS name, "
        "       mutual.city AS city "
        "ORDER BY name, id"
    )
    result = session.run(query, first_id=first_id, second_id=second_id)
    return [dict(record) for record in result]


# Рекомендации новых друзей на основе общих знакомых
def recommend_friends(session, person_id, limit=5):
    query = (
        "MATCH (me:Person {id: $person_id})-[:FRIEND]-(mutual:Person)-[:FRIEND]-(candidate:Person) "
        "WHERE candidate <> me AND NOT (me)-[:FRIEND]-(candidate) "
        "RETURN candidate.id AS id, "
        "       candidate.name AS name, "
        "       candidate.city AS city, "
        "       candidate.interests AS interests, "
        "       count(DISTINCT mutual) AS mutual_count, "
        "       collect(DISTINCT mutual.name)[0..3] AS sample_mutuals "
        "ORDER BY mutual_count DESC, name, id "
        "LIMIT $limit"
    )
    result = session.run(query, person_id=person_id, limit=limit)
    return [dict(record) for record in result]


# Общая аналитика по сети: топ пользователей, статистика по городам и темам
def get_network_analytics(session):
    top_query = (
        "MATCH (p:Person) "
        "OPTIONAL MATCH (p)-[:FRIEND]-(f:Person) "
        "RETURN p.id AS id, p.name AS name, p.city AS city, p.interests AS interests, count(f) AS friends_count "
        "ORDER BY friends_count DESC, id "
        "LIMIT 5"
    )
    top_connected = session.run(top_query)

    city_query = (
        "MATCH (p:Person) "
        "OPTIONAL MATCH (p)-[:FRIEND]-(f:Person) "
        "WITH p.city AS city, count(DISTINCT p) AS users_count, count(f) AS degree_sum "
        "RETURN city, "
        "       users_count, "
        "       round(toFloat(degree_sum) / users_count, 2) AS avg_friends "
        "ORDER BY users_count DESC"
    )
    city_stats = session.run(city_query)

    topic_query = (
        "MATCH (p:Person) "
        "OPTIONAL MATCH (p)-[:FRIEND]-(f:Person) "
        "WITH p, count(f) AS friends_count "
        "UNWIND p.interests AS topic "
        "RETURN topic, "
        "       count(p) AS users_count, "
        "       round(avg(friends_count), 2) AS avg_friends, "
        "       max(friends_count) AS max_friends "
        "ORDER BY avg_friends DESC, users_count DESC"
    )
    topic_stats = session.run(topic_query)

    return (
        [dict(record) for record in top_connected],
        [dict(record) for record in city_stats],
        [dict(record) for record in topic_stats],
    )
