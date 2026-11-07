import io
from datetime import date
from decimal import Decimal
from pathlib import Path
import pytest
from django.core.management import call_command
from apps.reports.pdf_generator import generate_participant_pdf
from apps.references.services import NationalReferenceService
from apps.participants.models import Participant, StudyVisit, SexChoices, ConsentStatus
from apps.geography.models import Region, District, School
from apps.calculations.models import CalculatedResult
from apps.references.models import WhoReferenceLms, NationalReferenceCurve, ApprovalStatus

@pytest.mark.django_db
def test_individual_pdf_generation():
    """Validates that generate_participant_pdf generates a valid PDF with %PDF- header."""
    region = Region.objects.create(code="UZ-PDF", name_uz="PDF Region")
    district = District.objects.create(region=region, name_uz="PDF District")
    school = School.objects.create(district=district, code="SCH-PDF", name="PDF School")

    participant = Participant.objects.create(
        study_code="AM-PDF001",
        sex=SexChoices.MALE,
        birth_date=date(2013, 5, 1),
        school=school,
        enrollment_date=date(2023, 9, 1),
        consent_status=ConsentStatus.CONFIRMED
    )

    visit = StudyVisit.objects.create(
        participant=participant,
        visit_number=1,
        visit_date=date(2024, 5, 1)
    )

    CalculatedResult.objects.create(
        visit=visit,
        indicator_code='HEIGHT_FOR_AGE_Z',
        value=Decimal('142.5'),
        unit='cm',
        z_score=Decimal('0.15'),
        percentile=Decimal('56.0'),
        classification="Me'yor (Normal)"
    )

    pdf_buffer = generate_participant_pdf(participant)
    pdf_bytes = pdf_buffer.getvalue()

    assert len(pdf_bytes) > 1000
    # PDF magic number %PDF-
    assert pdf_bytes.startswith(b'%PDF-')

@pytest.mark.django_db
def test_national_reference_service():
    """Validates sample readiness evaluation and dual curve comparison interface."""
    eval_res = NationalReferenceService.evaluate_sample_readiness(
        indicator='HEIGHT_FOR_AGE',
        sex='M'
    )

    assert 'strata' in eval_res
    assert 'overall_progress' in eval_res
    assert len(eval_res['strata']) == 11 # ages 7 to 17

    # Test dual curve comparison returns list
    dual_data = NationalReferenceService.get_dual_curve_comparison('HEIGHT_FOR_AGE', 'M')
    assert isinstance(dual_data, list)

@pytest.mark.django_db
def test_backup_database_command(tmp_path):
    """Validates that backup_database creates a valid backup file with metadata."""
    backup_dir = tmp_path / "test_backups"
    call_command('backup_database', dest=str(backup_dir))

    backups = list(backup_dir.glob("anthro_backup_*.sqlite3"))
    assert len(backups) == 1
    assert backups[0].stat().st_size > 0


@pytest.mark.django_db
def test_additional_research_data_and_protocols_view(client):
    """Validates Module 8 (Protocols) and Module 9 (Additional Research Data) models & views."""
    from django.contrib.auth import get_user_model
    from apps.participants.models import AdditionalResearchData, PhysicalActivityLevel
    from apps.references.models import ResearchProtocol
    from apps.measurements.models import Instrument, MeasurementType

    User = get_user_model()
    admin = User.objects.create_superuser('test_admin', 'admin@t.uz', 'Pass123!')
    client.force_login(admin)

    region = Region.objects.create(code="UZ-T3", name_uz="T3 Region")
    district = District.objects.create(region=region, name_uz="T3 District")
    school = School.objects.create(district=district, code="SCH-T3", name="T3 School")

    p = Participant.objects.create(
        study_code="AM-T3001",
        sex=SexChoices.FEMALE,
        birth_date=date(2012, 1, 1),
        school=school,
        enrollment_date=date(2023, 9, 1),
        consent_status=ConsentStatus.CONFIRMED
    )
    v = StudyVisit.objects.create(participant=p, visit_number=1, visit_date=date(2024, 1, 1))

    # Test AdditionalResearchData model
    ad = AdditionalResearchData.objects.create(
        visit=v,
        physical_activity_level=PhysicalActivityLevel.HIGH,
        sports_hours_per_week=Decimal('6.0'),
        screen_time_hours_per_day=Decimal('1.5'),
        sleep_hours_per_day=Decimal('9.0')
    )
    assert ad.sports_hours_per_week == Decimal('6.0')

    # Test Additional Data List view
    resp_ad = client.get('/participants/additional-data/')
    assert resp_ad.status_code == 200
    assert b"AM-T3001" in resp_ad.content

    # Test Protocols view (Module 8)
    ResearchProtocol.objects.create(
        title="SOP Test Protocol",
        version="1.0",
        approval_date=date(2026, 1, 1),
        approval_status='ACTIVE'
    )
    resp_proto = client.get('/references/protocols/')
    assert resp_proto.status_code == 200
    assert b"SOP Test Protocol" in resp_proto.content


