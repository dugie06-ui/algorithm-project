# 부분 문자열 검색 네 가지 방식 비교

저장소: https://github.com/dugie06-ui/algorithm-project

2026-2 고급알고리즘 개인프로젝트 · 최성준 (2026193115)

길이 n인 텍스트에서 길이 m인 패턴이 나타나는 모든 위치를 찾는 네 방식,
**단순 비교 · KMP · 보이어-무어 · 라빈-카프**를 파이썬으로 직접 구현하고
같은 조건에서 실행 시간, 문자 비교 횟수, 메모리를 비교한다.
텍스트는 영어 소설(『모비 딕』), 무작위 DNA, 무작위 이진 문자열, 그리고 방식별 최악 입력 세 가지다.

- 측정 코드는 **파이썬 표준 라이브러리만** 쓴다. 그래프(`make figures`)만 matplotlib을 쓴다.
- 저장소 틀은 수업의 [algorithm-env](https://github.com/lec-algorithm/algorithm-env) 템플릿이다.

## 실행 환경 준비

### Codespaces (권장)

저장소 페이지에서 **Code → Codespaces → Create codespace on main**.
잠시 뒤 열리는 VS Code의 터미널이 곧 컨테이너 안이다. 아래 [돌려 보기](#돌려-보기)로 넘어간다.

### 로컬 (Docker)

```sh
git clone https://github.com/dugie06-ui/algorithm-project.git
cd algorithm-project
docker compose up -d
docker compose exec lab bash
```

### 로컬 (Docker 없이)

Python 3.10 이상이면 된다. 그래프까지 그리려면 matplotlib이 필요하다.

```sh
python3 -m pip install matplotlib   # make figures에만 필요
```

## 돌려 보기

| 명령 | 하는 일 | 걸리는 시간 |
| --- | --- | --- |
| `make run` | 예시 실행: 네 방식이 같은 위치를 찾는지, 비교 횟수와 시간 | 2초 |
| `make test` | 정답 검증 (unittest 14개) | 1초 |
| `make quick` | 모든 실험을 작게 한 바퀴 (`results/`를 덮어쓴다) | 30초 |
| `make results` | 모든 실험 → `results/*.csv` | 약 10분 |
| `make figures` | 그래프 → `figures/*.png`, 요약 표 → `figures/RESULTS.md` | 10초 |
| `make all` | test → results → figures | 약 10분 |

### `make run`

```console
중간 발표 예시
  텍스트 길이 n = 19, 패턴 = 'ABABC' (m = 5)
  방식                       찾은 위치    문자 비교   비교/n       시간
  단순 비교                       [10]           31    1.632     0.0 ms
  KMP                             [10]           23    1.211     0.0 ms
  보이어-무어                     [10]            7    0.368     0.0 ms
  라빈-카프                       [10]            5    0.263     0.0 ms

모비 딕 전체에서 'white whale'
  텍스트 길이 n = 1,220,066, 패턴 = 'white whale' (m = 11)
  방식                       찾은 위치    문자 비교   비교/n       시간
  단순 비교   31곳 [290757, 357899]...    1,247,804    1.023    84.1 ms
  KMP         31곳 [290757, 357899]...    1,240,921    1.017    77.9 ms
  보이어-무어 31곳 [290757, 357899]...      177,208    0.145    27.0 ms
  라빈-카프   31곳 [290757, 357899]...          341    0.000   209.2 ms
...
```

찾은 위치와 문자 비교 횟수는 어느 컴퓨터에서나 같다. 시간은 기계마다 다르다.

### `make test`

```console
test_kmp_at_most_2n (test_search.TestTheory.test_kmp_at_most_2n) ... ok
...
Ran 14 tests in 0.3s

OK
```

알려진 예 10쌍, 무작위 3,000쌍을 기준 정답(`text.startswith(pattern, i)`)과 대조하고,
비교 횟수가 이론의 상·하한을 지키는지도 검사한다 (예: KMP ≤ 2n, 단순 비교 최악 = (n − m + 1)·m).

## 저장소 구조

```plaintext
algorithm-project/
├── src/
│   ├── search.py     # 네 방식 (시간 측정용, 카운터 없음) + 보이어-무어 Galil 변형 + str.find 기준선
│   ├── counted.py    # 같은 네 방식에 비교 횟수 카운터를 넣은 버전
│   ├── inputs.py     # 입력 생성 (영어·DNA·이진, 최악 입력 w1·w2·w3), 시드 고정
│   ├── bench.py      # 실험 실행 → results/
│   ├── plots.py      # 그래프·요약 표 → figures/
│   └── main.py       # make run 예시
├── scripts/bm_shift_sources.py  # 보이어-무어 이동 거리를 두 규칙으로 나눠 보기 (보고서 5.2절)
├── tests/test_search.py
├── data/moby_dick.txt   # 『모비 딕』 (Project Gutenberg, 공개 도메인), 1,220,066 글자
├── scripts/get_english.py  # 위 파일을 다시 내려받는 스크립트
├── results/          # 원본 측정값 (한 줄 = 실행 1회) + 실행 환경 *.env.json
├── figures/          # 그래프 PNG, RESULTS.md
├── Makefile · Dockerfile · compose.yml · .devcontainer/ · .vscode/
```

## 실험과 결과 파일

| 실험 | 내용 | 파일 |
| --- | --- | --- |
| main | 시간: 텍스트 3종 × n(1천·1만·10만·100만) × m(4·16·64·256), 패턴 5개 × 10회 | `results/main.csv` |
| count | 같은 조합의 문자 비교 횟수 (전처리 비교는 따로) | `results/count.csv` |
| worst | 최악 입력 w1·w2·w3, n ≤ 10만, 비교 횟수와 시간 | `results/worst_count.csv`, `results/worst_time.csv` |
| hash | 라빈-카프 모듈러 q = 3 ~ 1,000,000,007 | `results/hash.csv` |
| memory | tracemalloc 최대 사용량 | `results/memory.csv` |
| small | 작은 n (100 ~ 1만)과 전처리만의 시간 | `results/small.csv` |
| trace | 짧은 영어 문장에서 위치별 비교 횟수 (그림 1) | `results/trace.csv` |

측정 규칙: 함수 호출 전체(전처리 포함)를 `time.perf_counter_ns`로 재고, 재는 동안 가비지 컬렉터를 끄며,
반복마다 실행 순서를 섞는다. 매 실행 결과를 `str.find`로 만든 정답과 대조해 틀리면 멈춘다.
`make results`를 다시 돌리면 시간은 기계에 따라 달라지지만 비교 횟수와 찾은 위치는 똑같이 나온다.

실험 하나만 돌리려면 `python3 src/bench.py main`처럼 이름을 준다 (`python3 src/bench.py -h`).

## 출처와 직접 작성한 부분

- 네 방식과 측정·그래프 코드는 이 저장소에서 작성했다. 외부 코드를 복사하지 않았다.
- 보이어-무어의 좋은 접미사 표는 C. Charras, T. Lecroq, *Handbook of Exact String Matching Algorithms*(2004)의 구성법을 따랐다.
- 라이브러리: 측정은 표준 모듈(`time`, `gc`, `tracemalloc`, `random`, `csv`)만, 그래프는 matplotlib.
  `str.find`는 정답 확인과 참고 기준선으로만 썼고 비교 대상 넷에는 넣지 않았다.
- 텍스트: Project Gutenberg 『Moby Dick』(1851, 공개 도메인), NLTK 말뭉치판.
- AI 사용: Claude(Anthropic)의 도움을 받아 작성했다. 자세한 내역은 보고서 8장에 있다.
