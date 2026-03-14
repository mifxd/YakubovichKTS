import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()

@dataclass
class DbConfig:
    host: str
    port: int
    user: str
    password: str
    name: str

@dataclass
class Config:
    bot_token: str
    db: DbConfig

def setup_config() -> Config:
    return Config(
        bot_token=os.getenv("BOT_TOKEN"),
        db=DbConfig(
            host=os.getenv("DB_HOST", "localhost"),
            port=int(os.getenv("DB_PORT", 5432)),
            user=os.getenv("DB_USER", "postgres"),
            password=os.getenv("DB_PASSWORD", ""),
            name=os.getenv("DB_NAME", "pole_chudes")
        )
    )