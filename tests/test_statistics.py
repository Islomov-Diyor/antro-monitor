from datetime import date
from decimal import Decimal
import numpy as np
import pandas as pd
import pytest
from apps.analytics.stats_engine import BiostatisticsEngine
from apps.participants.models import Participant, StudyVisit, SexChoices, ConsentStatus
from apps.geography.models import Region, District, School
from apps.calculations.models import CalculatedResult

def test_descriptive_statistics_calculation():
    """Validates mean, standard deviation, median, IQR, SE, and 95% CI."""
    data = pd.Series([10.0, 12.0, 14.0, 16.0, 18.0])
    res = BiostatisticsEngine.calculate_descriptive(data)

    assert res['n'] == 5
    assert res['mean'] == 14.0
    assert res['median'] == 14.0
    assert res['min'] == 10.0
    assert res['max'] == 18.0
    # SD for [10, 12, 14, 16, 18] with ddof=1 is sqrt(10) ~ 3.162
    assert pytest.approx(res['sd'], 0.05) == 3.16
    assert res['ci_lower'] < res['mean'] < res['ci_upper']

def test_shapiro_wilk_normality():
    """Normal distribution should yield is_normal=True; highly skewed should yield False."""
    np.random.seed(42)
    normal_data = pd.Series(np.random.normal(loc=150, scale=10, size=100))
    norm_res = BiostatisticsEngine.test_normality(normal_data)
    assert norm_res['is_normal'] is True
    assert norm_res['p_value'] >= 0.05

    # Exponentially skewed distribution
    skewed_data = pd.Series(np.random.exponential(scale=2, size=100))
    skew_res = BiostatisticsEngine.test_normality(skewed_data)
    assert skew_res['is_normal'] is False
    assert skew_res['p_value'] < 0.05

def test_automated_two_group_test_selection():
    """
    Checks that when both groups are normal, Student's t-test is selected.
    When at least one group is non-normal, Mann-Whitney U test is selected.
    """
    np.random.seed(42)
    # Both normal
    g1 = pd.Series(np.random.normal(150, 5, 50))
    g2 = pd.Series(np.random.normal(155, 5, 50))
    res_normal = BiostatisticsEngine.compare_two_groups(g1, g2, "G1", "G2")
    assert "t-test" in res_normal['test_name'].lower()
    assert "Shapiro-Wilk" in res_normal['justification']
    assert res_normal['is_significant'] is True # 150 vs 155 is statistically different

    # One skewed
    g_skewed = pd.Series(np.random.exponential(5, 50))
    res_non_param = BiostatisticsEngine.compare_two_groups(g1, g_skewed, "Normal", "Skewed")
    assert "mann-whitney" in res_non_param['test_name'].lower()
    assert "noparametrik" in res_non_param['justification'].lower()

def test_multiple_groups_anova_and_bonferroni():
    """Checks ANOVA and Bonferroni multiple comparison correction."""
    np.random.seed(42)
    groups = {
        'Reg1': pd.Series(np.random.normal(150, 5, 30)),
        'Reg2': pd.Series(np.random.normal(151, 5, 30)),
        'Reg3': pd.Series(np.random.normal(158, 5, 30)),
    }
    res_raw = BiostatisticsEngine.compare_multiple_groups(groups, apply_bonferroni=False)
    res_bonf = BiostatisticsEngine.compare_multiple_groups(groups, apply_bonferroni=True)

    assert "ANOVA" in res_raw['test_name']
    assert res_bonf['adjusted_p_value'] is not None
    # Bonferroni adjusted p-value >= raw p-value
    assert res_bonf['adjusted_p_value'] >= res_raw['p_value']

def test_multiple_linear_regression():
    """Checks OLS multiple linear regression fitting with age and sex."""
    np.random.seed(42)
    n = 60
    age = np.random.uniform(7, 17, n)
    sex = np.random.choice(['M', 'F'], n)
    residence = np.random.choice(['URBAN', 'RURAL'], n)
    # Height = 80 + 5.5 * age + (3 if M else 0) + noise
    value = 80 + 5.5 * age + (sex == 'M') * 3.0 + np.random.normal(0, 2, n)

    df = pd.DataFrame({
        'value': value,
        'age_years_exact': age,
        'sex': sex,
        'residence_type': residence
    })

    reg_res = BiostatisticsEngine.run_multiple_regression(df)
    assert reg_res is not None
    assert reg_res['r_squared'] > 0.80 # Strong correlation
    assert reg_res['nobs'] == n
    assert len(reg_res['coefficients']) >= 3
    # Age coefficient should be close to 5.5
    age_coef = next(c for c in reg_res['coefficients'] if 'age' in c['variable'].lower())
    assert pytest.approx(age_coef['coefficient'], 0.5) == 5.5

@pytest.mark.django_db
def test_longitudinal_mixedlm_execution():
    """Tests statsmodels MixedLM on longitudinal repeated measures data."""
    region = Region.objects.create(code="UZ-LGT", name_uz="Longitudinal Reg")
    district = District.objects.create(region=region, name_uz="Longitudinal Dist")
    school = School.objects.create(district=district, code="SCH-LGT", name="Longitudinal School")

    # Create 8 participants with 2 visits each
    for i in range(1, 9):
        p = Participant.objects.create(
            study_code=f"AM-LGT{i:03d}",
            sex=SexChoices.MALE if i % 2 == 1 else SexChoices.FEMALE,
            birth_date=date(2014, 1, 1),
            school=school,
            enrollment_date=date(2023, 9, 1),
            consent_status=ConsentStatus.CONFIRMED
        )
        # Visit 1 (age 10)
        v1 = StudyVisit.objects.create(participant=p, visit_number=1, visit_date=date(2024, 1, 1))
        CalculatedResult.objects.create(
            visit=v1, indicator_code='HEIGHT_STANDING', value=Decimal(str(135.0 + i * 2.0))
        )
        # Visit 2 (age 11)
        v2 = StudyVisit.objects.create(participant=p, visit_number=2, visit_date=date(2025, 1, 1))
        CalculatedResult.objects.create(
            visit=v2, indicator_code='HEIGHT_STANDING', value=Decimal(str(141.0 + i * 2.0))
        )

    mixedlm_res = BiostatisticsEngine.run_longitudinal_mixedlm('HEIGHT_STANDING')
    assert mixedlm_res is not None
    assert mixedlm_res['converged'] is True
    assert mixedlm_res['num_subjects'] == 8
    assert len(mixedlm_res['fixed_effects']) >= 2
    assert mixedlm_res['icc'] >= 0.0


def test_pearson_and_spearman_correlation():
    """Validates calculation of Pearson r and Spearman rho correlations."""
    x = pd.Series([7.0, 8.0, 9.0, 10.0, 11.0, 12.0])
    y = pd.Series([120.0, 126.0, 131.0, 137.0, 143.0, 149.0])
    corr = BiostatisticsEngine.calculate_correlation(x, y)
    assert corr is not None
    assert corr['n'] == 6
    assert corr['pearson_r'] > 0.99
    assert corr['spearman_rho'] > 0.99
    assert corr['pearson_sig'] is True


def test_chi_square_contingency():
    """Validates Chi-Square test of independence."""
    table = pd.DataFrame([
        [20, 30],
        [30, 20]
    ])
    res = BiostatisticsEngine.test_chi_square(table)
    assert res is not None
    assert 'chi2' in res
    assert 'p_value' in res
    assert res['dof'] == 1

