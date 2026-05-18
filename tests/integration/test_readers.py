import json
import pytest
from pathlib import Path
from unittest.mock import patch

from app.io.csv_reader import CSVReader
from app.io.json_reader import JSONReader
from app.services.validator import TransactionValidator
from app.services.aggregator import TransactionAggregator
from app.core.models import Transaction
from app.core.exceptions import DataFormatError


class TestCSVReaderIntegration:
    """Integration-тесты: CSV Reader"""

    def test_csv_with_mixed_data(self, tmp_path):
        """Тест: 1 хорошая + 2 плохие строки → только 1 запись"""
        csv_file = tmp_path / "test.csv"
        csv_file.write_text(
            "id,amount,category,date\n"
            "1,100.50,food,2024-01-15\n"
            "2,-50.00,transport,2024-01-16\n"
            "3,invalid,utilities,2024-01-17\n"
        )

        reader = CSVReader(csv_file)
        transactions = reader.read()

        assert len(transactions) == 1
        assert transactions[0].id == 1
        assert transactions[0].amount == 100.50

    def test_empty_csv(self, tmp_path):
        """Тест: пустой CSV"""
        csv_file = tmp_path / "empty.csv"
        csv_file.write_text("id,amount,category,date\n")

        reader = CSVReader(csv_file)
        transactions = reader.read()

        assert len(transactions) == 0

    def test_csv_structure_valid(self, tmp_path):
        """Тест: правильная структура CSV"""
        csv_file = tmp_path / "valid.csv"
        csv_file.write_text(
            "id,amount,category,date\n"
            "1,100.0,food,2024-01-15\n"
        )

        reader = CSVReader(csv_file)
        assert reader.validate_file_structure() is True

    def test_csv_structure_invalid(self, tmp_path):
        """Тест: неправильная структура CSV"""
        csv_file = tmp_path / "invalid.csv"
        csv_file.write_text("wrong,headers\n1,2,3\n")

        reader = CSVReader(csv_file)
        assert reader.validate_file_structure() is False


class TestJSONReaderIntegration:
    """Integration-тесты: JSON Reader"""

    def test_json_with_mixed_data(self, tmp_path):
        """Тест: JSON с правильными и неправильными записями"""
        import json
        json_file = tmp_path / "test.json"
        json_file.write_text(json.dumps([
            {
                "id": 1, "amount": 100.50,
                "category": "food", "date": "2024-01-15"
            },
            {
                "id": 2, "amount": -75.00,
                "category": "transport", "date": "2024-01-16"
            },
            {
                "id": 3, "amount": "corrupted",
                "category": "utilities", "date": "2024-01-17"
            },
        ]))

        reader = JSONReader(json_file)
        transactions = reader.read()

        assert len(transactions) == 1
        assert transactions[0].id == 1

    def test_broken_json(self, tmp_path):
        """Тест: битый JSON → DataFormatError"""
        json_file = tmp_path / "broken.json"
        json_file.write_text("{это не json}")

        reader = JSONReader(json_file)

        with pytest.raises(DataFormatError):
            reader.read()

    def test_json_not_array(self, tmp_path):
        """Тест: JSON не массив → DataFormatError"""
        import json
        json_file = tmp_path / "object.json"
        json_file.write_text(json.dumps({"id": 1}))

        reader = JSONReader(json_file)

        with pytest.raises(DataFormatError):
            reader.read()


class TestValidatorIntegration:
    """Integration-тесты: Validator"""

    def test_check_duplicates(self):
        """Тест: удаление дубликатов"""
        validator = TransactionValidator()
        transactions = [
            Transaction(
                id=1, amount=100.0,
                category="food", date="2024-01-15"
            ),
            Transaction(
                id=2, amount=200.0,
                category="transport", date="2024-01-16"
            ),
            Transaction(
                id=1, amount=300.0,
                category="food", date="2024-01-17"
            ),
        ]

        result = validator.check_duplicates(transactions)

        assert len(result) == 2
        assert result[0].amount == 100.0

    def test_no_duplicates(self, sample_transactions):
        """Тест: нет дубликатов → список не меняется"""
        validator = TransactionValidator()
        result = validator.check_duplicates(sample_transactions)

        assert len(result) == len(sample_transactions)


class TestAggregatorIntegration:
    """Integration-тесты: Aggregator"""

    def test_aggregate_by_category(self, sample_transactions):
        """Тест: группировка по категориям"""
        aggregator = TransactionAggregator()
        result = aggregator.aggregate_by_category(sample_transactions)

        assert "food" in result
        assert "transport" in result
        assert result["food"]["total_amount"] == 300.0
        assert result["food"]["count"] == 2
        assert result["transport"]["total_amount"] == 150.0
        assert result["transport"]["count"] == 1

    def test_save_results(self, tmp_path):
        """Тест: сохранение результата"""
        aggregator = TransactionAggregator()
        output = tmp_path / "result.json"
        data = {
            "food": {
                "total_amount": 100.0,
                "count": 1,
                "transactions": []
            }
        }

        aggregator.save_results(data, output)

        assert output.exists()
        with open(output) as f:
            saved = json.load(f)
        assert saved == data

    def test_save_atomic_write(self, tmp_path):
        """Тест: временный файл удаляется после сохранения"""
        aggregator = TransactionAggregator()
        output = tmp_path / "result.json"
        temp_file = tmp_path / "result.json.tmp"
        data = {"test": "data"}

        aggregator.save_results(data, output)

        assert not temp_file.exists()
        assert output.exists()


class TestMocking:
    """Mock-тесты: имитация системных ошибок"""

    @patch("builtins.open", side_effect=PermissionError("Read-only"))
    def test_save_permission_denied(self, mock_open):
        """Mock-тест: защищённый от записи диск"""
        aggregator = TransactionAggregator()

        with pytest.raises(PermissionError):
            aggregator.save_results(
                {"test": "data"},
                Path("result.json")
            )
