"""12주차 실습: scores_2026.csv 정제와 반별 분석.

실행:  python3 analysis.py
테스트: pytest -q
"""
import pandas as pd


def 진단(df):
    """정제하기 전 원본 상태를 출력한다 (아무것도 고치지 않음)."""
    print("행·열 수     ", df.shape)
    print("점수 빈 칸   ", df["점수"].isna().sum())
    print("완전 중복 행 ", df.duplicated().sum())
    print("반 종류      ", df["반"].unique().tolist())
    print("과목 종류    ", df["과목"].unique().tolist())
    print("점수 최소·최대", df["점수"].min(), df["점수"].max())


def 정제(df):
    """명세서 규칙대로 정제한 복사본을 돌려준다. 원본 df는 건드리지 않는다."""
    df = df.copy()  # 원본을 고치지 않도록 복사본으로 작업
    print("시작        ", len(df))

    df = df.dropna(subset=["점수"])  # 1) 점수가 빈 행 삭제 (결시를 0점으로 볼 수 없음)
    print("빈 칸 제거  ", len(df))

    df = df.drop_duplicates()  # 2) 모든 열이 같은 행은 하나만 남김
    print("중복 제거   ", len(df))

    df["반"] = df["반"].str.strip()  # 3) 반 이름 앞뒤 공백 제거
    df["과목"] = df["과목"].str.strip()  # 3) 과목 이름 앞뒤 공백 제거

    df = df[(df["점수"] >= 0) & (df["점수"] <= 100)]  # 4) 0~100 밖의 점수 삭제
    print("범위 밖 제거", len(df))

    df["점수"] = df["점수"].astype(int)  # 빈 칸 때문에 실수가 된 점수를 정수로 되돌림
    return df


def 수학만(df):
    """과목이 '수학'인 행만 남긴다."""
    return df[df["과목"] == "수학"]


def 일반_90점이상(df):
    """1반이면서 90점 이상인 행만 남긴다."""
    return df[(df["반"] == "1반") & (df["점수"] >= 90)]


def 반별평균(df):
    """반 이름을 키로 하는 평균 점수 Series (소수 둘째 자리 반올림)."""
    return df.groupby("반")["점수"].mean().round(2)


def 과목반평균(df):
    """과목 × 반 평균 표 (행: 과목, 열: 반)."""
    return df.groupby(["과목", "반"])["점수"].mean().round(2).unstack()


def 과목반인원(df):
    """과목 × 반 인원 수 표."""
    return df.groupby(["과목", "반"])["점수"].count().unstack()


def 반별통계(df):
    """반별 개수 · 평균 · 중앙값 · 최댓값을 한 표로."""
    return df.groupby("반")["점수"].agg(["count", "mean", "median", "max"]).round(2)


if __name__ == "__main__":
    원본 = pd.read_csv("scores_2026.csv")

    print("=== STEP 1 진단 ===")
    진단(원본)

    print("\n=== STEP 2 정제 ===")
    df = 정제(원본)
    print("반 종류  ", sorted(df["반"].unique()))
    print("과목 종류", sorted(df["과목"].unique()))

    print("\n=== STEP 3-① 필터링 ===")
    print("수학 행 수          ", len(수학만(df)))
    print("1반 & 90점 이상 행 수", len(일반_90점이상(df)))

    print("\n=== STEP 3-② 그룹화 ===")
    print(반별평균(df))
    print(과목반평균(df))
    print(과목반인원(df))

    print("\n=== STEP 3-③ 통계 ===")
    print(반별통계(df))

    print("\n=== 검증 ② 합계·개수 일치 ===")
    print("그룹 합의 합", df.groupby("반")["점수"].sum().sum(), "/ 전체 합", df["점수"].sum())
    print("그룹 개수 합", df.groupby("반")["점수"].count().sum(), "/ 전체 행", len(df))

    print("\n=== 검증 ④ 스팟 체크: 1반 수학 ===")
    값 = df[(df["반"] == "1반") & (df["과목"] == "수학")]["점수"]
    print(값.tolist(), "합", 값.sum(), "개수", len(값), "평균", 값.mean())
