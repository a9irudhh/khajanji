# App configuration and environment variables placeholder

import os

class Settings:
    # Example settings
    DB_URL: str = os.getenv('DB_URL', 'postgresql://user:pass@localhost:5432/fintrack')
    LLM_API_KEY: str = os.getenv('LLM_API_KEY', '')
    # Add more as needed

settings = Settings()
