import os

# Параметры подключения
NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "password")

# Параметры генерации социальной сети
USERS_COUNT = 350
AVG_FRIENDS = 8
RANDOM_SEED = 42

# Темы интересов и коэффициент социальной активности
TOPIC_WEIGHTS = {
    "Спорт": 1.6,
    "Путешествия": 1.5,
    "Музыка": 1.3,
    "Кино": 1.1,
    "Игры": 1.0,
    "Кулинария": 0.9,
    "Программирование": 0.7,
    "Книги": 0.6,
}