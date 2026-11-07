import json
import numpy as np
import pandas as pd
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.utils.translation import gettext_lazy as _
from .stats_engine import BiostatisticsEngine
from apps.geography.models import Region
from apps.measurements.models import MeasurementType

INDICATOR_OPTIONS = [
    ('HEIGHT_STANDING', "Bo'y uzunligi (Standing Height, cm)"),
    ('WEIGHT', "Tana vazni (Body Weight, kg)"),
    ('BMI', "Tana vazni indeksi (BMI, kg/m²)"),
    ('HEIGHT_FOR_AGE_Z', "Bo'y Z-score (WHO 2007 HFA-Z)"),
    ('BMI_FOR_AGE_Z', "TVI Z-score (WHO 2007 BFA-Z)"),
    ('WAIST_CIRC', "Bel aylanasi (Waist circumference, cm)"),
    ('WAIST_HEIGHT_RATIO', "Bel / Bo'y nisbati (WHtR)"),
    ('SUM_OF_SKINFOLDS', "Teri-yog' burmalari yig'indisi (Sum of skinfolds, mm)"),
    ('HEIGHT_SITTING', "O'tirgan holdagi bo'y (Sitting height, cm)"),
    ('LEG_LENGTH', "Oyoq uzunligi (Leg length, cm)"),
]

@login_required
def cross_sectional_view(request):
    """
    Cross-Sectional Biostatistical Analysis:
    - Descriptive stats by age/sex/residence/region (Mean, SD, Median, Min-Max, 95% CI)
    - Normality check (Shapiro-Wilk)
    - Hypothesis tests (t-test / Mann-Whitney, ANOVA / Kruskal-Wallis) with justification
    - Multiple linear regression
    - Chart.js visualization
    """
    indicator = request.GET.get('indicator', 'HEIGHT_STANDING')
    sex = request.GET.get('sex', '')
    region_id = request.GET.get('region', '')
    min_age = int(request.GET.get('min_age', 7))
    max_age = int(request.GET.get('max_age', 17))
    group_by = request.GET.get('group_by', 'age_bracket') # age_bracket, age_group, sex, residence, region
    comparison = request.GET.get('comparison', 'sex') # sex, residence, region
    bonferroni = request.GET.get('bonferroni', '') == '1'

    # Fetch dataset
    df = BiostatisticsEngine.get_dataset(
        indicator_code=indicator,
        sex=sex if sex else None,
        region_id=int(region_id) if region_id else None,
        min_age_years=min_age,
        max_age_years=max_age
    )

    regions = Region.objects.all()
    selected_indicator_label = dict(INDICATOR_OPTIONS).get(indicator, indicator)

    # 1. Overall & Grouped Descriptive Statistics
    overall_stats = BiostatisticsEngine.calculate_descriptive(df['value']) if len(df) > 0 else None
    overall_normality = BiostatisticsEngine.test_normality(df['value']) if len(df) > 0 else None

    grouped_results = []
    chart_labels = []
    chart_means = []
    chart_ci_lowers = []
    chart_ci_uppers = []

    if len(df) > 0:
        group_column = {
            'age_bracket': 'age_bracket',
            'age_group': 'age_group',
            'sex': 'sex_label',
            'residence': 'residence_label',
            'region': 'region_name',
        }.get(group_by, 'age_bracket')

        # Sort keys logically
        groups = df.groupby(group_column)
        for g_name, g_df in groups:
            desc = BiostatisticsEngine.calculate_descriptive(g_df['value'])
            norm = BiostatisticsEngine.test_normality(g_df['value'])
            grouped_results.append({
                'group_name': g_name,
                'desc': desc,
                'normality': norm
            })
            chart_labels.append(str(g_name))
            chart_means.append(desc['mean'])
            chart_ci_lowers.append(desc['ci_lower'])
            chart_ci_uppers.append(desc['ci_upper'])

    # 2. Hypothesis Testing
    hypothesis_result = None
    if len(df) > 0:
        if comparison == 'sex':
            males = df[df['sex'] == 'M']['value']
            females = df[df['sex'] == 'F']['value']
            hypothesis_result = BiostatisticsEngine.compare_two_groups(
                males, females, label1="O'g'il bolalar (Boys)", label2="Qiz bolalar (Girls)"
            )
        elif comparison == 'residence':
            urban = df[df['residence_type'] == 'URBAN']['value']
            rural = df[df['residence_type'] == 'RURAL']['value']
            hypothesis_result = BiostatisticsEngine.compare_two_groups(
                urban, rural, label1="Shahar (Urban)", label2="Qishloq (Rural)"
            )
        elif comparison == 'region':
            reg_dict = {reg_name: reg_df['value'] for reg_name, reg_df in df.groupby('region_name')}
            hypothesis_result = BiostatisticsEngine.compare_multiple_groups(
                reg_dict, apply_bonferroni=bonferroni
            )

    # 3. Multiple Linear Regression Model
    regression_result = None
    if len(df) >= 10:
        regression_result = BiostatisticsEngine.run_multiple_regression(df)

    # 4. Pearson & Spearman Correlation (Selected indicator vs Age)
    correlation_result = None
    if len(df) >= 3:
        correlation_result = BiostatisticsEngine.calculate_correlation(df['age_years_exact'], df['value'])

    # 5. Chi-Square Test of Independence (Age brackets vs Residence)
    chi_square_result = None
    if len(df) >= 10:
        contingency = pd.crosstab(df['age_bracket'], df['residence_label'])
        chi_res = BiostatisticsEngine.test_chi_square(contingency)
        if chi_res:
            chi_res['table_html'] = contingency.to_html(classes="table table-sm table-bordered text-center align-middle mb-0")
            chi_square_result = chi_res

    return render(request, 'analytics/cross_sectional.html', {
        'indicator_options': INDICATOR_OPTIONS,
        'selected_indicator': indicator,
        'selected_indicator_label': selected_indicator_label,
        'selected_sex': sex,
        'selected_region': region_id,
        'min_age': min_age,
        'max_age': max_age,
        'group_by': group_by,
        'comparison': comparison,
        'bonferroni': bonferroni,
        'regions': regions,
        'total_observations': len(df),
        'overall_stats': overall_stats,
        'overall_normality': overall_normality,
        'grouped_results': grouped_results,
        'hypothesis_result': hypothesis_result,
        'regression_result': regression_result,
        'correlation_result': correlation_result,
        'chi_square_result': chi_square_result,
        'chart_labels_json': json.dumps(chart_labels),
        'chart_means_json': json.dumps(chart_means),
        'chart_ci_lowers_json': json.dumps(chart_ci_lowers),
        'chart_ci_uppers_json': json.dumps(chart_ci_uppers),
    })

@login_required
def longitudinal_view(request):
    """
    Longitudinal Growth Dynamics & Mixed-Effects Models:
    - Trajectories for children with >= 2 visits
    - Annual height velocity and BMI dynamics
    - statsmodels Linear Mixed-Effects Models (MixedLM)
    """
    indicator = request.GET.get('indicator', 'HEIGHT_STANDING')
    selected_indicator_label = dict(INDICATOR_OPTIONS).get(indicator, indicator)

    df = BiostatisticsEngine.get_dataset(indicator_code=indicator)
    
    # Filter participants with >= 2 visits
    multi_codes = df['study_code'].value_counts()
    multi_codes = multi_codes[multi_codes >= 2].index.tolist() if len(df) > 0 else []
    long_df = df[df['study_code'].isin(multi_codes)].copy() if len(multi_codes) > 0 else pd.DataFrame()

    # Trajectories for Chart.js spaghetti plot (limit to top 15 for visual clarity)
    sample_codes = multi_codes[:15]
    trajectories = []
    colors = ['#2563EB', '#DC2626', '#059669', '#D97706', '#7C3AED', '#0891B2', '#EA580C', '#4F46E5', '#16A34A', '#0284C7', '#E11D48', '#8B5CF6', '#F59E0B', '#10B981', '#6366F1']
    
    for i, code in enumerate(sample_codes):
        sub = long_df[long_df['study_code'] == code].sort_values('visit_number')
        points = [{'x': round(r['age_years_exact'], 2), 'y': r['value']} for _, r in sub.iterrows()]
        trajectories.append({
            'label': f"{code} ({sub.iloc[0]['sex_label']})",
            'data': points,
            'borderColor': colors[i % len(colors)],
            'backgroundColor': colors[i % len(colors)],
            'tension': 0.1,
            'pointRadius': 4,
            'borderWidth': 2,
            'fill': False,
        })

    # Annual Height Velocity Summary
    velocity_df = BiostatisticsEngine.get_dataset(indicator_code='HEIGHT_VELOCITY')
    velocity_by_age = []
    if len(velocity_df) > 0:
        for age_br, grp in velocity_df.groupby('age_bracket'):
            m_grp = grp[grp['sex'] == 'M']['value']
            f_grp = grp[grp['sex'] == 'F']['value']
            velocity_by_age.append({
                'age_bracket': age_br,
                'boys_mean': round(float(np.mean(m_grp)), 2) if len(m_grp) > 0 else None,
                'boys_n': len(m_grp),
                'girls_mean': round(float(np.mean(f_grp)), 2) if len(f_grp) > 0 else None,
                'girls_n': len(f_grp),
            })

    # Mixed-Effects Model
    mixedlm_result = BiostatisticsEngine.run_longitudinal_mixedlm(indicator)

    return render(request, 'analytics/longitudinal.html', {
        'indicator_options': INDICATOR_OPTIONS,
        'selected_indicator': indicator,
        'selected_indicator_label': selected_indicator_label,
        'multi_participants_count': len(multi_codes),
        'total_longitudinal_visits': len(long_df),
        'trajectories_json': json.dumps(trajectories),
        'velocity_by_age': velocity_by_age,
        'mixedlm_result': mixedlm_result,
    })
