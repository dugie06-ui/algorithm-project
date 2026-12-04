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
```

## 진행 상황

- [x] 단순 비교, KMP, 정답 테스트
- [x] 보이어-무어(나쁜 문자 규칙), 라빈-카프
- [x] 기준선 실험 (영어, 시간)
- [ ] 보이어-무어 좋은 접미사 규칙
- [ ] 측정 (시간, 비교 횟수)
