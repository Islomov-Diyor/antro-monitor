from datetime import date, timedelta
from decimal import Decimal
import pytest
from apps.geography.models import Region, District, School, ResidenceType
from apps.participants.models import Participant, StudyVisit, ConsentStatus, SexChoices
from apps.participants.identity.models import ParticipantIdentity
from apps.calculations.calculator import ScientificCalculationService
from apps.measurements.models import MeasurementType, AnthropometricValue, QualityStatus

@pytest.mark.django_db
def test_exact_age_months_calculation():
    """Exact age in months is calculated as days_diff / 30.4375."""
    region = Region.objects.create(code="UZ-TST", name_uz="Test Region", name_ru="Тест", name_en="Test")
    district = District.objects.create(region=region, name_uz="Test District", name_ru="Тест", name_en="Test")
    school = School.objects.create(district=district, code="SCH-01", name="Test School 1")

    # Child born on 2014-01-01, visit on 2024-01-01 -> exactly 10 calendar years = 3652 days
    birth_date = date(2014, 1, 1)
    visit_date = date(2024, 1, 1)
    days_diff = (visit_date - birth_date).days

    participant = Participant.objects.create(
        study_code="AM-TEST01",
        sex=SexChoices.MALE,
        birth_date=birth_date,
        school=school,
        enrollment_date=date(2023, 9, 1),
        consent_status=ConsentStatus.CONFIRMED
    )

    visit = StudyVisit.objects.create(
        participant=participant,
        visit_number=1,
        visit_date=visit_date
    )

    expected_months = round(Decimal(days_diff) / Decimal('30.4375'), 2)
    assert visit.age_months_exact == expected_months
    # ~120 months
    assert 119.5 <= float(visit.age_months_exact) <= 120.5

@pytest.mark.django_db
def test_derived_indices_calculation():
    """Tests automatic calculation of BMI and WHtR from measurement values."""
    region = Region.objects.create(code="UZ-TST2", name_uz="Test Reg", name_ru="Тест", name_en="Test")
    district = District.objects.create(region=region, name_uz="Test Dist", name_ru="Тест", name_en="Test")
    school = School.objects.create(district=district, code="SCH-02", name="Test School 2")

    participant = Participant.objects.create(
        study_code="AM-TEST02",
        sex=SexChoices.FEMALE,
        birth_date=date(2012, 5, 10),
        school=school,
        enrollment_date=date(2023, 9, 1),
        consent_status=ConsentStatus.CONFIRMED
    )

    visit = StudyVisit.objects.create(
        participant=participant,
        visit_number=1,
        visit_date=date(2024, 5, 10)
    )

    m_height, _ = MeasurementType.objects.get_or_create(
        code="HEIGHT_STANDING",
        defaults={'name_uz': "Bo'y", 'unit': 'cm', 'precision_digits': 1, 'tolerance_limit': Decimal('0.5')}
    )
    m_weight, _ = MeasurementType.objects.get_or_create(
        code="WEIGHT",
        defaults={'name_uz': "Vazn", 'unit': 'kg', 'precision_digits': 1, 'tolerance_limit': Decimal('0.2')}
    )
    m_waist, _ = MeasurementType.objects.get_or_create(
        code="WAIST_CIRC",
        defaults={'name_uz': "Bel", 'unit': 'cm', 'precision_digits': 1, 'tolerance_limit': Decimal('0.5')}
    )

    # Height = 150.0 cm, Weight = 45.0 kg -> BMI = 45 / (1.5^2) = 20.0
    AnthropometricValue.objects.create(visit=visit, measurement_type=m_height, replicate_number=1, value=Decimal('150.0'))
    AnthropometricValue.objects.create(visit=visit, measurement_type=m_height, replicate_number=2, value=Decimal('150.0'))
    AnthropometricValue.objects.create(visit=visit, measurement_type=m_weight, replicate_number=1, value=Decimal('45.0'))
    AnthropometricValue.objects.create(visit=visit, measurement_type=m_weight, replicate_number=2, value=Decimal('45.0'))
    AnthropometricValue.objects.create(visit=visit, measurement_type=m_waist, replicate_number=1, value=Decimal('60.0'))
    AnthropometricValue.objects.create(visit=visit, measurement_type=m_waist, replicate_number=2, value=Decimal('60.0'))

    results = ScientificCalculationService.calculate_for_visit(visit)
    res_dict = {r['indicator_code']: r for r in results}

    assert 'BMI' in res_dict
    assert res_dict['BMI']['value'] == Decimal('20.0')

    assert 'WAIST_HEIGHT_RATIO' in res_dict
    # WHtR = 60 / 150 = 0.400
    assert res_dict['WAIST_HEIGHT_RATIO']['value'] == Decimal('0.400')

@pytest.mark.django_db
def test_participant_identity_isolated_table():
    """Confirms child identity is in a separate 1-to-1 table from the participant model."""
    region = Region.objects.create(code="UZ-TST3", name_uz="Test Reg", name_ru="Тест", name_en="Test")
    district = District.objects.create(region=region, name_uz="Test Dist", name_ru="Тест", name_en="Test")
    school = School.objects.create(district=district, code="SCH-03", name="Test School 3")

    participant = Participant.objects.create(
        study_code="AM-TEST03",
        sex=SexChoices.MALE,
        birth_date=date(2015, 3, 1),
        school=school,
        enrollment_date=date(2023, 9, 1),
        consent_status=ConsentStatus.CONFIRMED
    )

    # Participant table itself does NOT contain first_name, last_name, or parent_phone
    assert not hasattr(participant, 'first_name')
    assert not hasattr(participant, 'contact_phone')

    # Identity table holds the PII
    identity = ParticipantIdentity.objects.create(
        participant=participant,
        first_name="Alisher",
        last_name="Navoiy",
        contact_phone="+998901234567"
    )
    assert identity.first_name == "Alisher"
    assert participant.identity.contact_phone == "+998901234567"

