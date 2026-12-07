"""실제 DNA 두 가지를 내려받아 100만 글자씩 잘라 data/에 저장한다 (12/7).
저장소에 이미 들어 있으므로 보통은 다시 받을 필요가 없다.

출처: nf-core/test-datasets (유전체 분석 도구 모임 nf-core가 GitHub에 올린 테스트용 자료),
modules 브랜치, 커밋 e5a49a9로 고정.
  - 세균: Bacteroides fragilis FDAARGOS_1225 염색체 (NZ_CP069563.1, 5,150,703글자 중 앞 100만)
  - 사람: hg38 21번 염색체 (46,709,983글자). 앞 3,000만 글자를 건너뛴 곳부터 ACGT만 있는 100만 글자
    (앞쪽은 읽지 못한 구간 N이 많다. 이 구간에는 N이 없어서 건너뛴 자리에서 바로 시작한다)

실행: python3 scripts/get_dna.py   (사람 염색체 파일이 47 MB라 조금 걸린다)
"""

import gzip
import re
import urllib.request
from pathlib import Path

BASE = "https://raw.githubusercontent.com/nf-core/test-datasets/e5a49a97da999f18313b24727683506f89ddce37/"
BACTERIA = BASE + "data/genomics/prokaryotes/bacteroides_fragilis/genome/genome.fna.gz"
HUMAN = BASE + "data/genomics/homo_sapiens/genome/chr21/sequence/genome.fasta"
DATA = Path(__file__).resolve().parents[1] / "data"
N = 1_000_000
HUMAN_FROM = 30_000_000


def fetch(url):
    with urllib.request.urlopen(url, timeout=300) as r:
        return r.read()


def first_record(fasta_text):
    seq = []
    seen = False
    for line in fasta_text.splitlines():
        if line.startswith(">"):
            if seen:
                break
            seen = True
            continue
        seq.append(line.strip())
    return "".join(seq).upper()


def main():
    bacteria = first_record(gzip.decompress(fetch(BACTERIA)).decode("ascii"))[:N]
    human_all = first_record(fetch(HUMAN).decode("ascii"))
    pos = HUMAN_FROM
    while True:
        bad = [mt.start() for mt in re.finditer(r"[^ACGT]", human_all[pos:pos + N])]
        if not bad:
            break
        pos += bad[-1] + 1
    human = human_all[pos:pos + N]
    assert len(bacteria) == N and len(human) == N
    assert set(bacteria) <= set("ACGT") and set(human) <= set("ACGT")
    (DATA / "dna_bacteria.txt").write_text(bacteria, encoding="ascii")
    (DATA / "dna_human.txt").write_text(human, encoding="ascii")
    print(f"wrote data/dna_bacteria.txt, data/dna_human.txt (사람은 앞 {pos:,}글자를 건너뛴 곳부터)")


if __name__ == "__main__":
    main()
