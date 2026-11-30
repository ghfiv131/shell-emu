"""Исключения приложения."""


class DepgraphError(Exception):
    """Ошибка, о которой нужно сообщить пользователю."""


class ConfigError(DepgraphError):
    """Ошибки конфигурационного файла (может содержать несколько)."""

    def __init__(self, errors):
        """Сохранить список сообщений об ошибках ``errors``."""
        super().__init__("; ".join(errors))
        self.errors = list(errors)
