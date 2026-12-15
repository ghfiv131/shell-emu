#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
command -v mvn >/dev/null || { echo 'Maven is required' >&2; exit 1; }
mkdir -p output
for spec in 'junit junit junit 4.13.2' \
    'hamcrest org.hamcrest hamcrest-core 1.3' \
    'lang org.apache.commons commons-lang3 3.14.0'; do
    set -- $spec
    cat > output/compare-pom.xml <<POM
<project xmlns="http://maven.apache.org/POM/4.0.0">
  <modelVersion>4.0.0</modelVersion>
  <groupId>demo</groupId><artifactId>compare</artifactId><version>1</version>
  <dependencies><dependency><groupId>$2</groupId><artifactId>$3</artifactId>
    <version>$4</version></dependency></dependencies>
</project>
POM
    echo "=== $1: own graph / own order ==="
    ./run.sh -c "configs/$1.toml" --mode graph
    ./run.sh -c "configs/$1.toml" --mode order
    echo '=== Maven dependency:tree / dependency:resolve ==='
    mvn -B -f output/compare-pom.xml dependency:tree -Dscope=runtime
    mvn -B -f output/compare-pom.xml dependency:resolve -DincludeScope=runtime
 done
