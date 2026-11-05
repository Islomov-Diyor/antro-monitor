from decimal import Decimal
import pytest
from apps.measurements.models import MeasurementType, QualityStatus, MeasurementCategory
from apps.measurements.services import MeasurementQCService

@pytest.fixture
def height_measurement_type():
    return MeasurementType(
        code="HEIGHT_STANDING",
        name_uz="Tik turgan holdagi bo'y",
        unit="cm",
        precision_digits=1,
        category=MeasurementCategory.BODY_SIZE,
        tolerance_limit=Decimal('0.5'),
        min_plausible_value=Decimal('90.0'),
        max_plausible_value=Decimal('210.0')
    )

def test_replicates_within_tolerance_uses_mean(height_measurement_type):
    """If delta <= 0.5, final value is mean(r1, r2) with status VALID."""
    vals = [140.2, 140.4] # delta = 0.2 <= 0.5
    final_val, status, msg = MeasurementQCService.resolve_final_value(height_measurement_type, vals)
    assert final_val == Decimal('140.3')
    assert status == QualityStatus.VALID

def test_replicates_exceeding_tolerance_flags_mismatch(height_measurement_type):
    """If delta > 0.5, status is REPLICATE_MISMATCH."""
    vals = [140.0, 141.0] # delta = 1.0 > 0.5
    final_val, status, msg = MeasurementQCService.resolve_final_value(height_measurement_type, vals)
    assert status == QualityStatus.REPLICATE_MISMATCH

def test_three_replicates_uses_median(height_measurement_type):
    """When 3 replicates are provided, final value is median(r1, r2, r3)."""
    vals = [140.0, 141.0, 140.4]
    final_val, status, msg = MeasurementQCService.resolve_final_value(height_measurement_type, vals)
    assert final_val == Decimal('140.4') # median of 140.0, 140.4, 141.0
    assert status == QualityStatus.VALID

def test_biological_plausibility_flagging(height_measurement_type):
    """Values outside min/max plausible range are flagged OUT_OF_RANGE_SUSPICIOUS (never deleted)."""
    # Below min plausible (90.0)
    vals_low = [60.0, 60.2]
    _, status_low, msg_low = MeasurementQCService.resolve_final_value(height_measurement_type, vals_low)
    assert status_low == QualityStatus.OUT_OF_RANGE_SUSPICIOUS
    assert "below plausible limit" in msg_low

    # Above max plausible (210.0)
    vals_high = [225.0, 225.1]
    _, status_high, msg_high = MeasurementQCService.resolve_final_value(height_measurement_type, vals_high)
    assert status_high == QualityStatus.OUT_OF_RANGE_SUSPICIOUS
    assert "exceeds plausible limit" in msg_high

