#!/usr/bin/env sh
# Этап 4: обратные зависимости (кто зависит от заданного пакета).
. "$(dirname "$0")/common.sh"

echo "########## Тестовый репозиторий ##########"
run "ромб: от D зависят B, C и через них A" configs/reverse_simple.csv
run "цикл: обратные зависимости D" configs/reverse_cycle.csv
run "цикл: пакет внутри цикла" configs/reverse_cycle_a.csv
run "несколько циклов" configs/reverse_multi.csv
run "большой граф: кто зависит от ZLIB" configs/reverse_complex.csv
run "от корневого пакета никто не зависит" configs/reverse_root.csv
run "ошибка: неверное значение reverse" \
    configs/errors/test_reverse_bad.csv

echo "########## Реальный репозиторий Alpine ##########"
run "oniguruma" configs/reverse_oniguruma.csv
run "libsodium" configs/reverse_libsodium.csv
run "boost1.82-atomic: циклы в реальном репозитории" \
    configs/reverse_boost1_82_atomic.csv
