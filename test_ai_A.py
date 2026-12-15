# test_load_scores.py
# ---------------------------------------------------------------------------
# load_scores(path) 단위 테스트
# 실행:  pytest -v test_load_scores.py
# ---------------------------------------------------------------------------

import pytest

from load_scores import load_scores

HEADER = "이름,점수\n"

# 이유 문자열은 한 곳에만 모아 둡니다 (함수 쪽 문구가 바뀌면 여기만 고치면 됨)
R_COLS = "열 개수가 2가 아님"
R_NAME = "이름이 비어 있음"
R_EMPTY = "점수가 비어 있음"
R_NOT_INT = "점수가 정수가 아님"
R_RANGE = "점수가 0~100 밖"


@pytest.fixture
def make_csv(tmp_path):
    """문자열을 그대로 바이트로 써서 CSV 파일을 만들고 경로를 돌려준다.
    write_bytes 를 쓰는 이유: 줄바꿈(\\n, \\r\\n)이나 BOM 을 정확히 통제하기 위해."""
    def _make(text, encoding="utf-8"):
        p = tmp_path / "scores.csv"
        p.write_bytes(text.encode(encoding))
        return p
    return _make


# ===========================================================================
# 1. 정상 동작
# ===========================================================================
class TestNormal:

    def test_정상_여러_줄(self, make_csv):
        path = make_csv(HEADER + "홍길동,90\n김철수,75\n이영희,88\n")
        kept, skipped = load_scores(path)
        assert kept == [("홍길동", 90), ("김철수", 75), ("이영희", 88)]
        assert skipped == []

    def test_점수는_int_로_변환된다(self, make_csv):
        path = make_csv(HEADER + "홍길동,90\n")
        kept, _ = load_scores(path)
        name, score = kept[0]
        assert type(score) is int

    def test_이름과_점수의_앞뒤_공백은_제거된다(self, make_csv):
        path = make_csv(HEADER + "  홍길동  ,  90  \n")
        kept, skipped = load_scores(path)
        assert kept == [("홍길동", 90)]
        assert skipped == []

    def test_이름_가운데_공백은_유지된다(self, make_csv):
        path = make_csv(HEADER + "김 철수,80\n")
        kept, _ = load_scores(path)
        assert kept == [("김 철수", 80)]

    def test_파일_순서가_유지된다(self, make_csv):
        path = make_csv(HEADER + "다,1\n가,2\n나,3\n")
        kept, _ = load_scores(path)
        assert [n for n, _ in kept] == ["다", "가", "나"]

    def test_헤더는_내용과_상관없이_검사하지_않는다(self, make_csv):
        # 헤더가 3열이어도 첫 줄은 무조건 건너뜀
        path = make_csv("아무거나,헤더,세개\n홍길동,90\n")
        kept, skipped = load_scores(path)
        assert kept == [("홍길동", 90)]
        assert skipped == []

    def test_CRLF_줄바꿈도_정상_처리(self, make_csv):
        path = make_csv("이름,점수\r\n홍길동,90\r\n김철수,80\r\n")
        kept, skipped = load_scores(path)
        assert kept == [("홍길동", 90), ("김철수", 80)]   # 이름에 \r 이 붙지 않아야 함
        assert skipped == []

    def test_BOM_이_있는_파일(self, make_csv):
        # 엑셀에서 저장한 CSV 처럼 맨 앞에 BOM 이 붙은 경우
        path = make_csv(HEADER + "홍길동,90\n", encoding="utf-8-sig")
        kept, skipped = load_scores(path)
        assert kept == [("홍길동", 90)]
        assert skipped == []

    def test_마지막_줄에_줄바꿈이_없어도_읽는다(self, make_csv):
        path = make_csv(HEADER + "홍길동,90")
        kept, _ = load_scores(path)
        assert kept == [("홍길동", 90)]

    def test_따옴표로_감싼_쉼표_포함_이름(self, make_csv):
        path = make_csv(HEADER + '"홍,길동",90\n')
        kept, skipped = load_scores(path)
        assert kept == [("홍,길동", 90)]
        assert skipped == []


# ===========================================================================
# 2. 동명이인 (v5 재검토에서 바뀐 규칙)
# ===========================================================================
class TestDuplicateNames:

    def test_같은_이름_두_번이면_둘_다_남긴다(self, make_csv):
        path = make_csv(HEADER + "홍길동,90\n홍길동,70\n")
        kept, skipped = load_scores(path)
        assert kept == [("홍길동", 90), ("홍길동", 70)]
        assert skipped == []

    def test_같은_이름_같은_점수여도_둘_다_남긴다(self, make_csv):
        path = make_csv(HEADER + "홍길동,90\n홍길동,90\n")
        kept, _ = load_scores(path)
        assert kept == [("홍길동", 90), ("홍길동", 90)]

    def test_공백만_다른_같은_이름도_둘_다_남긴다(self, make_csv):
        path = make_csv(HEADER + "홍길동,90\n 홍길동 ,80\n")
        kept, _ = load_scores(path)
        assert kept == [("홍길동", 90), ("홍길동", 80)]


# ===========================================================================
# 3. 예외 — ① 파일이 없으면 FileNotFoundError
# ===========================================================================
class TestFileErrors:

    def test_파일이_없으면_FileNotFoundError(self, tmp_path):
        with pytest.raises(FileNotFoundError):
            load_scores(tmp_path / "없는파일.csv")

    def test_문자열_경로도_FileNotFoundError(self, tmp_path):
        with pytest.raises(FileNotFoundError):
            load_scores(str(tmp_path / "없는파일.csv"))


# ===========================================================================
# 4. ② 헤더만 있는 경우 / 빈 줄
# ===========================================================================
class TestEmptyAndBlank:

    def test_헤더만_있으면_빈_결과(self, make_csv):
        assert load_scores(make_csv(HEADER)) == ([], [])

    def test_헤더만_있고_줄바꿈_없음(self, make_csv):
        assert load_scores(make_csv("이름,점수")) == ([], [])

    def test_완전히_빈_파일(self, make_csv):
        # 명세에 직접 적혀 있지는 않지만 ([], []) 이 자연스러운 결과
        assert load_scores(make_csv("")) == ([], [])

    def test_헤더_뒤에_빈_줄만_있으면_빈_결과(self, make_csv):
        assert load_scores(make_csv(HEADER + "\n\n\n")) == ([], [])

    def test_빈_줄은_기록_없이_건너뛴다(self, make_csv):
        path = make_csv(HEADER + "홍길동,90\n\n김철수,80\n\n")
        kept, skipped = load_scores(path)
        assert kept == [("홍길동", 90), ("김철수", 80)]
        assert skipped == []

    def test_빈_줄도_줄번호는_센다(self, make_csv):
        # 1:헤더  2:홍길동  3:(빈 줄)  4:,80
        path = make_csv(HEADER + "홍길동,90\n\n,80\n")
        _, skipped = load_scores(path)
        assert skipped == [(4, ",80", R_NAME)]


# ===========================================================================
# 5. ③~⑥ 건너뛰고 기록하는 경우 (줄 하나씩)
#    (입력줄, 기대 원본, 기대 이유)
# ===========================================================================
SKIP_CASES = [
    # ③ 열 개수
    ("홍길동",            "홍길동",            R_COLS),
    ("홍길동,90,추가",    "홍길동,90,추가",    R_COLS),
    ("홍길동,90,",        "홍길동,90,",        R_COLS),   # 끝에 쉼표 → 3열
    (",,",                ",,",                R_COLS),
    # ⑥ 이름 비어 있음
    (",90",               ",90",               R_NAME),
    ("   ,90",            "   ,90",            R_NAME),   # 공백만 있는 이름
    # ④ 점수 비어 있음
    ("홍길동,",           "홍길동,",           R_EMPTY),
    ("홍길동,   ",        "홍길동,   ",        R_EMPTY),  # 공백만 있는 점수
    # ④ 점수가 정수가 아님
    ("홍길동,abc",        "홍길동,abc",        R_NOT_INT),
    ("홍길동,85.5",       "홍길동,85.5",       R_NOT_INT),
    ("홍길동,90.0",       "홍길동,90.0",       R_NOT_INT),
    ("홍길동,90점",       "홍길동,90점",       R_NOT_INT),
    ("홍길동,1e2",        "홍길동,1e2",        R_NOT_INT),
    ("홍길동,9 0",        "홍길동,9 0",        R_NOT_INT),
    # ⑤ 범위 밖
    ("홍길동,-1",         "홍길동,-1",         R_RANGE),
    ("홍길동,101",        "홍길동,101",        R_RANGE),
    ("홍길동,-100",       "홍길동,-100",       R_RANGE),
    ("홍길동,1000",       "홍길동,1000",       R_RANGE),
]


@pytest.mark.parametrize("line, 원본, 이유", SKIP_CASES)
def test_잘못된_줄은_건너뛰고_기록한다(make_csv, line, 원본, 이유):
    path = make_csv(HEADER + line + "\n")
    kept, skipped = load_scores(path)
    assert kept == []
    assert skipped == [(2, 원본, 이유)]


class TestCheckOrder:
    """한 줄에 문제가 여러 개일 때 어떤 이유가 기록되는지 (현재 검사 순서)."""

    def test_이름과_점수가_모두_비면_이름_이유(self, make_csv):
        _, skipped = load_scores(make_csv(HEADER + ",\n"))
        assert skipped == [(2, ",", R_NAME)]

    def test_이름이_비고_점수가_문자면_이름_이유(self, make_csv):
        _, skipped = load_scores(make_csv(HEADER + ",abc\n"))
        assert skipped == [(2, ",abc", R_NAME)]

    def test_열_개수가_틀리면_다른_검사보다_먼저(self, make_csv):
        _, skipped = load_scores(make_csv(HEADER + ",abc,999\n"))
        assert skipped == [(2, ",abc,999", R_COLS)]


# ===========================================================================
# 6. 경계값 — 0~100
# ===========================================================================
@pytest.mark.parametrize("raw, expected", [
    ("0", 0),       # 하한
    ("1", 1),       # 하한 + 1
    ("99", 99),     # 상한 - 1
    ("100", 100),   # 상한
    ("-0", 0),      # -0 은 0
    ("007", 7),     # 앞자리 0
])
def test_경계_안쪽_점수는_남긴다(make_csv, raw, expected):
    kept, skipped = load_scores(make_csv(HEADER + f"홍길동,{raw}\n"))
    assert kept == [("홍길동", expected)]
    assert skipped == []


@pytest.mark.parametrize("raw", ["-1", "101"])
def test_경계_바로_바깥_점수는_건너뛴다(make_csv, raw):
    kept, skipped = load_scores(make_csv(HEADER + f"홍길동,{raw}\n"))
    assert kept == []
    assert skipped == [(2, f"홍길동,{raw}", R_RANGE)]


# ===========================================================================
# 7. 종합 — 정상/비정상/빈 줄/동명이인이 섞인 파일
# ===========================================================================
def test_여러_경우가_섞인_파일(make_csv):
    text = (
        "이름,점수\n"     # 1 헤더
        "홍길동,90\n"     # 2 정상
        "김철수,abc\n"    # 3 정수 아님
        "\n"              # 4 빈 줄 (기록 없음)
        "이영희,101\n"    # 5 범위 밖
        ",80\n"           # 6 이름 없음
        "박민수,0\n"      # 7 정상 (하한)
        "홍길동,100\n"    # 8 정상 (상한, 동명이인)
        "최지우\n"        # 9 열 개수
        "정하늘,\n"       # 10 점수 없음
    )
    kept, skipped = load_scores(make_csv(text))

    assert kept == [("홍길동", 90), ("박민수", 0), ("홍길동", 100)]
    assert skipped == [
        (3, "김철수,abc", R_NOT_INT),
        (5, "이영희,101", R_RANGE),
        (6, ",80", R_NAME),
        (9, "최지우", R_COLS),
        (10, "정하늘,", R_EMPTY),
    ]
    # 빈 줄을 뺀 데이터 줄은 kept 아니면 skipped 중 정확히 한쪽에 들어가야 함
    assert len(kept) + len(skipped) == 8


# ===========================================================================
# 8. 명세에 없는 부분 — "현재 동작"을 적어 둔 테스트
#    명세를 정하고 나면 기대값을 그에 맞게 고치세요.
# ===========================================================================
class TestCurrentBehaviorNotInSpec:

    def test_공백만_있는_줄은_빈_줄이_아니라_열_개수_오류로_기록된다(self, make_csv):
        # csv 모듈은 "   " 를 ["   "] (1열) 로 읽기 때문
        _, skipped = load_scores(make_csv(HEADER + "   \n"))
        assert skipped == [(2, "   ", R_COLS)]

    def test_따옴표_필드의_원본은_실제_원본줄과_다르다(self, make_csv):
        # 원본 = ",".join(row) 이므로 따옴표가 사라지고 쉼표가 구분자처럼 보임
        _, skipped = load_scores(make_csv(HEADER + '"홍,길동",abc\n'))
        assert skipped == [(2, "홍,길동,abc", R_NOT_INT)]

    @pytest.mark.parametrize("raw, expected", [
        ("+50", 50),    # 부호 + 허용
        ("1_0", 10),    # 파이썬 int() 는 밑줄 구분자 허용
        ("５０", 50),   # 전각 숫자도 int() 가 받아들임
    ])
    def test_int_가_받아들이는_특이한_표기(self, make_csv, raw, expected):
        kept, _ = load_scores(make_csv(HEADER + f"홍길동,{raw}\n"))
        assert kept == [("홍길동", expected)]
