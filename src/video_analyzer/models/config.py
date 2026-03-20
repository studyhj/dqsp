from pydantic_settings import BaseSettings
from pydantic import Field


class ProcessingConfig(BaseSettings):
    deepseek_api_key: str = Field(default="", alias="DEEPSEEK_API_KEY")
    whisper_model: str = Field(default="small", alias="WHISPER_MODEL")
    language: str = Field(default="auto", alias="LANGUAGE")
    output_dir: str = Field(default="./output", alias="OUTPUT_DIR")
    segment_duration: int = Field(default=60, alias="SEGMENT_DURATION")
    max_keyframes: int = 20
    deepseek_model: str = "deepseek-chat"

    model_config = {"env_file": ".env", "populate_by_name": True}
