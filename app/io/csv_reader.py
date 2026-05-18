import csv
import logging
from pathlib import Path
from typing import List
from app.io.base_reader import BaseFileReader
from app.core.models import Transaction
from app.core.exceptions import DataFormatError, ValidationError

logger = logging.getLogger(__name__)


class CSVReader(BaseFileReader):
    """Читатель финансовых отчетов в формате CSV"""

    def validate_file_structure(self) -> bool:
        """Проверяет, что файл содержит правильные заголовки"""
        try:
            with open(self.file_path, 'r', encoding='utf-8') as f:
                reader = csv.reader(f)
                headers = next(reader)
                required_headers = {'id', 'amount', 'category', 'date'}
                return required_headers.issubset(set(headers))
        except Exception:
            return False

    def read(self) -> List[Transaction]:
        """Читает CSV файл и возвращает список валидных транзакций"""
        transactions = []

        try:
            with open(self.file_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)

                for row_num, row in enumerate(reader, start=2):
                    try:
                        # Проверка обязательных полей
                        if not all(k in row for k in ['id', 'amount', 'category', 'date']):
                            raise DataFormatError(
                                f"Missing required fields in row {row_num}"
                            )

                        # Конвертация типов
                        try:
                            transaction_id = int(row['id'])
                            amount = float(row['amount'])
                        except (ValueError, TypeError) as e:
                            raise ValidationError(
                                f"Row {row_num}: cannot convert types - {str(e)}"
                            )

                        # Создание транзакции
                        transaction = Transaction(
                            id=transaction_id,
                            amount=amount,
                            category=row['category'].strip(),
                            date=row['date'].strip()
                        )

                        # Валидация
                        transaction.validate()
                        transactions.append(transaction)

                    except (ValidationError, DataFormatError) as e:
                        logger.warning(
                            f"Validation error in {self.file_path.name}, "
                            f"row {row_num}: {str(e)}"
                        )
                    except Exception as e:
                        logger.error(
                            f"Unexpected error in {self.file_path.name}, "
                            f"row {row_num}: {str(e)}"
                        )

        except FileNotFoundError:
            raise DataFormatError(f"File not found: {self.file_path}")
        except Exception as e:
            raise DataFormatError(
                f"Cannot read CSV file {self.file_path}: {str(e)}"
            )

        logger.info(
            f"Successfully read {len(transactions)} transactions "
            f"from {self.file_path.name}"
        )
        return transactions