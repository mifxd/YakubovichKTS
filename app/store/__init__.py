from app.store.quiz.accessor import QuizAccessor
from app.store.database.accessor import PostgresAccessor
from app.store.bot.state_accessor import StateAccessor

class Store:
    def __init__(self, app):
        self.database = PostgresAccessor(app)
        self.quiz = QuizAccessor(app)
        self.states = StateAccessor(app)