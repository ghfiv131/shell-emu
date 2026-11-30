# depgraph — визуализатор графа зависимостей пакетов Alpine Linux (вариант 13)

## Общее описание

CLI-приложение для построения графа зависимостей пакетов менеджера
пакетов Alpine Linux (apk). Написано на Python 3 без сторонних
зависимостей; готовые менеджеры пакетов и библиотеки для получения
зависимостей не используются.

Текущее состояние: **этап 1 — минимальный прототип с конфигурацией**.
Приложение читает параметры из CSV-файла, проверяет их и выводит в
формате `ключ=значение`.

## Структура репозитория

| Путь              | Назначение                                     |
|-------------------|------------------------------------------------|
| `src/depgraph/`   | исходный код                                   |
| `tests/`          | модульные тесты (unittest)                     |
| `configs/`        | примеры конфигураций                           |
| `configs/errors/` | конфигурации с ошибками для демонстрации       |
| `testrepos/`      | тестовые репозитории (файлы описания графа)    |
| `scripts/`        | демонстрационные скрипты                       |
| `out/`            | каталог для сгенерированных файлов             |
| `run.sh`          | запуск приложения и тестов                     |

## Функции и настройки

### Запуск

```
./run.sh [-c PATH]
```

`-c`, `--config` — путь к конфигурационному файлу (по умолчанию
`config.csv` в текущем каталоге).

### Конфигурационный файл (CSV)

Первая строка — заголовок `key,value`, далее по одному параметру в
строке. Пустые строки и строки, начинающиеся с `#`, пропускаются.

```csv
key,value
package,curl
repository,https://dl-cdn.alpinelinux.org/alpine/v3.20/main/x86_64
test_mode,false
version,8.14.1-r2
output,out/curl.svg
```

| Параметр     | Описание                                    | Проверка                                                  |
|--------------|---------------------------------------------|-----------------------------------------------------------|
| `package`    | имя анализируемого пакета                   | имя apk; в тестовом режиме — заглавные латинские буквы    |
| `repository` | URL репозитория или путь к тестовому файлу  | `http(s)://` URL; в тестовом режиме — существующий файл   |
| `test_mode`  | режим работы с тестовым репозиторием        | `true/false`, `yes/no`, `on/off`, `1/0`                   |
| `version`    | версия пакета                               | версия apk (`8.14.1-r2`) или `latest`                     |
| `output`     | имя файла с изображением графа              | расширение `.svg`, каталог существует, не каталог         |

### Обработка ошибок

Приложение проверяет файл целиком и выводит **все** найденные ошибки,
после чего завершается с кодом 2:

```
depgraph: configuration error in configs/errors/invalid_real.csv:
  - package: 'cu rl!' is not a valid apk package name
  - repository: 'ftp://example.org/repo' is not an http(s) URL
  - version: 'v8.x' is not a valid version (expected e.g. 8.14.1-r2 or 'latest')
  - output: 'graph.png' must have extension .svg
```

Обнаруживаются: отсутствующий или нечитаемый файл, повреждённый CSV,
нет заголовка, неизвестный или повторяющийся параметр, неверное число
столбцов, отсутствующий параметр, пустое значение, неверное значение
каждого параметра.

| Код | Значение                |
|-----|-------------------------|
| 0   | успешное завершение     |
| 2   | ошибка конфигурации     |

## Сборка и запуск тестов

Сборка не требуется, нужен Python 3.8+.

```sh
./run.sh -c configs/real.csv     # запуск
./run.sh test                    # модульные тесты
sh scripts/demo_config.sh        # демонстрация обработки ошибок
```

Без `run.sh`:

```sh
PYTHONPATH=src python3 -m depgraph -c configs/real.csv
python3 -m unittest discover -s tests -t . -v
```

## Примеры использования

```
$ ./run.sh -c configs/real.csv
package=curl
repository=https://dl-cdn.alpinelinux.org/alpine/v3.20/main/x86_64
test_mode=false
version=8.14.1-r2
output=out/curl.svg
```

```
$ ./run.sh -c configs/errors/invalid_test.csv
depgraph: configuration error in configs/errors/invalid_test.csv:
  - package: 'curl' must consist of capital Latin letters in test mode
  - repository: test repository file 'testrepos/missing.txt' not found
  - output: directory 'no_such_dir' does not exist
```
