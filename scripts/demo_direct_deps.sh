#!/usr/bin/env sh
# Этап 2: прямые зависимости пакетов из реального репозитория Alpine.
. "$(dirname "$0")/common.sh"

run "curl 8.14.1-r2 (v3.20/main)" configs/real.csv
run "git 2.45.4-r0 (v3.20/main)" configs/git.csv
run "git 2.43.7-r0 из другой ветки (v3.19/main)" configs/git_v319.csv
run "python3, версия latest" configs/python3.csv
run "ошибка: версии нет в репозитории" configs/errors/wrong_version.csv
run "ошибка: пакета нет в репозитории" \
    configs/errors/unknown_package.csv
run "ошибка: репозиторий не найден (HTTP 404)" \
    configs/errors/not_found_url.csv
run "ошибка: URL не является репозиторием apk" \
    configs/errors/not_a_repo.csv
run "ошибка: хост недоступен" configs/errors/bad_host.csv
