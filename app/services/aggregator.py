"""Агрегация транзакций по категориям"""
import json
import logging
import tempfile
from pathlib import Path
from typing import List, Dict
from app.core.models import Transaction

logger = logging.getLogger(__name__)


class TransactionAggregator:
    """Агрегатор финансовых транзакций"""

    def aggregate_by_category(self, transactions: List[Transaction]) -> Dict:
        """
        Группирует транзакции по категориям и суммирует amount
        """
        result = {}

        for transaction in transactions:
            if transaction.category not in result:
                result[transaction.category] = {
                    'total_amount': 0.0,
                    'count': 0,
                    'transactions': []
                }

            result[transaction.category]['total_amount'] += transaction.amount
            result[transaction.category]['count'] += 1
            result[transaction.category]['transactions'].append({
                'id': transaction.id,
                'amount': transaction.amount,
                'date': transaction.date
            })

        # Округление сумм
        for category in result:
            result[category]['total_amount'] = round(
                result[category]['total_amount'], 2
            )

        logger.info(
            f"Aggregated {len(transactions)} transactions "
            f"into {len(result)} categories"
        )
        return result

    def save_results(self, aggregated_data: Dict, output_path: Path) -> None:
        """
        Сохраняет результаты с гарантией целостности файла.
        Использует технику записи во временный файл с последующим переименованием.
        """
        try:
            # Создаем временный файл в той же директории
            temp_file = output_path.with_suffix('.json.tmp')

            with open(temp_file, 'w', encoding='utf-8') as f:
                json.dump(aggregated_data, f, indent=2, ensure_ascii=False)

            # Атомарное переименование (если поддерживается ОС)
            temp_file.replace(output_path)

            logger.info(f"Results saved to {output_path}")

        except Exception as e:
            logger.error(f"Failed to save results: {str(e)}")
            # Очистка временного файла в случае ошибки
            if temp_file.exists():
                temp_file.unlink()
            raise