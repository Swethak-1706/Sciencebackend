from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "EduVerse AI Arena API"
    mongo_uri: str = "mongodb://localhost:27017"
    mongo_db_name: str = "eduverse_ai_arena"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


settings = Settings()
