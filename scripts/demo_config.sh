#!/usr/bin/env sh
# Этап 1: вывод параметров и обработка ошибок конфигурации.
. "$(dirname "$0")/common.sh"

run "корректная конфигурация (реальный репозиторий)" configs/real.csv
run "корректная конфигурация (тестовый репозиторий)" \
    configs/test_simple.csv
run "файл конфигурации не существует" configs/missing.csv
run "повреждённый CSV (незакрытая кавычка)" configs/errors/broken_csv.csv
run "нет строки заголовка" configs/errors/no_header.csv
run "повтор, неизвестный параметр, лишний столбец" \
    configs/errors/bad_rows.csv
run "не заданы параметры" configs/errors/missing_params.csv
run "пустые значения всех параметров" configs/errors/empty_values.csv
run "неверные package, repository, version, output" \
    configs/errors/invalid_real.csv
run "тестовый режим: неверное имя, нет файла, нет каталога" \
    configs/errors/invalid_test.csv
run "неверный test_mode" configs/errors/invalid_mode.csv
