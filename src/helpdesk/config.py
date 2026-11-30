"""Настройки приложения."""

from functools import lru_cache

from pydantic import BaseModel


class Settings(BaseModel):
    """Параметры пагинации по умолчанию и её верхняя граница."""

    default_page_size: int = 5
    max_page_size: int = 20


@lru_cache
def get_settings() -> Settings:
    """Вернуть настройки (кешируются, читаются один раз на процесс)."""
    return Settings()
