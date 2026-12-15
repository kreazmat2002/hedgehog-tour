from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    db_dsn: str = "postgresql://postgres:postgres@localhost:5432/eg_tour"
    jwt_secret: str = "ezhtur-coursework-secret-key"
    jwt_algorithm: str = "HS256"

    class Config:
        env_file = ".env"


settings = Settings()