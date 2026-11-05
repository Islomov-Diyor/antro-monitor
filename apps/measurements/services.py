import statistics
from decimal import Decimal
from .models import QualityStatus, AnthropometricValue, MeasurementType

class MeasurementQCService:
    @staticmethod
    def resolve_final_value(measurement_type: MeasurementType, values: list[float | Decimal]):
        """
        Implements the scientific quality control resolution:
        1. Two replicates minimum.
        2. If abs(r1 - r2) <= tolerance: final = mean(r1, r2)
        3. If abs(r1 - r2) > tolerance: requires replicate 3, final = median(r1, r2, r3)
        4. Plausibility check: flags suspicious values outside biological range.
        """
        if not values:
            return None, QualityStatus.VALID, "No data"

        clean_vals = [float(v) for v in values if v is not None]
        if not clean_vals:
            return None, QualityStatus.VALID, "No data"

        tolerance = float(measurement_type.tolerance_limit)

        if len(clean_vals) == 1:
            final_val = clean_vals[0]
            status = QualityStatus.VALID
            msg = "Single replicate"
        elif len(clean_vals) == 2:
            r1, r2 = clean_vals[0], clean_vals[1]
            diff = abs(r1 - r2)
            if diff <= tolerance:
                final_val = (r1 + r2) / 2.0
                status = QualityStatus.VALID
                msg = f"Mean of 2 replicates (diff={diff:.2f} <= {tolerance:.2f})"
            else:
                final_val = (r1 + r2) / 2.0
                status = QualityStatus.REPLICATE_MISMATCH
                msg = f"Tolerance exceeded (diff={diff:.2f} > {tolerance:.2f}). 3rd replicate recommended!"
        else: # 3 or more
            final_val = float(statistics.median(clean_vals[:3]))
            status = QualityStatus.VALID
            msg = f"Median of 3 replicates: {final_val:.2f}"

        # Biological plausibility evaluation
        if measurement_type.min_plausible_value is not None:
            if final_val < float(measurement_type.min_plausible_value):
                status = QualityStatus.OUT_OF_RANGE_SUSPICIOUS
                msg += f" | Flagged: below plausible limit ({measurement_type.min_plausible_value})"

        if measurement_type.max_plausible_value is not None:
            if final_val > float(measurement_type.max_plausible_value):
                status = QualityStatus.OUT_OF_RANGE_SUSPICIOUS
                msg += f" | Flagged: exceeds plausible limit ({measurement_type.max_plausible_value})"

        return round(Decimal(str(final_val)), measurement_type.precision_digits), status, msg

    @staticmethod
    def get_visit_measurements_summary(visit):
        """
        Returns a dict of {measurement_code: {'final_value': Decimal, 'unit': str, 'status': str, 'replicates': list}}
        """
        values_qs = visit.anthropometric_values.select_related('measurement_type').order_by('measurement_type__display_order', 'replicate_number')
        grouped = {}
        for av in values_qs:
            code = av.measurement_type.code
            if code not in grouped:
                grouped[code] = {
                    'type': av.measurement_type,
                    'replicates': []
                }
            grouped[code]['replicates'].append(av.value)

        summary = {}
        for code, data in grouped.items():
            final_val, status, msg = MeasurementQCService.resolve_final_value(data['type'], data['replicates'])
            summary[code] = {
                'type': data['type'],
                'final_value': final_val,
                'status': status,
                'message': msg,
                'replicates': data['replicates']
            }
        return summary

