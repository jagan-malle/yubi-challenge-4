.PHONY: run test audit benchmark

run: test audit benchmark

test:
	pytest -v

audit:
	python -m main --input data/sample_calls.jsonl

benchmark:
	python -m benchmarks.run_benchmarks
