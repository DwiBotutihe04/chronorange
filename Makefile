.PHONY: test demo attack bench quality assets clean

test:
	python3 -m unittest discover -s tests -v

demo:
	python3 demo.py

attack:
	python3 -m chronorange --attack

bench:
	python3 tools/benchmark.py

quality:
	python3 tools/quality.py

assets:
	python3 tools/render_assets.py

clean:
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
