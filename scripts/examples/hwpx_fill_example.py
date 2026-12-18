"""hwpx 양식의 XML을 직접 고쳐서 채우는 본보기. 한 지자체 경진대회의 참가 신청서 양식에 맞춰 쓴 것이다.

그대로는 다른 양식에 쓸 수 없다. 표제 문구, 글자 모양 번호(charPrIDRef), 줄 높이는 양식마다 다르므로
구조만 따라서 새로 쓴다. 주의할 점은 references/hwpx-xml.md에 있다.

사용법: python3 make.py <원본양식.hwpx> <출력 폴더> [초안 모듈 이름, 기본 drafts]
초안 모듈은 DRAFTS = [dict(file=, item=, summary=, effect=, s1=, s2=, s3=), ...]를 내놓는다.
본문(s1~s3)에서 '□'로 시작하는 줄은 소제목, '-'로 시작하는 줄은 하위 항목, 나머지는 'ㅇ' 항목이 된다.
"""
import math, re, sys, zipfile
from html import escape
from pathlib import Path
from xml.dom import minidom

sys.path.insert(0, str(Path(__file__).parent))
DRAFTS = __import__(sys.argv[3] if len(sys.argv) > 3 else "drafts").DRAFTS  # 셋째 인자로 초안 모듈 이름을 받는다(기본값 drafts)

SRC, OUT = Path(sys.argv[1]), Path(sys.argv[2])
BODY, BOLD = "115", "118"  # 118은 115에 굵게를 더해 새로 만드는 글자 모양
LINE_H = 1920  # 본문 한 줄의 높이(HWPUNIT): 12pt, 줄 간격 160%


def para(text, char=BODY):
    run = f'<hp:run charPrIDRef="{char}"><hp:t>{escape(text, quote=False)}</hp:t></hp:run>' if text else f'<hp:run charPrIDRef="{char}"/>'
    return f'<hp:p id="2147483648" paraPrIDRef="1" styleIDRef="0" pageBreak="0" columnBreak="0" merged="0">{run}</hp:p>'


def lines_of(block):
    """본문 문자열을 (종류, 글) 목록으로 바꾼다."""
    out = []
    for ln in block.split("\n"):
        ln = ln.strip()
        if not ln:
            out.append(("n", ""))
        elif ln.startswith("□"):
            out.append(("h", ln))
        elif ln.startswith("-"):
            out.append(("d", "  " + ln))
        else:
            out.append(("b", "ㅇ " + ln))
    return out


def est_lines(items):
    # 12pt 기준 한 줄에 전각 39자(반각 78칸)가 들어간다고 보고 줄 수를 어림한다.
    total = 0
    for _, t in items:
        w = sum(2 if ord(c) > 0x2E80 or c in "□①②③④「」·" else 1 for c in t)
        total += max(1, math.ceil(w / 78))
    return total


def fill_section(xml, title, items):
    i = xml.index(f"<hp:t>{title}</hp:t>")
    # 본문 표가 '글자처럼 취급'이면 한 쪽을 넘는 글이 다음 쪽으로 넘어가지 못하고 잘린다. 해제하여 쪽 경계에서 나뉘게 한다.
    t = xml.rindex("<hp:tbl ", 0, i)
    xml = xml[:t] + xml[t:i].replace('treatAsChar="1"', 'treatAsChar="0"', 1) + xml[i:]
    a = xml.index("<hp:subList", xml.index("</hp:tc>", i))
    a = xml.index(">", a) + 1
    b = xml.index("</hp:subList>", a)
    body = "".join(para(t, BOLD if k == "h" else BODY) for k, t in items)
    xml = xml[:a] + body + xml[b:]
    # 표와 본문 칸에 적힌 높이를 채운 글의 높이로 고친다. 원본 양식의 값을 그대로 두면 한컴독스가 그 높이만큼만
    # 자리를 잡아, 다음 표가 앞 표 위에 겹쳐 그려진다. 적힌 높이는 칸의 최소 높이로 쓰이므로 모자라지 않게 조금 넉넉히 잡는다.
    # ponytail: 줄 수는 어림값이다. 칸 끝에 빈 줄이 눈에 띄면 여유(1.04배 + 1줄)를 줄인다.
    cell_h = (math.ceil(est_lines(items) * 1.04) + 1) * LINE_H + 282  # 282는 칸의 위아래 여백
    size = r'(<hp:cellSz width="\d+" height=")(\d+)'
    title_h = int(re.search(size, xml[t:]).group(2))  # 표의 첫 칸은 제목 줄
    e = a + len(body)
    xml = xml[:e] + re.sub(size, rf"\g<1>{cell_h}", xml[e:], count=1)
    return xml[:t] + re.sub(r'(<hp:sz width="\d+" widthRelTo="ABSOLUTE" height=")\d+', rf"\g<1>{cell_h + title_h}", xml[t:], count=1)


def fill_cell(xml, label, text):
    i = xml.index(f"<hp:t>{label}</hp:t>")
    m = re.compile(r'<hp:run charPrIDRef="110">(<hp:t> </hp:t></hp:run>)|<hp:run charPrIDRef="110"/>').search(xml, i)
    new = f'<hp:run charPrIDRef="110"><hp:t>{escape(text, quote=False)}</hp:t></hp:run>'
    return xml[: m.start()] + new + xml[m.end():]


def build(d, src_zip, header, section):
    assert len(d["summary"]) <= 200, (d["file"], "요약", len(d["summary"]))
    assert len(d["effect"]) <= 100, (d["file"], "기대효과", len(d["effect"]))
    x = re.sub(r"<hp:linesegarray>.*?</hp:linesegarray>", "", section, flags=re.S)  # 줄 배치 캐시를 지워 한글이 다시 계산하게 한다
    x = fill_cell(x, "아이템명", d["item"])
    x = fill_cell(x, "(200자 이내)", d["summary"])
    x = fill_cell(x, "(100자 이내)", d["effect"])
    secs = [("1. 현황 및 문제점 (제안배경)", d["s1"]), ("2. AI 행정혁신 아이디어 내용", d["s2"]), ("3. 기대효과", d["s3"])]
    n = 0
    for title, block in secs:
        items = lines_of(block)
        n += est_lines(items)
        x = fill_section(x, title, items)
    minidom.parseString(x.encode("utf-8"))
    minidom.parseString(header.encode("utf-8"))

    dst = OUT / f'{d["file"]}.hwpx'
    with zipfile.ZipFile(dst, "w") as z:
        for info in src_zip.infolist():  # 원본 순서 유지: mimetype이 맨 앞, 무압축
            data = {"Contents/section0.xml": x.encode("utf-8"), "Contents/header.xml": header.encode("utf-8")}.get(info.filename, src_zip.read(info.filename))
            z.writestr(info.filename, data, zipfile.ZIP_STORED if info.filename == "mimetype" else zipfile.ZIP_DEFLATED)

    md = [f'# {d["item"]}', "", "## 아이디어 요약 (200자 이내)", d["summary"], "", "## 기대효과 (100자 이내)", d["effect"], ""]
    for title, block in secs:
        md += [f"## {title}", ""]
        for k, t in lines_of(block):
            md.append({"h": f"### {t[1:].strip()}", "b": f"- {t[2:]}", "d": f"  - {t.strip()[1:].strip()}", "n": ""}[k])
        md.append("")
    (OUT / f'{d["file"]}.md').write_text("\n".join(md), encoding="utf-8")
    chars = sum(len(b) for _, b in secs)
    print(f'{d["file"]}: 요약 {len(d["summary"])}자, 기대효과 {len(d["effect"])}자, 본문 {chars}자, 어림 {n}줄 = 약 {n/36:.1f}쪽')


with zipfile.ZipFile(SRC) as z:
    header = z.read("Contents/header.xml").decode("utf-8")
    section = z.read("Contents/section0.xml").decode("utf-8")
    m = re.search(r'<hh:charPr id="115".*?</hh:charPr>', header, flags=re.S)
    bold = m.group(0).replace('id="115"', f'id="{BOLD}"', 1).replace("<hh:underline", "<hh:bold/><hh:underline", 1)
    assert 'itemCnt="118"' in header and f'<hh:charPr id="{BOLD}"' not in header
    header = header.replace('<hh:charProperties itemCnt="118"', '<hh:charProperties itemCnt="119"').replace("</hh:charProperties>", bold + "</hh:charProperties>", 1)
    OUT.mkdir(parents=True, exist_ok=True)
    for d in DRAFTS:
        build(d, z, header, section)
