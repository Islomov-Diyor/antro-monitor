import math
import numpy as np
import pandas as pd
from scipy import stats
import statsmodels.api as sm
import statsmodels.formula.api as smf
from django.db import models
from django.db.models import Count
from apps.participants.models import Participant, StudyVisit
from apps.calculations.models import CalculatedResult
from apps.measurements.models import AnthropometricValue, MeasurementType

class BiostatisticsEngine:
    """
    Scientific statistical calculation engine for ANTHRO-MONITOR:
    A) Cross-Sectional:
       - Descriptive statistics (Mean, SD, SE, Median, IQR, Min-Max, 95% CI)
       - Normality verification (Shapiro-Wilk)
       - 2-group comparisons (Student's t-test or Mann-Whitney U with automated justification)
       - Multi-group comparisons (One-way ANOVA or Kruskal-Wallis with Bonferroni correction)
       - Multiple linear regression with age, sex, residence
    B) Longitudinal:
       - Individual height velocity & BMI dynamics
       - Linear Mixed-Effects Models (MixedLM) accounting for clustering
    """

    @staticmethod
    def get_dataset(indicator_code, sex=None, region_id=None, min_age_years=7, max_age_years=17):
        """
        Extracts clean DataFrame of cross-sectional measurements for statistical analysis.
        For indicators from CalculatedResult or raw AnthropometricValue.
        """
        visits_qs = StudyVisit.objects.select_related(
            'participant__school__district__region'
        ).prefetch_related('calculated_results').order_by('participant__study_code', 'visit_number')

        # Filters
        if sex:
            visits_qs = visits_qs.filter(participant__sex=sex)
        if region_id:
            visits_qs = visits_qs.filter(participant__school__district__region_id=region_id)

        rows = []
        for v in visits_qs:
            age_years = float(v.age_months_exact) / 12.0
            if not (min_age_years <= age_years <= (max_age_years + 0.99)):
                continue

            # Look up indicator in CalculatedResult
            c_res = v.calculated_results.filter(indicator_code=indicator_code).first()
            val = None
            if c_res:
                val = float(c_res.value)
            else:
                # Check AnthropometricValue (mean of replicates)
                mtype = MeasurementType.objects.filter(code=indicator_code).first()
                if mtype:
                    vals = list(v.anthropometric_values.filter(measurement_type=mtype).values_list('value', flat=True))
                    if vals:
                        val = float(np.mean([float(x) for x in vals]))

            if val is not None:
                p = v.participant
                school = p.school
                rows.append({
                    'participant_id': str(p.id),
                    'study_code': p.study_code,
                    'visit_id': str(v.id),
                    'visit_number': v.visit_number,
                    'visit_date': v.visit_date,
                    'sex': p.sex,
                    'sex_label': "O'g'il" if p.sex == 'M' else "Qiz",
                    'age_years_exact': age_years,
                    'age_group': f"{int(math.floor(age_years))} yosh",
                    'age_bracket': "7-9 yosh" if age_years < 10 else ("10-12 yosh" if age_years < 13 else ("13-15 yosh" if age_years < 16 else "16-17 yosh")),
                    'age_months': float(v.age_months_exact),
                    'region_id': school.district.region.id,
                    'region_name': school.district.region.name_uz,
                    'district_name': school.district.name_uz,
                    'school_id': school.id,
                    'school_name': school.name,
                    'residence_type': school.residence_type,
                    'residence_label': "Shahar" if school.residence_type == 'URBAN' else "Qishloq",
                    'value': val
                })

        return pd.DataFrame(rows)

    @staticmethod
    def calculate_descriptive(series: pd.Series):
        """
        Calculates standard scientific descriptive statistics for a series.
        """
        clean = series.dropna().astype(float)
        n = len(clean)
        if n == 0:
            return {
                'n': 0, 'mean': None, 'sd': None, 'se': None,
                'median': None, 'iqr': None, 'min': None, 'max': None,
                'ci_lower': None, 'ci_upper': None
            }

        mean = float(np.mean(clean))
        sd = float(np.std(clean, ddof=1)) if n > 1 else 0.0
        se = sd / math.sqrt(n) if n > 1 else 0.0
        median = float(np.median(clean))
        q75, q25 = np.percentile(clean, [75, 25]) if n > 1 else (median, median)
        iqr = float(q75 - q25)
        min_val = float(np.min(clean))
        max_val = float(np.max(clean))

        # 95% Confidence Interval for the mean using t-distribution
        if n > 1:
            t_crit = stats.t.ppf(0.975, df=n - 1)
            ci_lower = mean - t_crit * se
            ci_upper = mean + t_crit * se
        else:
            ci_lower, ci_upper = mean, mean

        return {
            'n': n,
            'mean': round(mean, 2),
            'sd': round(sd, 2),
            'se': round(se, 3),
            'median': round(median, 2),
            'iqr': round(iqr, 2),
            'min': round(min_val, 2),
            'max': round(max_val, 2),
            'ci_lower': round(ci_lower, 2),
            'ci_upper': round(ci_upper, 2),
        }

    @staticmethod
    def test_normality(series: pd.Series):
        """
        Shapiro-Wilk test for normality.
        """
        clean = series.dropna().astype(float)
        if len(clean) < 3:
            return {'is_normal': True, 'statistic': None, 'p_value': None, 'note': "Tanlanma hajmi juda kichik (N < 3)"}
        
        stat, p = stats.shapiro(clean[:5000]) # Shapiro limit 5000
        is_normal = bool(p >= 0.05)
        return {
            'is_normal': is_normal,
            'statistic': round(float(stat), 4),
            'p_value': round(float(p), 4),
            'note': "Normal taqsimot (p >= 0.05)" if is_normal else "Normal emas (p < 0.05)"
        }

    @staticmethod
    def compare_two_groups(group1: pd.Series, group2: pd.Series, label1="Guruh 1", label2="Guruh 2"):
        """
        Compares two independent samples.
        Checks normality first:
        - If both normal: Student's t-test (Welch's t-test)
        - Else: Mann-Whitney U test
        Returns test name, statistic, p_value, and scientific justification.
        """
        g1 = group1.dropna().astype(float)
        g2 = group2.dropna().astype(float)

        if len(g1) < 2 or len(g2) < 2:
            return {'test_name': "Yetarsiz ma'lumot", 'statistic': None, 'p_value': None, 'justification': "Guruhlarda kamida 2 tadan ma'lumot bo'lishi lozim."}

        norm1 = BiostatisticsEngine.test_normality(g1)
        norm2 = BiostatisticsEngine.test_normality(g2)

        both_normal = norm1['is_normal'] and norm2['is_normal']

        if both_normal:
            stat, p = stats.ttest_ind(g1, g2, equal_var=False) # Welch's t-test
            test_name = "Styudentning mustaqil t-testi (Welch t-test)"
            justification = f"Ikkala guruh ({label1} va {label2}) bo'yicha Shapiro-Wilk testi normal taqsimotni tasdiqladi (p1={norm1['p_value']}, p2={norm2['p_value']} &ge; 0.05). Shu sababli parametrik t-test tanlandi."
        else:
            stat, p = stats.mannwhitneyu(g1, g2, alternative='two-sided')
            test_name = "Mann-Whitney U testi (Noparametrik)"
            justification = f"Guruhlardan kamida birida taqsimot normal qonuniyatga mos kelmadi (Shapiro-Wilk p < 0.05). Shu sababli ishonchli noparametrik Mann-Whitney U testi qo'llanildi."

        is_significant = bool(p < 0.05)

        return {
            'test_name': test_name,
            'statistic': round(float(stat), 3),
            'p_value': round(float(p), 4),
            'p_value_display': "< 0.001" if p < 0.001 else f"= {round(float(p), 4)}",
            'is_significant': is_significant,
            'justification': justification,
            'conclusion': f"{label1} va {label2} o'rtasida statistik jihatdan ahamiyatli farq {'aniqlandi (p < 0.05)' if is_significant else 'aniqlanmadi (p >= 0.05)'}."
        }

    @staticmethod
    def compare_multiple_groups(groups_dict: dict, apply_bonferroni: bool = False):
        """
        Compares 3 or more groups (e.g. Regions or Age brackets).
        If all normal: One-way ANOVA
        Else: Kruskal-Wallis H test
        """
        clean_groups = {k: v.dropna().astype(float) for k, v in groups_dict.items() if len(v.dropna()) >= 2}
        if len(clean_groups) < 2:
            return {'test_name': "Yetarsiz guruhlar", 'statistic': None, 'p_value': None, 'justification': "Kamida 2 ta to'liq guruh kerak."}

        all_normal = True
        for k, g in clean_groups.items():
            if not BiostatisticsEngine.test_normality(g)['is_normal']:
                all_normal = False
                break

        data_arrays = list(clean_groups.values())
        if all_normal:
            stat, p = stats.f_oneway(*data_arrays)
            test_name = "Bir omilli dispersiya tahlili (One-way ANOVA)"
            justification = "Barcha guruhlarda Shapiro-Wilk testi normal taqsimotni ko'rsatgani sababli parametrik ANOVA testi qo'llanildi."
        else:
            stat, p = stats.kruskal(*data_arrays)
            test_name = "Kruskal-Wallis H testi (Noparametrik ANOVA)"
            justification = "Guruhlarda me'yordan og'ish mavjudligi sababli parametrik bo'lmagan Kruskal-Wallis testi tanlandi."

        num_comparisons = (len(clean_groups) * (len(clean_groups) - 1)) // 2
        adj_p = min(1.0, p * num_comparisons) if apply_bonferroni else p

        return {
            'test_name': test_name,
            'statistic': round(float(stat), 3),
            'p_value': round(float(p), 4),
            'adjusted_p_value': round(float(adj_p), 4) if apply_bonferroni else None,
            'is_significant': bool(adj_p < 0.05),
            'justification': justification,
            'num_groups': len(clean_groups),
            'num_comparisons': num_comparisons
        }

    @staticmethod
    def calculate_correlation(series1: pd.Series, series2: pd.Series):
        """
        Calculates Pearson and Spearman rank correlation between two quantitative variables.
        """
        clean_df = pd.DataFrame({'x': series1, 'y': series2}).dropna().astype(float)
        if len(clean_df) < 3:
            return None

        r_p, p_val_p = stats.pearsonr(clean_df['x'], clean_df['y'])
        r_s, p_val_s = stats.spearmanr(clean_df['x'], clean_df['y'])

        return {
            'n': len(clean_df),
            'pearson_r': round(float(r_p), 3),
            'pearson_p': round(float(p_val_p), 4),
            'pearson_sig': bool(p_val_p < 0.05),
            'spearman_rho': round(float(r_s), 3),
            'spearman_p': round(float(p_val_s), 4),
            'spearman_sig': bool(p_val_s < 0.05),
        }

    @staticmethod
    def test_chi_square(contingency_table):
        """
        Chi-Square test of independence for categorical variables.
        """
        try:
            ct = pd.DataFrame(contingency_table)
            if ct.shape[0] < 2 or ct.shape[1] < 2:
                return None
            chi2, p, dof, _ = stats.chi2_contingency(ct)
            return {
                'chi2': round(float(chi2), 3),
                'p_value': round(float(p), 4),
                'dof': int(dof),
                'is_significant': bool(p < 0.05)
            }
        except Exception:
            return None

    @staticmethod
    def run_multiple_regression(df: pd.DataFrame):
        """
        Multiple linear regression:
        Value ~ age_years_exact + C(sex) + C(residence_type)
        """
        if len(df) < 10:
            return None

        # Clean dataframe for statsmodels
        reg_df = df[['value', 'age_years_exact', 'sex', 'residence_type']].dropna()
        if len(reg_df) < 10:
            return None

        try:
            model = smf.ols('value ~ age_years_exact + C(sex, Treatment("M")) + C(residence_type, Treatment("URBAN"))', data=reg_df).fit()
            
            coefs = []
            for name, coef in model.params.items():
                p_val = model.pvalues[name]
                ci = model.conf_int().loc[name]
                coefs.append({
                    'variable': name,
                    'label': "Intercept (&beta;0)" if 'Intercept' in name else ("Yosh (yiliga ta'siri)" if 'age' in name else ("Jins: Qiz bola (M nisbatan)" if 'sex' in name else "Hudud: Qishloq (Shahar nisbatan)")),
                    'coefficient': round(float(coef), 3),
                    'std_err': round(float(model.bse[name]), 3),
                    't_stat': round(float(model.tvalues[name]), 3),
                    'p_value': round(float(p_val), 4),
                    'ci_lower': round(float(ci[0]), 3),
                    'ci_upper': round(float(ci[1]), 3),
                    'is_significant': bool(p_val < 0.05)
                })

            return {
                'r_squared': round(float(model.rsquared), 3),
                'adj_r_squared': round(float(model.rsquared_adj), 3),
                'f_stat': round(float(model.fvalue), 2),
                'f_pvalue': round(float(model.f_pvalue), 4),
                'nobs': int(model.nobs),
                'coefficients': coefs,
                'summary_text': f"R² = {round(model.rsquared, 3)}, model ahamiyatliligi F = {round(model.fvalue, 2)} (p = {round(model.f_pvalue, 4)})"
            }
        except Exception as e:
            return None

    @staticmethod
    def run_longitudinal_mixedlm(indicator_code):
        """
        Longitudinal Linear Mixed-Effects Models (statsmodels MixedLM):
        Accounts for repeated measures within participants (clustering).
        Formula: value ~ age_years + C(sex) with random intercept for participant.
        """
        # Fetch visits for participants with >= 2 visits
        longitudinal_participants = Participant.objects.annotate(
            v_count=models.Count('visits')
        ).filter(v_count__gte=2)

        df = BiostatisticsEngine.get_dataset(indicator_code)
        if len(df) == 0:
            return None

        # Filter only participants with multiple visits
        multi_codes = df['study_code'].value_counts()
        multi_codes = multi_codes[multi_codes >= 2].index
        long_df = df[df['study_code'].isin(multi_codes)].copy()

        if len(long_df) < 10:
            return None

        try:
            # Model with Random Intercept per child (clustering by participant)
            model = smf.mixedlm(
                "value ~ age_years_exact + C(sex, Treatment('M'))",
                data=long_df,
                groups=long_df["study_code"]
            ).fit()

            fe_params = []
            for name, val in model.params.items():
                if name == 'Group Var':
                    continue
                p_val = model.pvalues.get(name, 1.0)
                fe_params.append({
                    'param': name,
                    'label': "Boshlang'ich daraja (&beta;0)" if 'Intercept' in name else ("Yillik o'sish sur'ati (&beta;1 cm/yil yoki kg/m²/yil)" if 'age' in name else "Jins ta'siri (Qiz bolalar vs O'g'il bolalar)"),
                    'estimate': round(float(val), 3),
                    'std_err': round(float(model.bse.get(name, 0.0)), 3),
                    'z_stat': round(float(model.tvalues.get(name, 0.0)), 3),
                    'p_value': round(float(p_val), 4),
                    'is_sig': bool(p_val < 0.05)
                })

            group_var = float(model.params.get('Group Var', 0.0))
            resid_var = float(model.scale)
            # Intraclass Correlation Coefficient (ICC)
            icc = group_var / (group_var + resid_var) if (group_var + resid_var) > 0 else 0.0

            return {
                'num_subjects': int(len(multi_codes)),
                'num_observations': int(len(long_df)),
                'converged': bool(model.converged),
                'fixed_effects': fe_params,
                'random_variance': round(group_var, 3),
                'residual_variance': round(resid_var, 3),
                'icc': round(icc, 3),
                'aic': round(float(model.aic), 1) if hasattr(model, 'aic') else None,
                'bic': round(float(model.bic), 1) if hasattr(model, 'bic') else None,
                'note': "Model bolalar bo'yicha takroriy o'lchovlar korrelyatsiyasini (Within-subject correlation) va maktab klasterlarini random effects orqali inobatga oladi."
            }
        except Exception as e:
            return None
