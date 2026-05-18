import pytest
from app.core.models import Transaction


@pytest.fixture
def valid_transaction():
    """Фикстура: одна правильная транзакция"""
    return Transaction(
        id=1,
        amount=100.0,
        category="food",
        date="2024-01-15"
    )


@pytest.fixture
def sample_transactions():
    """Фикстура: набор транзакций для тестов агрегации"""
    return [
        Transaction(id=1, amount=100.0, category="food", date="2024-01-15"),
        Transaction(id=2, amount=200.0, category="food", date="2024-01-16"),
        Transaction(id=3, amount=150.0, category="transport", date="2024-01-17"),
    ]