import io
from datetime import datetime
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from django.utils import timezone
from apps.participants.models import Participant, StudyVisit
from apps.calculations.models import CalculatedResult
from apps.measurements.services import MeasurementQCService

def generate_scientific_excel_export(user, region_id=None):
    """
    Builds a publication-grade, multi-sheet Excel (.xlsx) workbook using openpyxl.
    Sheets:
      1. Participants & Visits
      2. Anthropometric & Z-scores
      3. Scientific Metadata & Protocol
    """
    wb = openpyxl.Workbook()

    # Style definitions
    header_fill = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid") # Dark Royal Blue
    header_font = Font(name="Segoe UI", size=11, bold=True, color="FFFFFF")
    data_font = Font(name="Segoe UI", size=10)
    meta_title_font = Font(name="Segoe UI", size=14, bold=True, color="1E3A8A")
    meta_bold = Font(name="Segoe UI", size=10, bold=True)
    border_thin = Border(
        left=Side(style='thin', color='E2E8F0'),
        right=Side(style='thin', color='E2E8F0'),
        top=Side(style='thin', color='E2E8F0'),
        bottom=Side(style='thin', color='E2E8F0')
    )
    align_center = Alignment(horizontal="center", vertical="center")
    align_left = Alignment(horizontal="left", vertical="center")

    # Sheet 1: Participants & Demographics
    ws1 = wb.active
    ws1.title = "Ishtirokchilar va Tashriflar"

    headers1 = [
        "Tadqiqot kodi (ID)", "Jinsi", "Tug'ilgan sana", "Viloyat",
        "Tuman / Shahar", "Maktab", "Hudud turi", "Rozilik holati",
        "Tashrif #", "Tashrif sanasi", "Aniq yosh (oy)", "Hisoblangan yosh (yil)"
    ]
    ws1.append(headers1)
    for col_num in range(1, len(headers1) + 1):
        cell = ws1.cell(row=1, column=col_num)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = align_center

    # Sheet 2: Anthropometry & WHO 2007 Calculations
    ws2 = wb.create_sheet(title="O'lchovlar va Z-score")
    headers2 = [
        "Tadqiqot kodi (ID)", "Tashrif #", "Bo'y (cm)", "Vazn (kg)",
        "TVI (BMI kg/m²)", "Bo'y Z-score (WHO)", "Bo'y persentil (%)", "Bo'y toifasi",
        "TVI Z-score (WHO)", "TVI persentil (%)", "TVI toifasi",
        "Bel/Bo'y (WHtR)", "O'tirish bo'y (%)", "Yillik tezlik (cm/yil)"
    ]
    ws2.append(headers2)
    for col_num in range(1, len(headers2) + 1):
        cell = ws2.cell(row=1, column=col_num)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = align_center

    # Query visits
    visits_qs = StudyVisit.objects.select_related(
        'participant__school__district__region'
    ).prefetch_related('calculated_results').order_by('participant__study_code', 'visit_number')

    if user.is_regional_operator and user.assigned_region_id:
        visits_qs = visits_qs.filter(participant__school__district__region_id=user.assigned_region_id)
    elif region_id:
        visits_qs = visits_qs.filter(participant__school__district__region_id=region_id)

    row1_idx = 2
    row2_idx = 2

    for v in visits_qs:
        p = v.participant
        school = p.school
        district = school.district
        region = district.region
        age_years = round(float(v.age_months_exact) / 12.0, 2)

        # Sheet 1 row
        ws1.append([
            p.study_code,
            p.get_sex_display(),
            p.birth_date.strftime('%Y-%m-%d'),
            region.name_uz,
            district.name_uz,
            school.name,
            school.get_residence_type_display(),
            p.get_consent_status_display(),
            v.visit_number,
            v.visit_date.strftime('%Y-%m-%d'),
            float(v.age_months_exact),
            age_years
        ])
        for c in range(1, len(headers1) + 1):
            cell = ws1.cell(row=row1_idx, column=c)
            cell.font = data_font
            cell.border = border_thin
            if c in [1, 2, 3, 7, 8, 9, 10]:
                cell.alignment = align_center
            elif c in [11, 12]:
                cell.alignment = align_center
        row1_idx += 1

        # Extract calculated values
        res_map = {r.indicator_code: r for r in v.calculated_results.all()}
        qc_map = MeasurementQCService.get_visit_measurements_summary(v)

        h_val = float(qc_map['HEIGHT_STANDING']['final_value']) if 'HEIGHT_STANDING' in qc_map and qc_map['HEIGHT_STANDING']['final_value'] else None
        w_val = float(qc_map['WEIGHT']['final_value']) if 'WEIGHT' in qc_map and qc_map['WEIGHT']['final_value'] else None

        bmi_item = res_map.get('BMI')
        hfa_item = res_map.get('HEIGHT_FOR_AGE_Z')
        bfa_item = res_map.get('BMI_FOR_AGE_Z')
        whtr_item = res_map.get('WAIST_HEIGHT_RATIO')
        shr_item = res_map.get('SITTING_HEIGHT_RATIO')
        vel_item = res_map.get('HEIGHT_VELOCITY')

        ws2.append([
            p.study_code,
            v.visit_number,
            h_val,
            w_val,
            float(bmi_item.value) if bmi_item else None,
            float(hfa_item.z_score) if (hfa_item and hfa_item.z_score is not None) else None,
            float(hfa_item.percentile) if (hfa_item and hfa_item.percentile is not None) else None,
            hfa_item.classification if hfa_item else '',
            float(bfa_item.z_score) if (bfa_item and bfa_item.z_score is not None) else None,
            float(bfa_item.percentile) if (bfa_item and bfa_item.percentile is not None) else None,
            bfa_item.classification if bfa_item else '',
            float(whtr_item.value) if whtr_item else None,
            float(shr_item.value) if shr_item else None,
            float(vel_item.value) if vel_item else None,
        ])
        for c in range(1, len(headers2) + 1):
            cell = ws2.cell(row=row2_idx, column=c)
            cell.font = data_font
            cell.border = border_thin
            if c in [1, 2]:
                cell.alignment = align_center
            elif c in [8, 11]:
                cell.alignment = align_left
            else:
                cell.alignment = align_center
        row2_idx += 1

    # Auto-fit column widths
    for sheet in [ws1, ws2]:
        for col in sheet.columns:
            max_len = max(len(str(cell.value or '')) for cell in col)
            col_letter = openpyxl.utils.get_column_letter(col[0].column)
            sheet.column_dimensions[col_letter].width = max(max_len + 3, 12)

    # Sheet 3: Scientific Metadata
    ws3 = wb.create_sheet(title="Ilmiy metama'lumotlar")
    ws3.column_dimensions['A'].width = 30
    ws3.column_dimensions['B'].width = 50

    meta_items = [
        ("Tizim nomi", "ANTHRO-MONITOR (O'zbekiston maktab o'quvchilari antropometriyasi)"),
        ("Tadqiqot maqsadi", "7-17 yoshli o'quvchilar monitoringi va Milliy me'yoriy egri chiziqlarni ishlab chiqish"),
        ("Eksport qilingan sana", datetime.now().strftime('%Y-%m-%d %H:%M:%S')),
        ("Eksport qiluvchi foydalanuvchi", f"{user.username} ({user.get_role_display()})"),
        ("Jami kiritilgan tashriflar soni", visits_qs.count()),
        ("Foydalanilgan xalqaro standart", "WHO 2007 Growth Reference (5-19 years) via LMS Method"),
        ("Hisoblash algoritmi versiyasi", "ANTHRO_ALGO_1.0.0"),
        ("Bo'y Z-score formulasi", "Z = ((X / M)^L - 1) / (L * S), agar L=0 bo'lsa Z = ln(X/M) / S"),
        ("TVI Z-score formulasi", "WHO 2007 LMS + chetki qiymatlar uchun (|Z| > 3) restricted linear extrapolation"),
        ("Maxfiylik printsipi", "PII (shaxsiy ism-sharif) ajratilgan; ilmiy tahlilda faqat UUID/AM-kodi qo'llaniladi"),
    ]

    ws3.append(["ILMIY TADQIQOT METAMA'LUMOTLARI"])
    ws3.cell(row=1, column=1).font = meta_title_font
    ws3.append([])

    for label, val in meta_items:
        ws3.append([label, val])
        r = ws3.max_row
        ws3.cell(row=r, column=1).font = meta_bold
        ws3.cell(row=r, column=2).font = data_font

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    return output

