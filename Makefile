# 컨테이너 안에서 실행한다 (Codespaces 또는 docker compose exec lab bash).
#
#   make run     예시 실행
#   make test    정답 테스트
#   make clean   캐시 정리

PY ?= python3

.PHONY: all run test clean

all: test

run:
	@$(PY) src/main.py

test:
	@$(PY) -m unittest discover -s tests -v

clean:
	rm -rf src/__pycache__ tests/__pycache__
