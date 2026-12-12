# 부분 문자열 검색 방식 비교

2026-2 고급알고리즘 개인프로젝트 · 최성준 (2026193115)

텍스트에서 패턴이 나오는 모든 위치를 찾는 방식들(단순 비교, KMP, 보이어-무어, 라빈-카프)을
파이썬으로 구현하고 같은 조건에서 비교한다.
수업 템플릿 [algorithm-env](https://github.com/lec-algorithm/algorithm-env)로 만들었다.

## 실행

Codespaces: 저장소 페이지에서 **Code → Codespaces → Create codespace on main**.
로컬: `docker compose up -d` 후 `docker compose exec lab bash`.

```sh
make test   # 정답 테스트
make run    # 중간발표 예시 실행
make baseline  # 기준선 실험 (영어, 시간만, 약 2초)
make results   # 본 실험 (영어·DNA·이진, 시간 + 비교 횟수, 약 7분)
make analyze   # 본 실험 결과 정리 (표 출력, summary.csv, cost_model.json)
make worst     # 최악 입력: 예측 -> 측정 -> 비교 (약 1분 30초)
make short     # 짧은 텍스트 (약 2분 30초)
make real      # 실제 DNA (약 7분)
make figures   # 보고서 그림 다섯 개 -> figures/ (몇 초)
make quick     # 본 실험을 작게 돌려 보기 (몇 초, results/*_quick.csv에 따로 저장)
```

## 다른 컴퓨터에서 다시 돌려 보기

```sh
make reproduce   # 약 20분
```

모든 실험을 `results/codespaces/`, 그림을 `figures/codespaces/`에 다시 만들고, 원래 결과(`results/`)와 비교해서 출력한다.
비교 횟수가 똑같은지, 순위와 주요 결론이 같은지, 시간이 몇 배인지 본다. 요약은 `results/codespaces/reproduce_summary.json`에 남는다.

12/10에 GitHub Codespaces(AMD EPYC 7763, Python 3.13.5)에서 돌린 결과가 지금 `results/codespaces/`에 있다. 비교 횟수는 원래와 똑같았고 주요 결론도 같았다(보고서 4.8절).

## 데이터

- `data/moby_dick.txt`: 『모비 딕』 영어 원문 (`scripts/get_english.py`로 받음)
- `data/dna_bacteria.txt`, `data/dna_human.txt`: 실제 DNA 100만 글자씩. 세균 Bacteroides fragilis 염색체, 사람 21번 염색체 (`scripts/get_dna.py`로 받음, 출처 nf-core/test-datasets)
- DNA(ACGT), 이진(ab) 텍스트는 실행할 때 시드를 고정해 무작위로 만든다 (`src/inputs.py`).
- 실험 결과는 `results/`에 있다. 작업 기록은 `docs/log.md`, 개념 질문은 `docs/concepts.md`.

## 진행 상황

- [x] 단순 비교, KMP, 정답 테스트
- [x] 보이어-무어(나쁜 문자 규칙), 라빈-카프
- [x] 기준선 실험 (영어, 시간)
- [x] 보이어-무어 좋은 접미사 규칙
- [x] 본 실험: 텍스트 3종 × n 4종 × m 4종, 시간과 비교 횟수
- [x] 최악 입력, 비용 모형으로 예측해 보기 (예측은 측정 전에 커밋)
- [x] 짧은 텍스트, 실제 DNA (예측은 측정 전에 커밋)
- [x] 그래프 (`figures/`)
- [x] 다른 컴퓨터(Codespaces)에서 전체 다시 돌리기 (`make reproduce`)
- [x] 보고서 (PDF로 제출)
