import pytest
from app.core.models import Transaction
from app.core.exceptions import ValidationError


class TestTransactionValidation:
    """Unit-тесты: валидация транзакций"""

    @pytest.mark.parametrize("amount,expected", [
        (0.01, True),
        (1.0, True),
        (100.50, True),
        (999999.99, True),
        (0, False),
        (-0.01, False),
        (-1.0, False),
        (-999999.99, False),
    ])
    def test_amount_validation(self, amount, expected):
        """Параметризованный тест: граничные значения сумм"""
        t = Transaction(
            id=1,
            amount=amount,
            category="food",
            date="2024-01-15"
        )

        if expected:
            t.validate()
        else:
            with pytest.raises(ValidationError):
                t.validate()

    @pytest.mark.parametrize("date_str,expected", [
        ("2024-01-15", True),
        ("2024-12-31", True),
        ("2024-02-29", True),
        ("invalid-date", False),
        ("15-01-2024", False),
        ("2024/01/15", False),
        ("", False),
        ("2024-13-01", False),
        ("2024-01-32", False),
    ])
    def test_date_validation(self, date_str, expected):
        """Параметризованный тест: форматы дат"""
        t = Transaction(
            id=1,
            amount=100.0,
            category="food",
            date=date_str
        )

        if expected:
            t.validate()
        else:
            with pytest.raises(ValidationError):
                t.validate()

    @pytest.mark.parametrize("category,expected", [
        ("food", True),
        ("transport", True),
        ("utilities", True),
        ("", False),
    ])
    def test_category_validation(self, category, expected):
        """Параметризованный тест: категории"""
        t = Transaction(
            id=1,
            amount=100.0,
            category=category,
            date="2024-01-15"
        )

        if expected:
            t.validate()
        else:
            with pytest.raises(ValidationError):
                t.validate()

    def test_create_valid_transaction(self, valid_transaction):
        """Тест: создание валидной транзакции"""
        assert valid_transaction.id == 1
        assert valid_transaction.amount == 100.0
        assert valid_transaction.category == "food"
        assert valid_transaction.date == "2024-01-15"

    def test_invalid_id_type_no_index_error(self):
        """Тест: мусор на входе не вызывает IndexError"""
        try:
            Transaction(
                id="abc",
                amount=100.0,
                category="food",
                date="2024-01-15"
            )
        except Exception as e:
            assert not isinstance(e, IndexError)
