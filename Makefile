.PHONY: run test demo benchmark
run:
	uvicorn voiceguard.api:app --reload --host 0.0.0.0 --port 8000
test:
	pytest
demo:
	python scripts/run_demo.py
benchmark:
	python scripts/benchmark.py --events 10000
