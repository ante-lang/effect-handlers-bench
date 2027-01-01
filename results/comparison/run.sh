#!/bin/sh
# Times the upstream benchmarks Ante implements, for every system that builds natively on this machine.
# Usage: results/comparison/run.sh
# Needs `hyperfine` on the PATH, and `java` as well once the Flix benchmarks are built.
cd "$(dirname "$0")/../../benchmarks" || exit 1
command -v hyperfine > /dev/null || { echo "$0: hyperfine is not on the PATH" >&2; exit 1; }
# Flix's `main` scripts run `java`. macOS has a `java` which only fails when no JDK is installed, so this runs it.
if [ -x flix/countdown/main ] && ! java -version > /dev/null 2>&1; then
    echo "$0: no working java on the PATH, which the Flix benchmarks need" >&2; exit 1
fi
OUT=../results/comparison
run() {
    name=$1; arg=$2; runs=${3:-10}
    set --
    for sys in ante koka effekt ocaml libmpeff flix; do
        [ -x "$sys/$name/main" ] && set -- "$@" -n "$sys" "$sys/$name/main $arg"
    done
    hyperfine --warmup 1 --min-runs "$runs" --export-json "$OUT/$name.json" "$@"
}
# Flix takes over half a minute per run here
run countdown 200000000 5
run fibonacci_recursive 42
run product_early 100000
run iterator 40000000
run generator 25
run parsing_dollars 20000
run resume_nontail 20000
# libmpeff takes about a minute per run here
run handler_sieve 60000 5
