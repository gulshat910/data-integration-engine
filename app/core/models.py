"""Модели данных для финансовых транзакций"""
from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class Transaction:
    """Модель финансовой транзакции"""
    id: int
    amount: float
    category: str
    date: str

    def validate(self) -> None:
        """Базовая валидация транзакции"""
        from app.core.exceptions import ValidationError

        if self.amount <= 0:
            raise ValidationError(
                f"Transaction {self.id}: amount must be positive, got {self.amount}"
            )

        if not self.category or not isinstance(self.category, str):
            raise ValidationError(
                f"Transaction {self.id}: invalid category '{self.category}'"
            )

        # Проверка даты
        try:
            datetime.strptime(self.date, '%Y-%m-%d')
        except ValueError:
            raise ValidationError(
                f"Transaction {self.id}: invalid date format '{self.date}'"
            )