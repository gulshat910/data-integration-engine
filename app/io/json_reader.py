import json
import logging
from pathlib import Path
from typing import List
from app.io.base_reader import BaseFileReader
from app.core.models import Transaction
from app.core.exceptions import DataFormatError, ValidationError

logger = logging.getLogger(__name__)


class JSONReader(BaseFileReader):
    """Читатель финансовых отчетов в формате JSON"""

    def validate_file_structure(self) -> bool:
        """Проверяет, что файл содержит список объектов"""
        try:
            with open(self.file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                if not isinstance(data, list):
                    return False
                if data and not isinstance(data[0], dict):
                    return False
                return True
        except json.JSONDecodeError:
            return False
        except Exception:
            return False

    def read(self) -> List[Transaction]:
        """Читает JSON файл и возвращает список валидных транзакций"""
        transactions = []

        try:
            with open(self.file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            if not isinstance(data, list):
                raise DataFormatError("JSON file must contain a list of objects")

            for index, item in enumerate(data):
                try:
                    # Проверка обязательных полей
                    required_fields = {'id', 'amount', 'category', 'date'}
                    if not all(k in item for k in required_fields):
                        raise DataFormatError(
                            f"Missing required fields in item {index}"
                        )

                    # Конвертация типов
                    try:
                        transaction_id = int(item['id'])
                        amount = float(item['amount'])
                    except (ValueError, TypeError) as e:
                        raise ValidationError(
                            f"Item {index}: cannot convert types - {str(e)}"
                        )

                    # Создание транзакции
                    transaction = Transaction(
                        id=transaction_id,
                        amount=amount,
                        category=str(item['category']).strip(),
                        date=str(item['date']).strip()
                    )

                    # Валидация
                    transaction.validate()
                    transactions.append(transaction)

                except (ValidationError, DataFormatError) as e:
                    logger.warning(
                        f"Validation error in {self.file_path.name}, "
                        f"item {index}: {str(e)}"
                    )
                except Exception as e:
                    logger.error(
                        f"Unexpected error in {self.file_path.name}, "
                        f"item {index}: {str(e)}"
                    )

        except json.JSONDecodeError as e:
            raise DataFormatError(
                f"Invalid JSON in file {self.file_path}: {str(e)}"
            )
        except FileNotFoundError:
            raise DataFormatError(f"File not found: {self.file_path}")
        except Exception as e:
            raise DataFormatError(
                f"Cannot read JSON file {self.file_path}: {str(e)}"
            )

        logger.info(
            f"Successfully read {len(transactions)} transactions "
            f"from {self.file_path.name}"
        )
        return transactions