DUNE ?= dune
PYTHON ?= python3
AUDIT_ARGS ?=

.PHONY: all build test test_invariants audit-export clean

all: build

build:
	$(DUNE) build --profile release

test_invariants:
	$(DUNE) build --profile release test/test_invariants.exe
	_build/default/test/test_invariants.exe --json

test: build
	$(DUNE) runtest --profile release
	$(PYTHON) -m unittest discover -s bench -p 'test_audit.py'
	$(PYTHON) -m unittest discover -s test -p 'test_uci.py'

audit-export:
	$(DUNE) clean
	$(DUNE) build --profile release
	cp _build/log _build/skua-audit-build.log
	_build/default/test/test_invariants.exe --json
	$(PYTHON) bench/run_audit.py $(AUDIT_ARGS)

clean:
	$(DUNE) clean
