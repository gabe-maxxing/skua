DUNE ?= dune
PYTHON ?= python3
AUDIT_ARGS ?=
MATRIX_ARGS ?=
AUDIT_OUT ?= bench/out
PUBLIC_OUT ?= bench/evidence/public-checks-replay

.PHONY: all build test test_invariants audit-export audit-matrix audit-verify public-checks clean

all: build

build:
	$(DUNE) build --profile release

test_invariants:
	$(DUNE) build --profile release test/test_invariants.exe
	_build/default/test/test_invariants.exe --json

test: build
	$(DUNE) runtest --profile release
	$(PYTHON) -m unittest discover -s bench -p 'test_*.py'
	$(PYTHON) -m unittest discover -s test -p 'test_*.py'

audit-export:
	$(DUNE) clean
	$(DUNE) build --profile release
	cp _build/log _build/skua-audit-build.log
	_build/default/test/test_invariants.exe --json
	$(PYTHON) bench/run_audit.py $(AUDIT_ARGS)

audit-matrix: build
	$(PYTHON) bench/run_matrix.py $(MATRIX_ARGS)

audit-verify:
	$(PYTHON) bench/verify_audit.py --summary $(AUDIT_OUT)/summary.json

public-checks: build
	$(PYTHON) bench/public_checks.py --output $(PUBLIC_OUT)

clean:
	$(DUNE) clean
