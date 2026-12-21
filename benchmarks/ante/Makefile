# Usage: make build|test|bench|clean [ANTE=/path/to/ante] [ANTE_STDLIB_DIR=/path/to/stdlib]

ROOT := $(abspath $(dir $(lastword $(MAKEFILE_LIST)))/../..)

# The compiler to build with. Defaults to the frozen baseline snapshot.
ANTE ?= $(ROOT)/.tools/ante-baseline/ante
ANTE_BIN := $(if $(findstring /,$(ANTE)),$(abspath $(ANTE)),$(ANTE))

# Uses the stdlib next to the compiler if there is one, unless ANTE_STDLIB_DIR is already set.
# Left unset otherwise, so the compiler falls back to the stdlib path it was built with.
ifndef ANTE_STDLIB_DIR
  ifneq ($(wildcard $(dir $(ANTE_BIN))stdlib/src),)
    ANTE_STDLIB_DIR := $(dir $(ANTE_BIN))stdlib
  endif
endif
ifdef ANTE_STDLIB_DIR
  export ANTE_STDLIB_DIR
endif

# `--release` alone is -O2 with monomorphized generics; `--build` writes ./main without running it
ANTE_FLAGS ?= --release -O 3 --backend llvm

COMPILE = $(ANTE_BIN) $(ANTE_FLAGS) --build main.an

bench: build
	hyperfine --export-csv results.csv \
		'countdown/main 200000000' \
		'fibonacci_recursive/main 42' \
		'product_early/main 100000' \
		'iterator/main 40000000' \
		'generator/main 25' \
		'parsing_dollars/main 20000' \
		'resume_nontail/main 20000' \
		'handler_sieve/main 60000'

test: build
	cd countdown ; ./main 5 > actual ; echo 0 > expected ; diff expected actual
	cd fibonacci_recursive ; ./main 5 > actual ; echo 5 > expected ; diff expected actual
	cd product_early ; ./main 5 > actual ; echo 0 > expected ; diff expected actual
	cd iterator ; ./main 5 > actual ; echo 15 > expected ; diff expected actual
	cd generator ; ./main 5 > actual ; echo 57 > expected ; diff expected actual
	cd parsing_dollars ; ./main 10 > actual ; echo 55 > expected ; diff expected actual
	cd resume_nontail ; ./main 5 > actual ; echo 37 > expected ; diff expected actual
	cd handler_sieve ; ./main 10 > actual ; echo 17 > expected ; diff expected actual

build:
	cd countdown ; $(COMPILE)
	cd fibonacci_recursive ; $(COMPILE)
	cd product_early ; $(COMPILE)
	cd iterator ; $(COMPILE)
	cd generator ; $(COMPILE)
	cd parsing_dollars ; $(COMPILE)
	cd resume_nontail ; $(COMPILE)
	cd handler_sieve ; $(COMPILE)

clean:
	-rm */main
	-rm */expected
	-rm */actual
	-rm results.csv
