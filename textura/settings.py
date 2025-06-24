from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="TEXTURA_", case_sensitive=False)

    # Default chunk size for text processing
    chunk_size: int = Field(
        default=1024, description="Default chunk size for text processing."
    )

    # Default max tokens for LLM requests (example, adjust as needed)
    llm_max_tokens: int = Field(
        default=256, description="Default max tokens for LLM requests."
    )

    # Default max tokens for LLM requests in test environments/specific test cases.
    llm_max_tokens_test: int = Field(
        default=30,
        description="Default max tokens for LLM requests in test environments/specific test cases.",
    )

    # Add other settings here as they are identified


# Single instance of settings to be used throughout the application
settings = Settings()
