from datetime import date
from decimal import Decimal
import openpyxl
import pytest
from apps.reports.excel_exporter import generate_scientific_excel_export
from apps.accounts.models import User, UserRole
from apps.geography.models import Region, District, School
from apps.participants.models import Participant, StudyVisit, ConsentStatus, SexChoices
from apps.audit.models import AuditLog, AuditAction

@pytest.mark.django_db
def test_scientific_excel_export_structure():
    """Validates that openpyxl generates an Excel workbook with 3 required scientific sheets."""
    region = Region.objects.create(code="UZ-EX", name_uz="Export Reg")
    district = District.objects.create(region=region, name_uz="Export Dist")
    school = School.objects.create(district=district, code="SCH-EX", name="Export School")

    user = User.objects.create(username="exporter", role=UserRole.SCIENTIFIC_SUPERVISOR)

    participant = Participant.objects.create(
        study_code="AM-EXP001",
        sex=SexChoices.MALE,
        birth_date=date(2013, 1, 1),
        school=school,
        enrollment_date=date(2023, 9, 1),
        consent_status=ConsentStatus.CONFIRMED
    )

    StudyVisit.objects.create(
        participant=participant,
        visit_number=1,
        visit_date=date(2024, 1, 1)
    )

    excel_io = generate_scientific_excel_export(user)
    wb = openpyxl.load_workbook(excel_io)

    # 3 sheets required
    assert "Ishtirokchilar va Tashriflar" in wb.sheetnames
    assert "O'lchovlar va Z-score" in wb.sheetnames
    assert "Ilmiy metama'lumotlar" in wb.sheetnames

    ws1 = wb["Ishtirokchilar va Tashriflar"]
    assert ws1.cell(row=2, column=1).value == "AM-EXP001"

@pytest.mark.django_db
def test_audit_log_signal():
    """Validates that creating an entity writes an audit log entry."""
    region = Region.objects.create(code="UZ-AUD", name_uz="Audit Reg")
    district = District.objects.create(region=region, name_uz="Audit Dist")
    school = School.objects.create(district=district, code="SCH-AUD", name="Audit School")

    initial_count = AuditLog.objects.count()

    participant = Participant.objects.create(
        study_code="AM-AUD001",
        sex=SexChoices.FEMALE,
        birth_date=date(2014, 2, 2),
        school=school,
        enrollment_date=date(2023, 9, 1),
        consent_status=ConsentStatus.CONFIRMED
    )

    assert AuditLog.objects.count() > initial_count
    latest_log = AuditLog.objects.latest('timestamp')
    assert latest_log.model_name == 'Participant'
    assert latest_log.object_id == str(participant.pk)
    assert latest_log.action == AuditAction.CREATE

