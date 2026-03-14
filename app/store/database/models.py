from sqlalchemy import Column, BigInteger, Integer, String, ForeignKey, DateTime, func
from app.store.database.sqlalchemy_base import Base

class UserModel(Base):
    __tablename__ = "users"
    id = Column(BigInteger, primary_key=True)
    user_name = Column(String, nullable=False)
    score = Column(BigInteger, default=0)

class QuestionModel(Base):
    __tablename__ = "questions"
    id = Column(Integer, primary_key=True, autoincrement=True)
    text = Column(String, unique=True, nullable=False)
    answer = Column(String, nullable=False)

class GameModel(Base):
    __tablename__ = "games"
    id = Column(Integer, primary_key=True, autoincrement=True)

    chat_id = Column(BigInteger, nullable=False)
    host_id = Column(BigInteger, nullable=False)

    question_id = Column(Integer, ForeignKey("questions.id"), nullable=True)
    current_mask = Column(String, nullable=True)
    used_letters = Column(String, default="", nullable=False)
    current_player_index = Column(Integer, default=0, nullable=False)
    current_sector = Column(Integer, default=0, nullable=False)
    winner_id = Column(BigInteger, ForeignKey("users.id"), nullable=True)

    # "waiting", "active", "finished"
    status = Column(String, default="waiting", nullable=False, index=True)
    step_status = Column(String, default='spinning')

    last_action_at = Column(DateTime, default=func.now(), onupdate=func.now())

class PlayerModel(Base):
    __tablename__ = "players"
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey("users.id"), nullable=False)
    game_id = Column(Integer, ForeignKey("games.id"), nullable=False)
    order_index = Column(Integer, nullable=True)
    score = Column(BigInteger, default=0, nullable=False)
    effect = Column(String, default="without")
    missed_turns = Column(Integer, default=0, nullable=False)

class AdminModel(Base):
    __tablename__ = "admins"
    id = Column(BigInteger, primary_key=True)