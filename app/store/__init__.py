from app.store.quiz.accessor import QuizAccessor
from app.store.database.accessor import PostgresAccessor

class Store:
    def __init__(self, app):
        self.database = PostgresAccessor(app)
        self.quiz = QuizAccessor(app)
