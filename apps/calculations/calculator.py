import math
from decimal import Decimal
from django.utils import timezone
from .models import CalculatedResult
from .lms_engine import (
    calculate_lms_zscore,
    calculate_percentile_from_z,
    classify_bmi_for_age,
    classify_height_for_age,
    ALGORITHM_VERSION,
    WHO_REFERENCE_VERSION
)
from apps.measurements.services import MeasurementQCService
from apps.references.models import WhoReferenceLms, IndicatorChoices

class ScientificCalculationService:
    @staticmethod
    def calculate_for_visit(visit):
        """
        Calculates all derived anthropometric indicators, WHO 2007 Z-scores,
        and longitudinal velocities for a given StudyVisit.
        """
        qc_summary = MeasurementQCService.get_visit_measurements_summary(visit)
        participant = visit.participant
        sex = participant.sex
        age_months_round = int(round(float(visit.age_months_exact)))

        results_to_save = []

        # Helper to retrieve final float value
        def get_val(code):
            item = qc_summary.get(code)
            if item and item['final_value'] is not None:
                return float(item['final_value'])
            return None

        height = get_val('HEIGHT_STANDING') # cm
        weight = get_val('WEIGHT')          # kg
        height_sitting = get_val('HEIGHT_SITTING')
        waist = get_val('WAIST_CIRC')
        hip = get_val('HIP_CIRC')
        shoulder = get_val('SHOULDER_WIDTH')
        pelvic = get_val('PELVIC_WIDTH')
        leg = get_val('LEG_LENGTH')
        
        sf_triceps = get_val('SKINFOLD_TRICEPS')
        sf_biceps = get_val('SKINFOLD_BICEPS')
        sf_subscapular = get_val('SKINFOLD_SUBSCAPULAR')
        sf_suprailiac = get_val('SKINFOLD_SUPRAILIAC')

        # 1. Body Mass Index (BMI)
        bmi = None
        if height and weight and height > 0:
            height_m = height / 100.0
            bmi = weight / (height_m * height_m)
            results_to_save.append({
                'indicator_code': 'BMI',
                'indicator_name': "Tana vazni indeksi (BMI)",
                'value': Decimal(str(round(bmi, 2))),
                'unit': 'kg/m²',
                'z_score': None,
                'percentile': None,
                'classification': '',
            })

        # 2. WHO 2007 Height-for-age Z-score and Percentile
        if height and 61 <= age_months_round <= 228:
            lms_hfa = WhoReferenceLms.objects.filter(
                indicator=IndicatorChoices.HEIGHT_FOR_AGE,
                sex=sex,
                age_months=age_months_round
            ).first()

            if lms_hfa:
                z_hfa = calculate_lms_zscore(
                    X=height,
                    L=float(lms_hfa.L),
                    M=float(lms_hfa.M),
                    S=float(lms_hfa.S),
                    apply_tail_adjustment=False
                )
                perc_hfa = calculate_percentile_from_z(z_hfa)
                class_hfa = classify_height_for_age(z_hfa)
                results_to_save.append({
                    'indicator_code': 'HEIGHT_FOR_AGE_Z',
                    'indicator_name': "Bo'y uzunligi / Yosh (WHO 2007 Z-score)",
                    'value': Decimal(str(round(height, 2))),
                    'unit': 'cm',
                    'z_score': Decimal(str(round(z_hfa, 3))),
                    'percentile': Decimal(str(round(perc_hfa, 1))),
                    'classification': class_hfa,
                })

        # 3. WHO 2007 BMI-for-age Z-score and Percentile (with tail adjustment)
        if bmi and 61 <= age_months_round <= 228:
            lms_bfa = WhoReferenceLms.objects.filter(
                indicator=IndicatorChoices.BMI_FOR_AGE,
                sex=sex,
                age_months=age_months_round
            ).first()

            if lms_bfa:
                z_bfa = calculate_lms_zscore(
                    X=bmi,
                    L=float(lms_bfa.L),
                    M=float(lms_bfa.M),
                    S=float(lms_bfa.S),
                    apply_tail_adjustment=True # Mandatory for BMI-for-age
                )
                perc_bfa = calculate_percentile_from_z(z_bfa)
                class_bfa = classify_bmi_for_age(z_bfa)
                results_to_save.append({
                    'indicator_code': 'BMI_FOR_AGE_Z',
                    'indicator_name': "TVI / Yosh (WHO 2007 BMI-for-age Z-score)",
                    'value': Decimal(str(round(bmi, 2))),
                    'unit': 'kg/m²',
                    'z_score': Decimal(str(round(z_bfa, 3))),
                    'percentile': Decimal(str(round(perc_bfa, 1))),
                    'classification': class_bfa,
                })

        # 4. Waist-to-Height Ratio (WHtR)
        if waist and height and height > 0:
            whtr = waist / height
            results_to_save.append({
                'indicator_code': 'WAIST_HEIGHT_RATIO',
                'indicator_name': "Bel aylanasi / Bo'y nisbati (WHtR)",
                'value': Decimal(str(round(whtr, 3))),
                'unit': 'indeks',
                'z_score': None,
                'percentile': None,
                'classification': 'Me\'yor' if whtr <= 0.5 else 'Kardiovaskulyar xavf (WHtR > 0.5)',
            })

        # 5. Sitting Height Ratio
        if height_sitting and height and height > 0:
            shr = (height_sitting / height) * 100.0
            results_to_save.append({
                'indicator_code': 'SITTING_HEIGHT_RATIO',
                'indicator_name': "O'tirgan holdagi bo'y indeksi",
                'value': Decimal(str(round(shr, 2))),
                'unit': '%',
                'z_score': None,
                'percentile': None,
                'classification': '',
            })

        # 6. Leg Length to Height Ratio
        if leg and height and height > 0:
            llr = (leg / height) * 100.0
            results_to_save.append({
                'indicator_code': 'LEG_LENGTH_RATIO',
                'indicator_name': "Oyoq uzunligi / Bo'y nisbati",
                'value': Decimal(str(round(llr, 2))),
                'unit': '%',
                'z_score': None,
                'percentile': None,
                'classification': '',
            })

        # 7. Shoulder to Pelvic Width Ratio
        if shoulder and pelvic and pelvic > 0:
            spr = shoulder / pelvic
            results_to_save.append({
                'indicator_code': 'SHOULDER_PELVIC_RATIO',
                'indicator_name': "Yelka kengligi / Chanoq kengligi nisbati",
                'value': Decimal(str(round(spr, 2))),
                'unit': 'indeks',
                'z_score': None,
                'percentile': None,
                'classification': '',
            })

        # 8. Sum of Skinfolds
        skinfold_vals = [v for v in [sf_triceps, sf_biceps, sf_subscapular, sf_suprailiac] if v is not None]
        if skinfold_vals:
            sum_sf = sum(skinfold_vals)
            results_to_save.append({
                'indicator_code': 'SUM_OF_SKINFOLDS',
                'indicator_name': "Teri-yog' burmalari yig'indisi",
                'value': Decimal(str(round(sum_sf, 1))),
                'unit': 'mm',
                'z_score': None,
                'percentile': None,
                'classification': f"{len(skinfold_vals)} ta burma asosida",
            })

        # 9. Annual Height Velocity between consecutive visits
        if height:
            prev_visit = participant.visits.filter(
                visit_number__lt=visit.visit_number
            ).order_by('-visit_number').first()

            if prev_visit:
                prev_qc = MeasurementQCService.get_visit_measurements_summary(prev_visit)
                prev_h_item = prev_qc.get('HEIGHT_STANDING')
                if prev_h_item and prev_h_item['final_value'] is not None:
                    prev_h = float(prev_h_item['final_value'])
                    days = (visit.visit_date - prev_visit.visit_date).days
                    if days > 30: # At least 1 month apart
                        years = days / 365.25
                        velocity = (height - prev_h) / years
                        results_to_save.append({
                            'indicator_code': 'HEIGHT_VELOCITY',
                            'indicator_name': "Yillik bo'y o'sish tezligi (Velocity)",
                            'value': Decimal(str(round(velocity, 2))),
                            'unit': 'cm/yil',
                            'z_score': None,
                            'percentile': None,
                            'classification': f"Tashrif #{prev_visit.visit_number} va #{visit.visit_number} oralig'ida",
                        })

        # Upsert CalculatedResult records
        for item in results_to_save:
            CalculatedResult.objects.update_or_create(
                visit=visit,
                indicator_code=item['indicator_code'],
                defaults={
                    'indicator_name': item['indicator_name'],
                    'value': item['value'],
                    'unit': item['unit'],
                    'z_score': item['z_score'],
                    'percentile': item['percentile'],
                    'classification': item['classification'],
                    'reference_version': WHO_REFERENCE_VERSION,
                    'algorithm_version': ALGORITHM_VERSION,
                }
            )

        return results_to_save

