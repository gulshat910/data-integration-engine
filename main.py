import logging
import sys
from pathlib import Path
from typing import List, Dict, Type
from collections import Counter

from app.io.csv_reader import CSVReader
from app.io.json_reader import JSONReader
from app.io.base_reader import BaseFileReader
from app.services.validator import TransactionValidator
from app.services.aggregator import TransactionAggregator
from app.core.exceptions import BaseAppError, DataFormatError

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('app.log', encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)


class DataIntegrationEngine:

    def __init__(self):
        # Registry Pattern: словарь обработчиков по расширениям
        self.reader_registry: Dict[str, Type[BaseFileReader]] = {
            '.csv': CSVReader,
            '.json': JSONReader,
        }

        self.validator = TransactionValidator()
        self.aggregator = TransactionAggregator()

        # Расширенная статистика обработки
        self.stats = {
            'total_files': 0,
            'successful_files': 0,
            'partially_successful_files': 0,
            'failed_files': 0,
            'total_records_read': 0,
            'valid_records': 0,
            'invalid_records': 0,
            'errors': [],
            'error_types': Counter()
        }

    def get_reader(self, file_path: Path) -> BaseFileReader:
        extension = file_path.suffix.lower()

        if extension not in self.reader_registry:
            raise DataFormatError(
                f"Unsupported file format: {extension} "
                f"(supported: {list(self.reader_registry.keys())})"
            )

        reader_class = self.reader_registry[extension]
        return reader_class(file_path)

    def process_file(self, file_path: Path) -> List:
        file_has_errors = False

        try:
            logger.info(f"Обработка файла: {file_path.name}")

            # Получаем reader через registry
            reader = self.get_reader(file_path)

            # Проверяем структуру файла
            if not reader.validate_file_structure():
                raise DataFormatError(
                    f"Неверная структура файла: {file_path.name}"
                )

            # Читаем транзакции
            transactions = reader.read()

            # Анализируем количество успешных записей
            if len(transactions) == 0 and self.stats['total_files'] > 0:
                file_has_errors = True

            if file_has_errors:
                self.stats['partially_successful_files'] += 1
            else:
                self.stats['successful_files'] += 1

            self.stats['valid_records'] += len(transactions)

            return transactions

        except BaseAppError as e:
            error_msg = f"Ошибка в файле {file_path.name}: {str(e)}"
            logger.error(error_msg)
            self.stats['errors'].append(error_msg)
            self.stats['error_types'][type(e).__name__] += 1
            self.stats['failed_files'] += 1
            return []
        except Exception as e:
            error_msg = f"Oшибка в файле {file_path.name}: {str(e)}"
            logger.error(error_msg, exc_info=True)
            self.stats['errors'].append(error_msg)
            self.stats['error_types']['UnexpectedError'] += 1
            self.stats['failed_files'] += 1
            return []

    def scan_directory(self, directory: Path) -> List[Path]:
        if not directory.exists():
            raise DataFormatError(f"Директория не найдена: {directory}")

        if not directory.is_dir():
            raise DataFormatError(f"Путь не является директорией: {directory}")

        # Собираем только файлы с поддерживаемыми расширениями
        supported_extensions = tuple(self.reader_registry.keys())
        files = [
            f for f in directory.iterdir()
            if f.is_file() and f.suffix.lower() in supported_extensions
        ]

        # Также логируем файлы с неподдерживаемыми расширениями
        unsupported_files = [
            f for f in directory.iterdir()
            if f.is_file() and f.suffix.lower() not in supported_extensions
        ]

        if unsupported_files:
            logger.warning(
                f"Файлы с неподдерживаемыми форматами: "
                f"{len(unsupported_files)}"
            )
            for f in unsupported_files:
                logger.warning(f"  - {f.name} ({f.suffix})")

        logger.info(
            f"Найдено файлов с поддерживаемыми форматами: {len(files)} "
            f"в {directory}"
        )
        return sorted(files)

    def run(self, data_directory: str = "data") -> None:
        try:
            logger.info("Запуск Data Integration Engine")

            data_path = Path(data_directory)

            # Сканируем директорию
            files = self.scan_directory(data_path)
            self.stats['total_files'] = len(files)

            if not files:
                logger.warning("Нет файлов для обработки")
                return

            # Обрабатываем каждый файл
            all_transactions = []
            for file_path in files:
                transactions = self.process_file(file_path)
                all_transactions.extend(transactions)

            self.stats['total_records_read'] = len(all_transactions)

            # Валидация целостности данных
            logger.info(f"Всего собрано транзакций: {len(all_transactions)}")

            # Дополнительная проверка на подозрительные категории
            suspicious_categories = self.check_suspicious_categories(
                all_transactions
            )

            unique_transactions = self.validator.check_duplicates(
                all_transactions
            )
            self.stats['invalid_records'] = (
                    self.stats['total_records_read'] - len(unique_transactions)
            )

            # Агрегация данных
            if unique_transactions:
                aggregated = self.aggregator.aggregate_by_category(
                    unique_transactions
                )

                # Добавляем метаданные в результат
                result = {
                    "metadata": {
                        "processed_at": self.stats['total_files'],
                        "successful_files": self.stats['successful_files'],
                        "partially_successful_files": (
                           self.stats['partially_successful_files']
                        ),
                        "failed_files": self.stats['failed_files'],
                        "total_transactions": len(unique_transactions),
                        "suspicious_categories": suspicious_categories
                    },
                    "data": aggregated
                }

                self.aggregator.save_results(result, Path("result.json"))
            else:
                logger.warning("Нет валидных транзакций для агрегации")
                self.aggregator.save_results(
                    {"metadata": {}, "data": {}},
                    Path("result.json")
                )

            # Вывод отчета
            self.print_report()

        except Exception as e:
            logger.critical(f"Критическая ошибка: {str(e)}", exc_info=True)
            sys.exit(1)

    def check_suspicious_categories(self, transactions: List) -> List[str]:
        currency_codes = {'USD', 'EUR', 'RUB', 'GBP', 'JPY', 'CNY'}
        suspicious = []

        for t in transactions:
            if hasattr(t, 'category') and t.category.upper() in currency_codes:
                suspicious.append(
                    f"Возможный код валюты вместо категории: "
                    f"'{t.category}' в транзакции {t.id}"
                )

        if suspicious:
            logger.warning(
                f"Найдено подозрительных категорий: {len(suspicious)}"
            )

        return suspicious

    def print_report(self) -> None:
        logger.info("ОТЧЕТ ОБ ОБРАБОТКЕ")
        logger.info(f"Всего обработано файлов: {self.stats['total_files']}")
        logger.info(f"Успешно: {self.stats['successful_files']}")
        logger.info(
            f"Частично успешно (с ошибками в записях): "
            f"{self.stats['partially_successful_files']}"
        )
        logger.info(f"Провалено: {self.stats['failed_files']}")
        logger.info(
            f"Всего прочитано записей: "
            f"{self.stats['total_records_read']}"
        )
        logger.info(f"Валидных записей: {self.stats['valid_records']}")
        logger.info(
            f"Невалидных/дублирующихся записей: "
            f"{self.stats['invalid_records']}"
        )

        if self.stats['errors']:
            logger.info("Обнаруженные ошибки:")
            for i, error in enumerate(self.stats['errors'], 1):
                logger.info(f"  {i}. {error}")

            logger.info("Распределение типов ошибок:")
            for error_type, count in self.stats['error_types'].most_common():
                logger.info(f"  - {error_type}: {count}")
        else:
            logger.info("Критических ошибок не обнаружено")

        # Выводим также в stdout для удобства
        print("\nDATA INTEGRATION ENGINE - ОТЧЕТ О ВЫПОЛНЕНИИ")
        print(f"Обработано файлов: {self.stats['total_files']}")
        print(f"Успешно (без ошибок): {self.stats['successful_files']}")
        print(
            f"Частично успешно (с ошибками в записях): "
            f"{self.stats['partially_successful_files']}"
        )
        print(f"Провалено: {self.stats['failed_files']}")
        print("\nСтатистика записей:")
        print(f"   Всего прочитано: {self.stats['total_records_read']}")
        print(f"   Валидных: {self.stats['valid_records']}")
        print(f"   Отклонено: {self.stats['invalid_records']}")

        if self.stats['errors']:
            print(f"\nОшибки ({len(self.stats['errors'])}):")
            for i, error in enumerate(self.stats['errors'], 1):
                print(f"   {i}. {error}")

        print("\nРезультат сохранен в result.json")
        print("Детальный лог в app.log\n")


def main():
    """Точка входа в приложение"""
    try:
        engine = DataIntegrationEngine()
        engine.run(data_directory="data")
    except KeyboardInterrupt:
        logger.info("Процесс прерван пользователем")
        print("\nПроцесс прерван пользователем")
        sys.exit(0)
    except Exception as e:
        logger.critical(f"Критическая ошибка: {str(e)}", exc_info=True)
        print(f"\nКритическая ошибка: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()
