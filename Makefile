# 컨테이너 안에서 실행한다 (Codespaces 또는 docker compose exec lab bash).
#
#   make run     예시 실행
#   make test    정답 테스트
#   make baseline  기준선 실험 (영어, 시간만) -> results/baseline.csv
#   make results   본 실험 (시간 + 비교 횟수) -> results/main.csv, count.csv
#   make quick     본 실험을 작게 (확인용) -> results/main_quick.csv, count_quick.csv
#   make analyze   본 실험 결과 정리 -> results/summary.csv, cost_model.json
#   make worst     최악 입력: 예측 -> 측정 -> 비교 -> 모형 고치기 (results/worst*.csv, cost_model_v2.json)
#   make clean   캐시 정리

PY ?= python3

.PHONY: all run test baseline results quick analyze worst clean

all: test

run:
	@$(PY) src/main.py

test:
	@$(PY) -m unittest discover -s tests -v

baseline:
	$(PY) src/baseline.py

results:
	$(PY) src/bench.py all

quick:
	$(PY) src/bench.py all --quick

analyze:
	$(PY) src/analyze.py

worst:
	$(PY) src/worst.py predict
	$(PY) src/worst.py measure
	$(PY) src/worst.py compare
	$(PY) src/worst.py refit

clean:
	rm -rf src/__pycache__ tests/__pycache__
