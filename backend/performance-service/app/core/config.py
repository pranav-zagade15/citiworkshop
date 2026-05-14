import os


class Settings:
    app_name = "ACME Performance Platform"
    jwt_secret = os.getenv("JWT_SECRET", "dev-workshop-secret-change-me")
    jwt_issuer = os.getenv("JWT_ISSUER", "acme-performance-platform")
    jwt_expire_minutes = int(os.getenv("JWT_EXPIRE_MINUTES", "480"))
    postgres_config = (
        f"host={os.getenv('POSTGRES_HOST', 'localhost')} "
        f"port={os.getenv('POSTGRES_PORT', '5432')} "
        f"user={os.getenv('POSTGRES_USER', 'postgres')} "
        f"password={os.getenv('POSTGRES_PASS', 'postgres123')} "
        f"dbname={os.getenv('POSTGRES_NAME', 'postgres')} "
        f"connect_timeout=10"
    )


settings = Settings()
