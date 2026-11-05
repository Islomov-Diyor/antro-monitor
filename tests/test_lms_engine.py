import json
import math
from pathlib import Path
import pytest
from apps.calculations.lms_engine import (
    calculate_lms_zscore,
    calculate_percentile_from_z,
    classify_bmi_for_age,
    classify_height_for_age
)

@pytest.fixture
def who_test_vectors():
    fixture_path = Path(__file__).resolve().parent / 'fixtures' / 'who_anthroplus_vectors.json'
    with open(fixture_path, 'r', encoding='utf-8') as f:
        return json.load(f)

def test_lms_median_gives_zero_zscore():
    """When X == M, Z-score must be mathematically exactly 0.0 regardless of L and S."""
    z = calculate_lms_zscore(X=140.0, L=1.0, M=140.0, S=0.04)
    assert abs(z) < 1e-7

    z_skewed = calculate_lms_zscore(X=18.5, L=-1.5, M=18.5, S=0.12)
    assert abs(z_skewed) < 1e-7

def test_lms_zero_L_case():
    """When L == 0, the formula must degenerate to ln(X/M) / S."""
    X = 22.10341836
    M = 20.0
    S = 0.10
    expected = math.log(X / M) / S # approx 1.0

    z = calculate_lms_zscore(X=X, L=0.0, M=M, S=S)
    assert pytest.approx(z, 0.001) == 1.0

def test_who_tail_adjustment_for_extreme_bmi():
    """
    When Z > 3 in BMI-for-age with apply_tail_adjustment=True,
    the formula applies restricted linear extrapolation.
    """
    # Using high BMI to trigger Z > 3
    z_raw = calculate_lms_zscore(X=35.0, L=-1.45, M=17.80, S=0.125, apply_tail_adjustment=False)
    z_adj = calculate_lms_zscore(X=35.0, L=-1.45, M=17.80, S=0.125, apply_tail_adjustment=True)

    # Both must be > 3, but the adjusted Z avoids extreme non-linear explosion
    assert z_raw > 3.0
    assert z_adj > 3.0
    assert z_adj != z_raw

def test_percentile_calculation():
    """Z = 0 -> 50th percentile, Z = 1.96 -> 97.5th percentile, Z = -1.96 -> 2.5th percentile."""
    assert pytest.approx(calculate_percentile_from_z(0.0), 0.1) == 50.0
    assert pytest.approx(calculate_percentile_from_z(1.95996), 0.1) == 97.5
    assert pytest.approx(calculate_percentile_from_z(-1.95996), 0.1) == 2.5

def test_bmi_classifications():
    assert classify_bmi_for_age(-3.5) == "O'ta ozg'inlik (Severe thinness)"
    assert classify_bmi_for_age(-2.5) == "Ozg'inlik (Thinness)"
    assert classify_bmi_for_age(0.0) == "Me'yor (Normal)"
    assert classify_bmi_for_age(1.5) == "Ortiqcha vazn (Overweight)"
    assert classify_bmi_for_age(2.5) == "Semizlik (Obesity)"

def test_height_classifications():
    assert classify_height_for_age(-2.5) == "Past bo'ylilik (Stunting)"
    assert classify_height_for_age(-1.5) == "O'rtacha past bo'y (Mild shortness)"
    assert classify_height_for_age(0.5) == "Me'yor (Normal)"
    assert classify_height_for_age(2.5) == "Baland bo'ylilik (Tall stature)"

def test_who_fixture_vectors(who_test_vectors):
    """Verifies calculation against the structured WHO test vector fixture."""
    hfa_data = who_test_vectors['height_for_age']
    for case in hfa_data:
        z = calculate_lms_zscore(
            X=case['height_cm'],
            L=case['L'],
            M=case['M'],
            S=case['S']
        )
        assert pytest.approx(z, 0.05) == case['expected_z']
        if 'expected_classification' in case:
            assert classify_height_for_age(z) == case['expected_classification']

def test_non_positive_inputs_raise_error():
    with pytest.raises(ValueError):
        calculate_lms_zscore(X=-5.0, L=1.0, M=140.0, S=0.04)
    with pytest.raises(ValueError):
        calculate_lms_zscore(X=140.0, L=1.0, M=0.0, S=0.04)

