.PHONY: help install download patterns corpus preprocess train test package clean all

help:
	@echo "UK Fast Geotag - Makefile commands"
	@echo ""
	@echo "  make install      Встановити залежності"
	@echo "  make download     Завантажити кодифікатор та дані"
	@echo "  make preprocess   Підготувати тренувальний корпус"
	@echo "  make check        Перевірити готовність до тренування"
	@echo "  make train        Натренувати модель"
	@echo "  make test         Протестувати модель"
	@echo "  make package      Запакувати модель"
	@echo "  make clean        Очистити згенеровані файли"
	@echo "  make all          Виконати весь пайплайн"
	@echo ""

install:
	pip install -r requirements.txt
	python -m spacy download uk_core_news_sm || true

download:
	python scripts/01_codifier_parser.py --download

patterns:
	python scripts/01_codifier_parser.py

corpus:
	python scripts/02_data_converter.py

preprocess: patterns corpus
	@echo "✓ Препроцесинг завершено"
	@python scripts/check_setup.py || exit 1

check:
	@python scripts/check_setup.py

train: check
	python -m spacy train configs/config.cfg \
		--output training/ \
		--paths.train corpus/train.spacy \
		--paths.dev corpus/dev.spacy \
		--gpu-id -1 \
		--code scripts/components.py

train-gpu: preprocess
	@test -f assets/patterns.jsonl || (echo "❌ Файл patterns.jsonl не знайдено" && exit 1)
	python -m spacy train configs/config.cfg \
		--output training/ \
		--paths.train corpus/train.spacy \
		--paths.dev corpus/dev.spacy \
		--gpu-id 0 \
		--code scripts/components.py

evaluate:
	python -m spacy evaluate training/model-best \
		corpus/dev.spacy \
		--gpu-id -1 \
		--output training/metrics.json

test:
	python scripts/test_model.py

test-benchmark:
	python scripts/test_model.py --benchmark

package:
	mkdir -p packages

	rm -rf packages/*

	python -m spacy package training/model-best packages \
		--name fast_geotag \
		--version 2.0.0 \
		--code scripts/components.py \
		--force

	cd packages/uk_fast_geotag-2.0.0 && python setup.py sdist

	cp packages/uk_fast_geotag-2.0.0/dist/uk_fast_geotag-2.0.0.tar.gz packages/

	@echo "packages/uk_fast_geotag-2.0.0.tar.gz"

clean:
	rm -rf training/*
	rm -rf packages/*
	rm -rf corpus/*.spacy
	rm -rf assets/patterns.jsonl
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete

clean-data:
	rm -rf assets/*.xlsx
	rm -rf assets/*.csv

all: install download preprocess train test package
	@echo "✓ Пайплайн завершено!"

dev-setup: install
	pip install black flake8 mypy pytest
	@echo "✓ Dev середовище готове"

format:
	black scripts/ --line-length 100
	@echo "✓ Код відформатовано"

lint:
	flake8 scripts/ --max-line-length 100
	@echo "✓ Лінтинг пройдено"

docker-build:
	docker build -t uk_fast_geotag:latest .

docker-run:
	docker run -it --rm -v ${PWD}:/workspace uk_fast_geotag:latest

stats:
	@echo "Статистика проєкту:"
	@echo "-------------------"
	@wc -l scripts/*.py 2>/dev/null | tail -1 | awk '{print "Python коду:", $$1, "рядків"}' || echo "Скрипти не знайдені"
	@if [ -f assets/patterns.jsonl ]; then \
		wc -l assets/patterns.jsonl | awk '{print "Патернів:", $$1}'; \
	else \
		echo "Патерни: не згенеровані"; \
	fi
	@if [ -d training/model-best ]; then \
		du -sh training/model-best | awk '{print "Розмір моделі:", $$1}'; \
	else \
		echo "Модель: не натренована"; \
	fi