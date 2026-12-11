.PHONY: setup verify data test clean

export PYTHONPATH := $(CURDIR)/packages

setup:            ## install the pinned environment (outside the dev container)
	pip install -r requirements.lock
	pip install --no-deps -r requirements-plip.txt

verify:           ## check vendored skills and pinned PDB files
	bash scripts/vendor_skills.sh
	python scripts/fetch_pdb.py --verify

data:             ## instructor: download and pin the PDB files
	python scripts/fetch_pdb.py

test:
	python -m pytest -q

clean:
	rm -rf results .pytest_cache
