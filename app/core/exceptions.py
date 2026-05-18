class BaseAppError(Exception):
    """Базовое исключение для всех ошибок приложения"""
    pass


class DataFormatError(BaseAppError):
    """Ошибка структуры файла (битый JSON/CSV)"""
    pass


class ValidationError(BaseAppError):
    """Ошибка бизнес-логики (некорректные данные транзакции)"""
    pass


class CurrencyMismatchError(BaseAppError):
    """Несоответствие валют в отчетах"""
    pass


class DuplicateTransactionError(BaseAppError):
    """Обнаружен дубликат транзакции"""
    pass