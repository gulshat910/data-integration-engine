"""Валидация и обработка транзакций"""
import logging
from typing import List, Set, Dict
from app.core.models import Transaction

logger = logging.getLogger(__name__)


class TransactionValidator:
    """Валидатор для проверки целостности набора транзакций"""

    def __init__(self):
        self.seen_ids: Set[int] = set()
        self.validation_stats: Dict = {
            'duplicates_removed': 0,
            'total_validated': 0,
            'rejected': 0
        }

    def check_duplicates(self, transactions: List[Transaction]) -> List[Transaction]:
        """
        Проверяет и удаляет дубликаты транзакций.
        Приоритет: первая транзакция сохраняется.
        """
        unique_transactions = []

        for transaction in transactions:
            self.validation_stats['total_validated'] += 1
            if transaction.id not in self.seen_ids:
                self.seen_ids.add(transaction.id)
                unique_transactions.append(transaction)
            else:
                self.validation_stats['duplicates_removed'] += 1
                logger.warning(
                    f"Duplicate transaction ID {transaction.id} found, "
                    f"keeping first occurrence"
                )

        logger.info(f"Removed {self.validation_stats['duplicates_removed']} duplicate transactions")
        return unique_transactions