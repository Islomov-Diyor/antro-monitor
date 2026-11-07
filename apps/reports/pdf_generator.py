import io
from datetime import datetime
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether, HRFlowable
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch, cm
from apps.participants.models import Participant, StudyVisit
from apps.calculations.models import CalculatedResult
from apps.measurements.services import MeasurementQCService

def generate_participant_pdf(participant: Participant) -> io.BytesIO:
    """
    Generates a formal, publication-quality scientific PDF report for an individual participant.
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=1.5 * cm,
        leftMargin=1.5 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.5 * cm
    )

    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=16,
        leading=20,
        textColor=colors.HexColor('#1E3A8A'),
        alignment=1, # Center
        spaceAfter=4
    )
    subtitle_style = ParagraphStyle(
        'DocSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9,
        leading=12,
        textColor=colors.HexColor('#64748B'),
        alignment=1,
        spaceAfter=14
    )
    section_heading = ParagraphStyle(
        'SectionHeading',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=12,
        leading=16,
        textColor=colors.HexColor('#1E3A8A'),
        spaceBefore=10,
        spaceAfter=6
    )
    cell_bold = ParagraphStyle(
        'CellBold',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=9,
        leading=11,
        textColor=colors.HexColor('#0F172A')
    )
    cell_normal = ParagraphStyle(
        'CellNormal',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9,
        leading=11,
        textColor=colors.HexColor('#334155')
    )
    disclaimer_style = ParagraphStyle(
        'Disclaimer',
        parent=styles['Italic'],
        fontName='Helvetica-Oblique',
        fontSize=8,
        leading=10,
        textColor=colors.HexColor('#475569')
    )

    story = []

    # 1. Header & Title
    story.append(Paragraph("ANTHRO-MONITOR: SOMATOMETRIC CALCULATION", title_style))
    story.append(Paragraph("O'zbekiston maktab o'quvchilari (7–17 yosh) antropometrik monitoringi ilmiy tadqiqoti", subtitle_style))
    story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor('#1E3A8A'), spaceAfter=12))

    # 2. Demographics Table
    school = participant.school
    district = school.district
    region = district.region

    demo_data = [
        [Paragraph("Tadqiqot kodi (ID):", cell_bold), Paragraph(participant.study_code, cell_bold),
         Paragraph("Jinsi:", cell_bold), Paragraph(participant.get_sex_display(), cell_normal)],
        [Paragraph("Tug'ilgan sana:", cell_bold), Paragraph(participant.birth_date.strftime('%Y-%m-%d'), cell_normal),
         Paragraph("Tadqiqot shakli:", cell_bold), Paragraph(participant.get_study_type_display(), cell_normal)],
        [Paragraph("Viloyat / Tuman:", cell_bold), Paragraph(f"{region.name_uz}, {district.name_uz}", cell_normal),
         Paragraph("Maktab (Hudud):", cell_bold), Paragraph(f"{school.name} ({school.get_residence_type_display()})", cell_normal)],
        [Paragraph("Rozilik holati:", cell_bold), Paragraph(participant.get_consent_status_display(), cell_normal),
         Paragraph("Hisobot sanasi:", cell_bold), Paragraph(datetime.now().strftime('%Y-%m-%d %H:%M'), cell_normal)],
    ]
    t_demo = Table(demo_data, colWidths=[3.2*cm, 5.5*cm, 3.5*cm, 5.8*cm])
    t_demo.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#F8FAFC')),
        ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor('#CBD5E1')),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#E2E8F0')),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]))
    story.append(t_demo)
    story.append(Spacer(1, 14))

    # 3. Longitudinal Visits & Calculated Results Table
    story.append(Paragraph("Tashriflar tarixi va Hisoblangan Standart Ko'rsatkichlar (WHO 2007 LMS)", section_heading))

    visits = participant.visits.prefetch_related('calculated_results').order_by('visit_number')
    
    headers = [
        Paragraph("Tashrif #", cell_bold),
        Paragraph("Sana", cell_bold),
        Paragraph("Yosh (oy)", cell_bold),
        Paragraph("Bo'y (cm)", cell_bold),
        Paragraph("Vazn (kg)", cell_bold),
        Paragraph("TVI (BMI)", cell_bold),
        Paragraph("Bo'y Z (WHO)", cell_bold),
        Paragraph("TVI Z (WHO)", cell_bold),
        Paragraph("Baholash toifasi", cell_bold),
    ]
    visits_rows = [headers]

    for v in visits:
        res_map = {r.indicator_code: r for r in v.calculated_results.all()}
        qc_map = MeasurementQCService.get_visit_measurements_summary(v)

        h_val = qc_map['HEIGHT_STANDING']['final_value'] if 'HEIGHT_STANDING' in qc_map else '-'
        w_val = qc_map['WEIGHT']['final_value'] if 'WEIGHT' in qc_map else '-'
        
        bmi_res = res_map.get('BMI')
        hfa_res = res_map.get('HEIGHT_FOR_AGE_Z')
        bfa_res = res_map.get('BMI_FOR_AGE_Z')

        bmi_val = f"{bmi_res.value}" if bmi_res else '-'
        hfa_z = f"{hfa_res.z_score}" if (hfa_res and hfa_res.z_score is not None) else '-'
        bfa_z = f"{bfa_res.z_score}" if (bfa_res and bfa_res.z_score is not None) else '-'
        bfa_class = bfa_res.classification if bfa_res else (hfa_res.classification if hfa_res else '-')

        visits_rows.append([
            Paragraph(f"#{v.visit_number}", cell_bold),
            Paragraph(v.visit_date.strftime('%Y-%m-%d'), cell_normal),
            Paragraph(f"{v.age_months_exact}", cell_normal),
            Paragraph(str(h_val), cell_normal),
            Paragraph(str(w_val), cell_normal),
            Paragraph(bmi_val, cell_normal),
            Paragraph(hfa_z, cell_normal),
            Paragraph(bfa_z, cell_normal),
            Paragraph(bfa_class[:30], cell_normal),
        ])

    t_visits = Table(visits_rows, colWidths=[1.8*cm, 2.2*cm, 1.8*cm, 1.8*cm, 1.8*cm, 1.8*cm, 2.0*cm, 2.0*cm, 2.8*cm])
    t_visits.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1E3A8A')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#CBD5E1')),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(t_visits)
    story.append(Spacer(1, 14))

    # 4. Detailed Latest Visit Anthropometry Breakdown
    latest_visit = visits.last()
    if latest_visit:
        story.append(Paragraph(f"So'nggi tashrif (#{latest_visit.visit_number}) batafsil somatometrik o'lchovlari", section_heading))
        qc_summary = MeasurementQCService.get_visit_measurements_summary(latest_visit)
        
        m_rows = [
            [Paragraph("O'lchov parametri", cell_bold), Paragraph("Birlik", cell_bold), Paragraph("Yakuniy qiymat", cell_bold), Paragraph("QC Status", cell_bold)]
        ]
        for code, item in qc_summary.items():
            val = item['final_value'] if item['final_value'] is not None else '-'
            status_text = "Tasdiqlangan" if item['status'] == 'VALID' else "Farqli / Shubhali"
            m_rows.append([
                Paragraph(item['type'].name_uz, cell_normal),
                Paragraph(item['type'].unit, cell_normal),
                Paragraph(str(val), cell_bold),
                Paragraph(status_text, cell_normal),
            ])

        t_m = Table(m_rows, colWidths=[8.0*cm, 2.5*cm, 3.5*cm, 4.0*cm])
        t_m.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#F1F5F9')),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#E2E8F0')),
            ('TOPPADDING', (0, 0), (-1, -1), 3),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ]))
        story.append(t_m)

    story.append(Spacer(1, 16))

    # 5. Scientific Disclaimer & Signatures
    story.append(HRFlowable(width="100%", thickness=0.8, color=colors.HexColor('#CBD5E1'), spaceAfter=8))
    story.append(Paragraph(
        "ESLATMA: Ushbu antropometrik hisobot Jahon Sog'liqni Saqlash Tashkiloti (WHO 2007) me'yoriy "
        "ko'rsatkichlari asosida ilmiy-tadqiqot (PhD Biology) doirasida hisoblangan. "
        "Natijalar o'quvchining jismoniy rivojlanish darajasini baholash uchun xizmat qiladi va yakuniy klinik tashxis hisoblanmaydi.",
        disclaimer_style
    ))
    story.append(Spacer(1, 16))

    sig_data = [
        [Paragraph("Tadqiqotchi mutaxassis:", cell_bold), Paragraph("_______________________", cell_normal),
         Paragraph("Ilmiy rahbar imzosi:", cell_bold), Paragraph("_______________________", cell_normal)],
    ]
    t_sig = Table(sig_data, colWidths=[4.5*cm, 4.5*cm, 4.5*cm, 4.5*cm])
    t_sig.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(t_sig)

    doc.build(story)
    buffer.seek(0)
    return buffer

