import math
from decimal import Decimal
from django.db.models import Count
from apps.participants.models import Participant, StudyVisit
from apps.references.models import WhoReferenceLms, NationalReferenceCurve, CurveModelType, ApprovalStatus
from apps.calculations.lms_engine import calculate_lms_zscore, calculate_percentile_from_z

class NationalReferenceService:
    """
    Service interface for Uzbekistan National Growth Reference Curves.
    Designed for future plugging in of R (gamlss) / Python quantile regression smoothing algorithms.
    WHO and National results are strictly separated.
    """

    MIN_SUBJECTS_PER_STRATA = 200 # International recommendation for reference curve development

    @staticmethod
    def evaluate_sample_readiness(indicator: str, sex: str, region_id: int = None):
        """
        Evaluates whether the collected sample is statistically sufficient
        to derive national reference curves (requires at least 200 children per age-year stratum).
        """
        visits_qs = StudyVisit.objects.filter(
            participant__sex=sex
        )
        if region_id:
            visits_qs = visits_qs.filter(participant__school__district__region_id=region_id)

        # Count participants across ages 7 to 17
        strata_counts = {}
        for age in range(7, 18):
            min_m = age * 12
            max_m = (age + 1) * 12 - 1
            count = visits_qs.filter(
                age_months_exact__gte=Decimal(str(min_m)),
                age_months_exact__lte=Decimal(str(max_m))
            ).values('participant').distinct().count()

            strata_counts[f"{age} yosh"] = {
                'age_years': age,
                'count': count,
                'target': NationalReferenceService.MIN_SUBJECTS_PER_STRATA,
                'percent': round(min(100.0, (count / NationalReferenceService.MIN_SUBJECTS_PER_STRATA) * 100), 1),
                'is_sufficient': count >= NationalReferenceService.MIN_SUBJECTS_PER_STRATA
            }

        total_collected = sum(s['count'] for s in strata_counts.values())
        total_target = len(strata_counts) * NationalReferenceService.MIN_SUBJECTS_PER_STRATA
        is_fully_ready = all(s['is_sufficient'] for s in strata_counts.values())

        return {
            'indicator': indicator,
            'sex': sex,
            'total_collected': total_collected,
            'total_target': total_target,
            'overall_progress': round((total_collected / total_target) * 100, 1),
            'is_fully_ready': is_fully_ready,
            'strata': strata_counts,
            'disclaimer': "DIQQAT: Milliy me'yorlar reprezentativ tanlanma to'langach R/GAMLSS orqali hisoblanadi. Hozirda skaffold holatida."
        }

    @staticmethod
    def calculate_national_zscore(X: float, indicator: str, sex: str, age_months: int):
        """
        Computes Z-score using Uzbekistan National Reference Curves if approved records exist.
        Strictly kept separate from WHO calculations.
        """
        curve = NationalReferenceCurve.objects.filter(
            indicator=indicator,
            sex=sex,
            age_months=age_months,
            approval_status__in=[ApprovalStatus.PEER_REVIEW, ApprovalStatus.OFFICIAL]
        ).first()

        if not curve:
            return None, None, "Milliy me'yoriy parametrlar tasdiqlanmagan (Scaffold)"

        z = calculate_lms_zscore(
            X=X,
            L=float(curve.L),
            M=float(curve.M),
            S=float(curve.S),
            apply_tail_adjustment=False
        )
        perc = calculate_percentile_from_z(z)
        return round(Decimal(str(z)), 3), round(Decimal(str(perc)), 1), curve.version

    @staticmethod
    def get_dual_curve_comparison(indicator: str, sex: str):
        """
        Retrieves WHO 2007 median (P50) and National median (P50) across 61 to 228 months
        for dual comparison visualization.
        """
        who_qs = WhoReferenceLms.objects.filter(
            indicator=indicator, sex=sex
        ).order_by('age_months').values('age_months', 'M')

        nat_qs = NationalReferenceCurve.objects.filter(
            indicator=indicator, sex=sex
        ).order_by('age_months').values('age_months', 'M')

        nat_dict = {row['age_months']: float(row['M']) for row in nat_qs}

        comparison = []
        for row in who_qs:
            m = row['age_months']
            comparison.append({
                'age_months': m,
                'age_years': round(m / 12.0, 1),
                'who_p50': float(row['M']),
                'national_p50': nat_dict.get(m, None)
            })

        return comparison

