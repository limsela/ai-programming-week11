# test_load_scores.py
import ast
import inspect
import sys
from pathlib import Path

import pytest

from load_scores import load_scores


# ---------------------------------------------------------------------------
# 도우미
# ---------------------------------------------------------------------------
def write_csv(tmp_path, text, *, bom=False, name="scores.csv"):
    """text를 UTF-8 바이트로 그대로 기록한다 (줄바꿈 문자를 바꾸지 않음)."""
    path = tmp_path / name
    data = text.encode("utf-8")
    if bom:
        data = b"\xef\xbb\xbf" + data
    path.write_bytes(data)
    return str(path)


def lines_of(skipped):
    """이유 문구는 명세에 없으므로 (줄번호, 원본줄)만 뽑아서 비교한다."""
    return [(lineno, raw) for lineno, raw, _reason in skipped]


def assert_reasons_present(skipped):
    for record in skipped:
        assert len(record) == 3
        reason = record[2]
        assert isinstance(reason, str) and reason.strip(), f"이유가 비어 있음: {record}"


# ---------------------------------------------------------------------------
# 1. 정상 동작
# ---------------------------------------------------------------------------
def test_반환값은_kept와_skipped_튜플(tmp_path):
    path = write_csv(tmp_path, "name,score\n홍길동,90\n")
    result = load_scores(path)

    assert isinstance(result, tuple) and len(result) == 2
    kept, skipped = result
    assert kept == [("홍길동", 90)]
    assert skipped == []


def test_점수는_int로_변환된다(tmp_path):
    path = write_csv(tmp_path, "name,score\n홍길동,90\n")
    kept, _ = load_scores(path)

    name, score = kept[0]
    assert isinstance(name, str)
    assert type(score) is int  # "90" 같은 문자열이나 float가 아님


def test_파일에_나온_순서를_유지한다(tmp_path):
    path = write_csv(tmp_path, "name,score\n다,30\n가,10\n나,20\n")
    kept, skipped = load_scores(path)

    assert kept == [("다", 30), ("가", 10), ("나", 20)]
    assert skipped == []


@pytest.mark.parametrize("bom", [False, True], ids=["BOM없음", "BOM있음"])
def test_BOM_유무와_상관없이_헤더를_인식한다(tmp_path, bom):
    path = write_csv(tmp_path, "name,score\n홍길동,90\n", bom=bom)
    kept, skipped = load_scores(path)

    assert kept == [("홍길동", 90)]
    assert skipped == []  # 헤더가 잘못된 줄로 기록되면 안 됨


def test_BOM이_첫_데이터에_섞여_들어가지_않는다(tmp_path):
    path = write_csv(tmp_path, "name,score\n홍길동,90\n", bom=True)
    kept, _ = load_scores(path)

    assert not kept[0][0].startswith("﻿")


def test_따옴표로_감싼_이름의_쉼표는_이름의_일부다(tmp_path):
    path = write_csv(tmp_path, 'name,score\n"최,네번",77\n')
    kept, skipped = load_scores(path)

    assert kept == [("최,네번", 77)]
    assert skipped == []


def test_같은_이름이_두_번_나와도_둘_다_남긴다(tmp_path):
    path = write_csv(tmp_path, "name,score\n홍길동,90\n홍길동,80\n홍길동,90\n")
    kept, skipped = load_scores(path)

    assert kept == [("홍길동", 90), ("홍길동", 80), ("홍길동", 90)]
    assert skipped == []


def test_마지막_줄에_줄바꿈이_없어도_읽는다(tmp_path):
    path = write_csv(tmp_path, "name,score\n홍길동,90\n김철수,80")
    kept, skipped = load_scores(path)

    assert kept == [("홍길동", 90), ("김철수", 80)]
    assert skipped == []


def test_CRLF_줄바꿈_파일도_읽고_원본줄에_CR이_남지_않는다(tmp_path):
    path = write_csv(tmp_path, "name,score\r\n홍길동,90\r\n김철수,105\r\n")
    kept, skipped = load_scores(path)

    assert kept == [("홍길동", 90)]
    assert lines_of(skipped) == [(3, "김철수,105")]


def test_Path_객체도_받는다(tmp_path):
    path = Path(write_csv(tmp_path, "name,score\n홍길동,90\n"))
    kept, _ = load_scores(path)

    assert kept == [("홍길동", 90)]


# ---------------------------------------------------------------------------
# 2. 예외: 파일 없음
# ---------------------------------------------------------------------------
def test_파일이_없으면_FileNotFoundError(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_scores(str(tmp_path / "없는파일.csv"))


def test_상위_폴더가_없어도_FileNotFoundError(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_scores(str(tmp_path / "없는폴더" / "scores.csv"))


# ---------------------------------------------------------------------------
# 3. 잘못된 줄: 멈추지 않고 건너뛰고 기록
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    "bad_line",
    [
        # 점수가 0~100 밖
        "홍길동,105",
        "홍길동,101",
        "홍길동,-1",
        # 점수가 비었음
        "홍길동,",
        # 점수가 정수가 아님
        "홍길동,abc",
        "홍길동,85.5",
        "홍길동,90.0",
        "홍길동,1e2",
        # 이름이 비었음
        ",80",
        # 이름과 점수가 모두 비었음
        ",",
        # 열 개수가 2가 아님
        "홍길동",
        "홍길동,90,추가",
        '"최,네번",77,추가',
        # 따옴표가 있는 줄: 원본 그대로 기록되어야 함 (다시 이어 붙인 '최,네번,abc'가 아님)
        '"최,네번",abc',
    ],
)
def test_잘못된_줄은_건너뛰고_줄번호와_원본줄을_기록한다(tmp_path, bad_line):
    path = write_csv(tmp_path, f"name,score\n{bad_line}\n")
    kept, skipped = load_scores(path)

    assert kept == []
    assert lines_of(skipped) == [(2, bad_line)]
    assert_reasons_present(skipped)


def test_잘못된_줄이_있어도_뒤의_줄을_계속_처리한다(tmp_path):
    path = write_csv(tmp_path, "name,score\n홍길동,abc\n김철수,80\n")
    kept, skipped = load_scores(path)

    assert kept == [("김철수", 80)]
    assert lines_of(skipped) == [(2, "홍길동,abc")]


def test_빈_줄은_기록_없이_건너뛰지만_줄번호에는_포함된다(tmp_path):
    # 1: 헤더, 2: 빈 줄, 3: 정상, 4: 빈 줄, 5: 잘못된 줄
    path = write_csv(tmp_path, "name,score\n\n홍길동,90\n\n김철수,105\n")
    kept, skipped = load_scores(path)

    assert kept == [("홍길동", 90)]
    assert lines_of(skipped) == [(5, "김철수,105")]


def test_여러_종류가_섞인_파일(tmp_path):
    text = (
        "name,score\n"       # 1  헤더
        "홍길동,90\n"         # 2  kept
        "김철수,105\n"        # 3  범위 밖
        "\n"                 # 4  빈 줄 (기록 없음)
        '"최,네번",77\n'      # 5  kept (이름에 쉼표)
        "이영희,\n"           # 6  점수 빔
        ",80\n"              # 7  이름 빔
        "박민수,abc\n"        # 8  정수 아님
        "정우성,90,추가\n"     # 9  열 개수 3
        "홍길동,90\n"         # 10 kept (동명이인)
        "강감찬,0\n"          # 11 kept (하한 경계)
    )
    path = write_csv(tmp_path, text, bom=True)
    kept, skipped = load_scores(path)

    assert kept == [("홍길동", 90), ("최,네번", 77), ("홍길동", 90), ("강감찬", 0)]
    assert lines_of(skipped) == [
        (3, "김철수,105"),
        (6, "이영희,"),
        (7, ",80"),
        (8, "박민수,abc"),
        (9, "정우성,90,추가"),
    ]
    assert_reasons_present(skipped)


# ---------------------------------------------------------------------------
# 4. 경계값
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("score", [0, 1, 50, 99, 100])
def test_0부터_100까지는_남긴다(tmp_path, score):
    path = write_csv(tmp_path, f"name,score\n홍길동,{score}\n")
    kept, skipped = load_scores(path)

    assert kept == [("홍길동", score)]
    assert skipped == []


@pytest.mark.parametrize("score", [-1, 101, -100, 1000])
def test_0부터_100_밖은_건너뛴다(tmp_path, score):
    line = f"홍길동,{score}"
    path = write_csv(tmp_path, f"name,score\n{line}\n")
    kept, skipped = load_scores(path)

    assert kept == []
    assert lines_of(skipped) == [(2, line)]


@pytest.mark.parametrize(
    "text, bom",
    [
        ("name,score\n", False),
        ("name,score", False),        # 줄바꿈 없는 헤더
        ("name,score\n", True),       # BOM + 헤더만
        ("name,score\n\n\n", False),  # 헤더 + 빈 줄만
    ],
    ids=["헤더만", "헤더만_줄바꿈없음", "헤더만_BOM", "헤더와_빈줄만"],
)
def test_헤더만_있으면_빈_결과(tmp_path, text, bom):
    path = write_csv(tmp_path, text, bom=bom)

    assert load_scores(path) == ([], [])


# ---------------------------------------------------------------------------
# 5. 잘못된 값을 고쳐 넣지 않음
# ---------------------------------------------------------------------------
def test_범위_밖_점수를_100이나_0으로_고치지_않는다(tmp_path):
    path = write_csv(tmp_path, "name,score\n홍길동,105\n김철수,-5\n")
    kept, skipped = load_scores(path)

    assert ("홍길동", 100) not in kept
    assert ("김철수", 0) not in kept
    assert kept == []
    assert len(skipped) == 2


def test_빈_점수를_0으로_채우지_않는다(tmp_path):
    path = write_csv(tmp_path, "name,score\n홍길동,\n")
    kept, skipped = load_scores(path)

    assert ("홍길동", 0) not in kept
    assert kept == []
    assert lines_of(skipped) == [(2, "홍길동,")]


def test_소수_점수를_반올림하거나_잘라_넣지_않는다(tmp_path):
    path = write_csv(tmp_path, "name,score\n홍길동,89.6\n")
    kept, skipped = load_scores(path)

    assert kept == []
    assert lines_of(skipped) == [(2, "홍길동,89.6")]


# ---------------------------------------------------------------------------
# 6. 구현 제약 정적 점검 (선택 사항)
# ---------------------------------------------------------------------------
def _source_tree():
    source_file = inspect.getsourcefile(load_scores)
    return ast.parse(Path(source_file).read_text(encoding="utf-8"))


@pytest.mark.skipif(sys.version_info < (3, 10), reason="sys.stdlib_module_names는 3.10+")
def test_표준_라이브러리만_import한다():
    tree = _source_tree()
    modules = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            modules.add(node.module.split(".")[0])

    non_stdlib = {m for m in modules if m not in sys.stdlib_module_names}
    assert non_stdlib == set(), f"표준 라이브러리가 아닌 import: {non_stdlib}"


def test_줄을_쉼표로_직접_split하지_않는다():
    tree = _source_tree()
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr in ("split", "rsplit")
            and node.args
            and isinstance(node.args[0], ast.Constant)
            and node.args[0].value == ","
        ):
            pytest.fail(f'{node.lineno}번째 줄에서 .split(",") 사용')
