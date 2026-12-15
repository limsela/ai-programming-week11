# test_find_max.py
import pytest
from score_utils import find_max


# ──────────────────────────────
# 1. 정상 케이스
# ──────────────────────────────
class TestNormal:
    def test_max_in_middle(self):
        assert find_max([3, 9, 2, 5]) == 9

    def test_max_at_first(self):
        assert find_max([10, 3, 7, 1]) == 10

    def test_max_at_last(self):
        # 마지막 원소가 최댓값인 경우: 현재 코드의 버그를 잡아내는 핵심 테스트
        assert find_max([1, 4, 2, 8]) == 8

    def test_sorted_ascending(self):
        assert find_max([1, 2, 3, 4, 5]) == 5

    def test_sorted_descending(self):
        assert find_max([5, 4, 3, 2, 1]) == 5

    def test_all_negative(self):
        assert find_max([-7, -3, -10, -5]) == -3

    def test_mixed_sign(self):
        assert find_max([-2, 0, 3, -8]) == 3

    def test_floats(self):
        assert find_max([88.5, 92.25, 79.0]) == pytest.approx(92.25)

    def test_int_and_float_mixed(self):
        assert find_max([90, 90.5, 89]) == 90.5

    def test_tuple_input(self):
        # 인덱싱과 len()이 되는 시퀀스라면 동작해야 함
        assert find_max((4, 1, 6)) == 6

    @pytest.mark.parametrize(
        "scores, expected",
        [
            ([50, 70, 60], 70),
            ([100, 0], 100),
            ([0, 100], 100),         # 원소 2개 + 최댓값이 마지막
            ([3, 3, 1], 3),
            ([1, 3, 3], 3),
        ],
    )
    def test_parametrized(self, scores, expected):
        assert find_max(scores) == expected


# ──────────────────────────────
# 2. 경계값 케이스
# ──────────────────────────────
class TestBoundary:
    def test_single_element(self):
        assert find_max([42]) == 42

    def test_two_elements_first_bigger(self):
        assert find_max([9, 1]) == 9

    def test_two_elements_second_bigger(self):
        # 원소 2개일 때 현재 코드는 반복문을 아예 돌지 않음 → 버그 노출
        assert find_max([1, 9]) == 9

    def test_all_same_values(self):
        assert find_max([7, 7, 7, 7]) == 7

    def test_zero_only(self):
        assert find_max([0]) == 0

    def test_score_range_limits(self):
        # 점수 범위가 0~100이라고 가정했을 때의 양 끝값
        assert find_max([0, 100]) == 100
        assert find_max([100, 0]) == 100

    def test_very_large_and_small_numbers(self):
        assert find_max([-10**18, 10**18, 0]) == 10**18

    def test_infinity(self):
        assert find_max([1, float("inf"), 3]) == float("inf")
        assert find_max([float("-inf"), -1]) == -1

    def test_large_list_max_at_end(self):
        data = list(range(10_000))   # 0 ~ 9999, 최댓값이 맨 끝
        assert find_max(data) == 9999

    def test_does_not_modify_input(self):
        data = [3, 1, 2]
        find_max(data)
        assert data == [3, 1, 2]


# ──────────────────────────────
# 3. 예외 케이스
# ──────────────────────────────
class TestExceptions:
    def test_empty_list_raises_index_error(self):
        with pytest.raises(IndexError):
            find_max([])

    def test_none_raises_type_error(self):
        with pytest.raises(TypeError):
            find_max(None)

    def test_non_sequence_raises_type_error(self):
        with pytest.raises(TypeError):
            find_max(123)

    def test_set_raises_type_error(self):
        # set은 인덱싱(scores[0])이 안 됨
        with pytest.raises(TypeError):
            find_max({1, 2, 3})

    def test_mixed_incomparable_types_raises_type_error(self):
        # int와 str은 크기 비교가 안 됨
        with pytest.raises(TypeError):
            find_max([1, "a", 3])
