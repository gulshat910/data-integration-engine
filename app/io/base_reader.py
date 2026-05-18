from abc import ABC, abstractmethod
from pathlib import Path
from typing import List
from app.core.models import Transaction


class BaseFileReader(ABC):
    """Абстрактный базовый класс для чтения файлов"""

    def __init__(self, file_path: Path):
        self.file_path = file_path

    @abstractmethod
    def read(self) -> List[Transaction]:
        """Читает файл и возвращает список транзакций"""
        pass

    @abstractmethod
    def validate_file_structure(self) -> bool:
        """Проверяет структуру файла перед чтением"""
        pass