# 컨테이너 안에서 실행한다 (Codespaces 또는 docker compose exec lab bash).
#
#   make run     예시 실행
#   make test    정답 테스트
#   make baseline  기준선 실험 (영어, 시간만) -> results/baseline.csv
#   make results   본 실험 (시간 + 비교 횟수) -> results/main.csv, count.csv
#   make quick     본 실험을 작게 (확인용) -> results/main_quick.csv, count_quick.csv
#   make analyze   본 실험 결과 정리 -> results/summary.csv, cost_model.json
#   make worst     최악 입력: 예측 -> 측정 -> 비교 -> 모형 고치기 (results/worst*.csv, cost_model_v2.json)
#   make short     짧은 텍스트: 전처리 재기 -> 예측 -> 측정(정리함/안 함) -> 비교
#   make real      실제 DNA: 예측 -> 측정 -> 대조군 -> 비교
#   make figures   보고서 그림 다섯 개 -> figures/
#   make reproduce 다른 컴퓨터에서 전체를 다시 돌려 results/codespaces/에 저장하고 원래 결과와 비교 (약 20분)
#   make clean   캐시 정리

PY ?= python3

.PHONY: all run test baseline results quick analyze worst short real figures reproduce clean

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

short:
	$(PY) src/extra.py prep
	$(PY) src/extra.py short predict
	$(PY) src/extra.py short measure
	$(PY) src/extra.py short compare

real:
	$(PY) src/extra.py real predict
	$(PY) src/extra.py real measure
	$(PY) src/extra.py real control
	$(PY) src/extra.py real compare

figures:
	$(PY) src/plots.py

reproduce:
	RESULTS_DIR=results/codespaces FIG_DIR=figures/codespaces $(MAKE) --no-print-directory baseline results analyze worst short real figures
	$(PY) src/reproduce.py

clean:
	rm -rf src/__pycache__ tests/__pycache__
