"""본문 초안을 한컴독스(웹 한글)에 붙여 넣을 HTML과 일반 글로 바꾼다.

사용법: python3 md2hancom.py <칸 하나의 본문.md> [...] [--width 696]
        인자 없이 실행하면 자체 점검을 한다.
결과:   입력 파일 옆에 같은 이름의 .html과 .txt가 생긴다. 양식의 칸 하나에 파일 하나를 대응시킨다.

입력 표기:
  ## 제목     → ■ 제목 (12pt 굵게)
  - 항목      → - 항목
  | a | b |   → 표. 첫 줄이 머리 줄이다. 구분 줄(|---|)은 무시한다.
  > 주석      → 작은 회색 글(출처 표기 등)
  **굵게**    → 굵게
  ! 안내      → 버린다(작성자에게 남긴 메모)

--width는 표 전체 폭(px)이다. 양식의 내용 칸 폭에 맞춘다. 칸보다 넓으면 표가 칸 밖으로 나가고,
좁으면 오른쪽에 빈 띠가 남는다. 696은 A4 양식에서 좌우 여백 20mm인 한 칸짜리 본문 칸에 맞는 값이다.
"""
import html
import re
import sys
from pathlib import Path

P = 'style="font-size:11pt;color:#000000;line-height:150%;margin:0"'


def esc(s):
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html.escape(s, quote=False))


def table(rows, width):
    n = len(rows[0])
    assert all(len(r) == n for r in rows), f"표의 열 수가 줄마다 다르다: {rows}"
    # 짧은 열(8자 이하)은 한 줄에 들어갈 폭을 먼저 주고, 남은 폭을 긴 열끼리 글자 수에 따라 나눈다.
    lens = [max(len(r[i]) for r in rows) for i in range(n)]
    short = {i: round(14 * lens[i] + 22) for i in range(n) if lens[i] <= 8}
    rest = width - sum(short.values())
    long_sum = sum(min(lens[i], 40) for i in range(n) if i not in short) or 1
    widths = [short.get(i) or round(rest * min(lens[i], 40) / long_sum) for i in range(n)]
    if len(short) == n:  # 모든 열이 짧으면 전체 폭에 맞게 늘린다
        widths = [round(width * w / sum(widths)) for w in widths]
    out = [f'<table border="1" cellspacing="0" cellpadding="3" width="{width}" '
           'style="border-collapse:collapse;border:1px solid #000000">']
    for ri, r in enumerate(rows):
        out.append("<tr>")
        for ci, c in enumerate(r):
            head = ri == 0
            bg = "background-color:#e6e6e6;" if head else ""
            align = "center" if head or lens[ci] <= 10 else "left"
            text = f"<b>{esc(c)}</b>" if head else esc(c)
            out.append(
                f'<td width="{widths[ci]}" style="{bg}border:1px solid #000000;padding:3pt 5pt;'
                f'text-align:{align};font-size:10pt;color:#000000">'
                f'<p style="font-size:10pt;color:#000000;line-height:130%;margin:0;text-align:{align}">{text}</p></td>')
        out.append("</tr>")
    out.append("</table>")
    return "".join(out)


def convert(body, width=696):
    """(붙여 넣을 HTML, 같은 내용의 일반 글)을 돌려준다."""
    out, txt, rows = [], [], []

    def flush():
        if rows:
            out.append(table(rows, width))
            out.append(f"<p {P}>&nbsp;</p>")
            txt.extend("\t".join(r) for r in rows)
            rows.clear()

    for line in body.strip().splitlines():
        line = line.strip()
        if line.startswith("|"):
            if not re.fullmatch(r"[|\s:-]+", line):  # |---| 구분 줄은 건너뛴다
                rows.append([c.strip() for c in line.strip("|").split("|")])
            continue
        flush()
        if not line or line.startswith("!"):
            continue
        if line.startswith("## "):
            if out:
                out.append(f"<p {P}>&nbsp;</p>")
            out.append(f'<p style="font-size:12pt;color:#000000;line-height:150%;margin:0"><b>■ {esc(line[3:])}</b></p>')
            txt.append("■ " + line[3:])
        elif line.startswith("> "):
            out.append(f'<p style="font-size:9pt;color:#555555;line-height:130%;margin:0">{esc(line[2:])}</p>')
            txt.append(line[2:])
        else:
            out.append(f"<p {P}>{esc(line)}</p>")
            txt.append(line)
    flush()
    while out and out[-1].endswith("&nbsp;</p>"):
        out.pop()
    return "".join(out), "\n".join(txt).replace("**", "")


def demo():
    h, t = convert("## 문제\n! 지울 메모\n본문 **강조** <꺾쇠>\n- 항목\n| 구분 | 내용 |\n|---|---|\n| 가 | 긴 설명이 들어가는 칸입니다 |\n> 출처")
    assert "지울 메모" not in h and "지울 메모" not in t
    assert "<b>강조</b>" in h and "&lt;꺾쇠&gt;" in h and "**" not in t
    assert h.count("<tr>") == 2 and h.count("<td") == 4, "구분 줄이 표의 행으로 들어갔다"
    assert not h.endswith("&nbsp;</p>")
    print("자체 점검 통과")


if __name__ == "__main__":
    args = sys.argv[1:]
    width = 696
    if "--width" in args:
        i = args.index("--width")
        width = int(args[i + 1])
        del args[i:i + 2]
    if not args:
        demo()
    for a in args:
        src = Path(a)
        h, t = convert(src.read_text(encoding="utf-8"), width)
        src.with_suffix(".html").write_text(h, encoding="utf-8")
        src.with_suffix(".txt").write_text(t, encoding="utf-8")
        print(f"{src.name}: {len(t)}자, 표 {h.count('<table')}개")
