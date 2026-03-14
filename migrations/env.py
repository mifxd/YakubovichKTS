from logging.config import fileConfig
from sqlalchemy import engine_from_config, pool
from alembic import context

# 1. Импортируем твой конфиг и базу
from app.base.config import setup_config
from app.store.database.sqlalchemy_base import Base
# ВАЖНО: Импортируй здесь ВСЕ свои модели, чтобы Alembic их увидел
from app.store.database.models import UserModel, QuestionModel, GameModel, PlayerModel

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# 2. Указываем метаданные моделей
target_metadata = Base.metadata

# 3. Формируем URL из твоего setup_config
app_config = setup_config()
db_url = f"postgresql://{app_config.db.user}:{app_config.db.password}@{app_config.db.host}:{app_config.db.port}/{app_config.db.name}"

def run_migrations_online() -> None:
    # Переопределяем URL подключения динамически
    connectable = engine_from_config(
        {"sqlalchemy.url": db_url}, # Используем наш URL
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True # Чтобы он замечал изменение типов данных
        )

        with context.begin_transaction():
            context.run_migrations()

# Вызов функции зависит от режима (в env.py обычно есть условия для offline)
if context.is_offline_mode():
    # Реализуй по аналогии, если нужно, но обычно хватает online
    pass
else:
    run_migrations_online()