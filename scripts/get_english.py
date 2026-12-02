"""data/moby_dick.txt를 다시 내려받는다 (저장소에 이미 들어 있으므로 보통은 필요 없다).

출처: Project Gutenberg의 『Moby Dick』(Herman Melville, 1851, 공개 도메인).
NLTK가 배포하는 Gutenberg 말뭉치판을 쓴다. 이 판은 Gutenberg 머리말·꼬리말이 이미 지워져 있다.
내려받은 뒤 줄바꿈을 \\n으로 통일한다 (원본은 \\r\\n). 결과는 1,220,066 글자다.

실행: python3 scripts/get_english.py
"""

import io
import urllib.request
import zipfile
from pathlib import Path

URL = "https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/packages/corpora/gutenberg.zip"
OUT = Path(__file__).resolve().parents[1] / "data" / "moby_dick.txt"


def main():
    with urllib.request.urlopen(URL, timeout=60) as r:
        data = r.read()
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        raw = z.read("gutenberg/melville-moby_dick.txt")
    text = raw.decode("ascii").replace("\r\n", "\n")
    OUT.write_text(text, encoding="ascii", newline="\n")
    print(f"wrote {OUT} ({len(text):,} chars)")


if __name__ == "__main__":
    main()
