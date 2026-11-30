#!/usr/bin/env sh
# Этап 3: граф зависимостей (DFS без рекурсии) и циклические зависимости.
. "$(dirname "$0")/common.sh"

echo "########## Тестовый репозиторий ##########"
run "ромб: общая зависимость D" configs/test_simple.csv
run "цикл A -> B -> C -> A" configs/test_cycle.csv
run "пакет зависит сам от себя" configs/test_self_loop.csv
run "несколько циклов" configs/test_multi_cycles.csv
run "большой граф с недостижимыми пакетами" configs/test_complex.csv
run "длинная цепочка" configs/test_chain.csv
run "пакет без зависимостей" configs/test_leaf.csv
run "ошибка: пакета нет в файле" configs/errors/test_unknown_package.csv
run "ошибка: синтаксис файла" configs/errors/test_bad_syntax.csv
run "ошибка: имя не из заглавных букв" configs/errors/test_bad_name.csv
run "ошибка: пакет описан дважды" configs/errors/test_duplicate.csv

echo "########## Реальный репозиторий Alpine ##########"
run "curl" configs/real.csv
run "git" configs/git.csv
