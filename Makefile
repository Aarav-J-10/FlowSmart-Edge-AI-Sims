PYTHON ?= python
SUITE ?= standard
WORKERS ?= 2
.PHONY: setup smoke test reproduce-baseline calibrate tune evaluate-frozen analyse figures report standard full verify replay pilot sensitivity
setup:
	$(PYTHON) -m pip install -r requirements.lock
smoke:
	$(PYTHON) -m flowsmart smoke --workers $(WORKERS)
test:
	$(PYTHON) -m unittest discover -s tests -v
reproduce-baseline:
	$(PYTHON) -m flowsmart.legacy
	$(PYTHON) scripts/legacy.py quick
calibrate:
	$(PYTHON) scripts/legacy.py calibrate
pilot tune sensitivity:
	$(PYTHON) -m flowsmart $@ --suite $(SUITE)
standard full:
	$(PYTHON) -m flowsmart $@ --workers $(WORKERS)
evaluate-frozen:
	$(PYTHON) -m flowsmart evaluate-frozen --suite $(SUITE) --workers $(WORKERS) --fresh
analyse figures report verify replay:
	$(PYTHON) -m flowsmart $@ --suite $(SUITE)
