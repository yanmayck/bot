from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path


def find_env_file():
    current = Path(__file__).resolve().parent
    for _ in range(5):
        env_path = current / ".env"
        if env_path.exists():
            return str(env_path)
        current = current.parent
    return ".env"


# Diretório raiz do projeto (bot/)
PROJECT_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=find_env_file(), env_ignore_empty=True, extra="ignore"
    )
    GEMINI_API_KEY: str 
    # Caminhos do Chrome
    CHROME_DATA_PATH: str = str(PROJECT_ROOT / "chrome_profiles")
    CHROME_BOT_PROFILE: str = "BotProfile"

    # Banco de dados SQLite
    DB_PATH: str = str(PROJECT_ROOT / "data" / "bot_data.db")