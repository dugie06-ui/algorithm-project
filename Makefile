# 부분 문자열 검색 네 가지 방식 비교
# 컨테이너(Codespaces 또는 docker compose exec lab bash) 안에서 실행한다.
#
#   make run       예시 실행: 네 방식이 같은 위치를 찾는지, 비교 횟수와 시간
#   make test      정답 검증 (unittest)
#   make results   모든 실험 -> results/*.csv  (약 15분)
#   make quick     작게 줄인 실험 한 바퀴 (약 30초, 결과 파일을 덮어쓴다)
#   make figures   그래프 -> figures/*.png, 요약 표 -> figures/RESULTS.md
#   make all       test -> results -> figures
#   make clean     캐시 정리

PY ?= python3

.PHONY: all run test results quick figures clean

all: test results figures

run:
	@$(PY) src/main.py

test:
	@$(PY) -m unittest discover -s tests -v

results:
	$(PY) src/bench.py all

quick:
	$(PY) src/bench.py all --quick

figures:
	$(PY) src/plots.py

clean:
	rm -rf src/__pycache__ tests/__pycache__
