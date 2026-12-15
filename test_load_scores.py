# test_load_scores.py — load_scores 를 시험하는 테스트
# 설계표(명세만 보고 작성)의 여덟 케이스를 그대로 옮겼습니다.
#   실행:  pytest test_load_scores.py

from pathlib import Path

import pytest

from load_scores import load_scores

HERE = Path(__file__).parent          # 어느 폴더에서 pytest를 돌려도 csv를 찾도록


def 쓰기(tmp_path, 내용):
    """임시 CSV 파일을 만들고 그 경로를 돌려주는 보조 함수"""
    path = tmp_path / "임시.csv"
    path.write_text(내용, encoding="utf-8")
    return path


# ── 정상 ① 평범한 파일 ─────────────────────────────────────────
def test_정상_파일을_읽는다():
    kept, skipped = load_scores(HERE / "scores.csv")
    assert kept == [("김하나", 88), ("최,네번", 77), ("김하나", 91),
                    ("윤보람", 64), ("서한별", 95)]       # 같은 이름도 둘 다 남는다
    assert [줄 for 줄, 원본, 이유 in skipped] == [3, 4, 7, 8, 9]


# ── 정상 ② 빈 줄이 섞였을 때 ───────────────────────────────────
def test_빈_줄은_건너뛴다(tmp_path):
    path = 쓰기(tmp_path, "name,score\n가,80\n\n나,90\n")
    kept, skipped = load_scores(path)
    assert kept == [("가", 80), ("나", 90)]
    assert skipped == []                                  # 빈 줄은 기록하지 않는다


# ── 정상 ③ 이름에 쉼표가 있을 때 ───────────────────────────────
def test_이름에_쉼표가_있어도_읽는다(tmp_path):
    path = 쓰기(tmp_path, 'name,score\n"최,네번",77\n"김,쉼표",1000\n')
    kept, skipped = load_scores(path)
    assert kept == [("최,네번", 77)]
    assert [줄 for 줄, 원본, 이유 in skipped] == [3]


# 정상 ③ 에서 처음에는 아래 확인까지 한 테스트에 넣었는데, 실행해 보니 실패했습니다.
#   기대: '"김,쉼표",1000'  (파일에 적힌 원본줄 그대로)
#   실제: '김,쉼표,1000'    (따옴표가 사라져 열이 3개인 줄처럼 보임)
# 명세와 코드가 다른 부분이라 코드는 고치지 않고 '알려진 실패(xfail)'로 기록해 둡니다.
@pytest.mark.xfail(strict=True, reason="원본줄에서 따옴표가 사라짐 — 명세와 다름")
def test_건너뛴_줄의_원본줄은_파일에_적힌_그대로다(tmp_path):
    path = 쓰기(tmp_path, 'name,score\n"최,네번",77\n"김,쉼표",1000\n')
    kept, skipped = load_scores(path)
    줄, 원본, 이유 = skipped[0]
    assert 원본 == '"김,쉼표",1000'


# ── 예외 ① 없는 파일 ──────────────────────────────────────────
def test_없는_파일이면_오류가_난다():
    with pytest.raises(FileNotFoundError):
        load_scores(HERE / "없는파일.csv")


# ── 예외 ② 헤더만 있는 파일 ────────────────────────────────────
def test_헤더만_있으면_빈_결과():
    kept, skipped = load_scores(HERE / "empty.csv")
    assert kept == []
    assert skipped == []


# ── 경계 ①②③ 0점 · 100점 · 101점 (+ 바로 옆 값) ────────────────
@pytest.mark.parametrize("점수, 유효한가", [
    (-1,  False),   # 경계 바로 아래
    (0,   True),    # ★ 경계 ① 아래쪽 경계
    (1,   True),
    (99,  True),
    (100, True),    # ★ 경계 ② 위쪽 경계
    (101, False),   # ★ 경계 ③ 경계 바로 위
])
def test_점수_경계값(tmp_path, 점수, 유효한가):
    path = 쓰기(tmp_path, f"name,score\n가,{점수}\n")
    kept, skipped = load_scores(path)
    if 유효한가:
        assert kept == [("가", 점수)] and skipped == []
    else:
        assert kept == [] and [줄 for 줄, 원본, 이유 in skipped] == [2]


# ── 커버리지(term-missing)를 보고 추가한 테스트 ─────────────────
# 55~56번 줄 : 이름이 빈 줄 — 위 여덟 케이스에는 이름이 빈 줄이 없었다
def test_이름이_비어_있으면_건너뛴다(tmp_path):
    path = 쓰기(tmp_path, "name,score\n,90\n가,70\n")
    kept, skipped = load_scores(path)
    assert kept == [("가", 70)]
    assert [줄 for 줄, 원본, 이유 in skipped] == [2]


# 77~86번 줄 : python load_scores.py scores.csv 로 직접 실행할 때만 도는 부분
def test_명령줄로_실행하면_결과를_출력한다(monkeypatch, capsys):
    import runpy
    monkeypatch.setattr("sys.argv", ["load_scores.py", str(HERE / "scores.csv")])
    runpy.run_path(str(HERE / "load_scores.py"), run_name="__main__")
    출력 = capsys.readouterr().out
    assert "읽은 줄 : 5개" in 출력
    assert "건너뛴 줄 : 5개" in 출력
