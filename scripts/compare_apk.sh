#!/usr/bin/env sh
# Этап 5: сравнение с штатным инструментом apk dot.
# Нужен Docker: apk запускается в контейнере alpine:3.20.
. "$(dirname "$0")/common.sh"

# Конфигурация real.csv строит граф curl.
for name in curl git python3; do
    config=$name
    [ "$name" = curl ] && config=real
    echo "================================================================"
    echo "### $name: apk dot vs depgraph"
    ./run.sh -c "configs/$config.csv" > /dev/null || exit 1
    docker run --rm --platform linux/amd64 alpine:3.20 sh -c \
        "apk update -q > /dev/null && apk dot $name" > "out/apk_$name.dot" \
        || exit 1
    python3 scripts/compare_edges.py "out/apk_$name.dot" "out/$name.puml"
    echo
done
