#!/usr/bin/env sh
# Этап 5: PlantUML и SVG для трёх пакетов и тестовых репозиториев.
. "$(dirname "$0")/common.sh"

run "curl" configs/real.csv
run "git" configs/git.csv
run "python3" configs/python3.csv
run "тестовый репозиторий с циклом" configs/test_cycle.csv
run "тестовый репозиторий с несколькими циклами" \
    configs/test_multi_cycles.csv
run "обратные зависимости oniguruma" configs/reverse_oniguruma.csv
run "ошибка: неверный адрес сервера PlantUML" \
    configs/errors/bad_plantuml_server.csv
run "ошибка: сервер PlantUML недоступен" \
    configs/errors/plantuml_unreachable.csv
