from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "AI Banking Ecosystem"
    secret_key: str = "change-me-in-production-use-env-var"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    database_url: str = "sqlite:///./banking.db"
    otp_expire_seconds: int = 300
    fraud_threshold: float = 0.75
    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    class Config:
        env_file = ".env"


settings = Settings()
