.PHONY: install test lint clean build dist

install:
	pip install -e ".[dev]"

test:
	pytest tests/ -v

lint:
	flake8 src/ tests/
	black --check src/ tests/

format:
	black src/ tests/

clean:
	rm -rf build/ dist/ *.egg-info/
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete

build: clean
	python -m build

dist: build
	twine check dist/*

init-demo:
	whu-thesis init demo-thesis

health-demo:
	whu-thesis health demo-thesis/thesis.md

convert-demo:
	whu-thesis build demo-thesis/thesis.md -o demo-thesis/thesis.docx
