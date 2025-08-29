from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # Database
    database_url: str = "sqlite:///./yourbud.db"
    redis_url: str = "redis://localhost:6379/0"
    
    # API Keys
    anthropic_api_key: Optional[str] = None
    whatsapp_access_token: Optional[str] = None
    whatsapp_verify_token: Optional[str] = None
    woocommerce_consumer_key: Optional[str] = None
    woocommerce_consumer_secret: Optional[str] = None
    google_maps_api_key: Optional[str] = None
    leafly_api_key: Optional[str] = None
    
    # Security
    secret_key: str = "your-secret-key-change-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    
    # Environment
    environment: str = "development"
    debug: bool = True
    
    # YourBud Configuration
    yourbud_base_url: str = "https://yourbud.co.za"
    commission_rate: float = 0.15
    
    class Config:
        env_file = ".env"


settings = Settings()