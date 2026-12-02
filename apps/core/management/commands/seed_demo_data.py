import os
import random
import secrets
from datetime import date, timedelta
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from apps.geography.models import Region, District, School, ResidenceType
from apps.participants.models import Participant, StudyVisit, ConsentStatus, StudyType, SexChoices, AdditionalResearchData, PhysicalActivityLevel
from apps.participants.identity.models import ParticipantIdentity
from apps.measurements.models import MeasurementType, MeasurementCategory, Instrument, AnthropometricValue, QualityStatus
from apps.calculations.calculator import ScientificCalculationService
from apps.accounts.models import UserRole

User = get_user_model()

class Command(BaseCommand):
    help = "Seeds standard measurement types, Uzbekistan regions/districts/schools, demo users, and synthetic DEMO participants."

    def handle(self, *args, **options):
        self.stdout.write(self.style.NOTICE(">>> SEEDING STANDARD ANTHROPOMETRIC MEASUREMENT TYPES..."))
        self._seed_measurement_types()

        self.stdout.write(self.style.NOTICE(">>> SEEDING UZBEKISTAN REGIONS, DISTRICTS & SCHOOLS..."))
        self._seed_geography()

        self.stdout.write(self.style.NOTICE(">>> SEEDING SYSTEM ROLES & USERS..."))
        self._seed_users()

        self.stdout.write(self.style.NOTICE(">>> SEEDING INSTRUMENTS & CALIBRATION RECORDS..."))
        self._seed_instruments()

        self.stdout.write(self.style.NOTICE(">>> SEEDING SYNTHETIC DEMO PARTICIPANTS & VISITS [LABELLED DEMO DATA]..."))
        self._seed_demo_participants()

        self.stdout.write(self.style.SUCCESS("=== SEEDING COMPLETED SUCCESSFULLY! ==="))

    def _seed_measurement_types(self):
        types_data = [
            # Tana o'lchamlari (Body Size)
            ("HEIGHT_STANDING", "Tik turgan holdagi bo'y uzunligi", "Длина тела стоя (рост)", "Standing height", "cm", 1, MeasurementCategory.BODY_SIZE, 0.5, 90.0, 210.0, 1),
            ("HEIGHT_SITTING", "O'tirgan holdagi bo'y uzunligi", "Длина тела сидя", "Sitting height", "cm", 1, MeasurementCategory.BODY_SIZE, 0.5, 50.0, 120.0, 2),
            ("WEIGHT", "Tana vazni", "Масса тела (вес)", "Body weight", "kg", 1, MeasurementCategory.BODY_SIZE, 0.2, 15.0, 150.0, 3),
            ("ARM_LENGTH", "Qo'l uzunligi", "Длина руки", "Arm length", "cm", 1, MeasurementCategory.BODY_SIZE, 0.5, 30.0, 95.0, 4),
            ("LEG_LENGTH", "Oyoq uzunligi", "Длина ноги", "Leg length", "cm", 1, MeasurementCategory.BODY_SIZE, 0.5, 45.0, 120.0, 5),
            ("SHOULDER_WIDTH", "Yelka kengligi (akromial)", "Ширина плеч (акромиальный диаметр)", "Biacromial shoulder width", "cm", 1, MeasurementCategory.BODY_SIZE, 0.5, 18.0, 55.0, 6),
            ("PELVIC_WIDTH", "Chanoq kengligi (kristal)", "Ширина таза (кристальный диаметр)", "Bicristal pelvic width", "cm", 1, MeasurementCategory.BODY_SIZE, 0.5, 14.0, 45.0, 7),
            
            # Aylanalar (Circumferences)
            ("CHEST_CIRC", "Ko'krak qafasi aylanasi (tinch holatda)", "Окружность грудной клетки (в покое)", "Chest circumference", "cm", 1, MeasurementCategory.CIRCUMFERENCE, 0.5, 45.0, 125.0, 8),
            ("WAIST_CIRC", "Bel aylanasi", "Окружность талии", "Waist circumference", "cm", 1, MeasurementCategory.CIRCUMFERENCE, 0.5, 40.0, 130.0, 9),
            ("HIP_CIRC", "Dumba (son) aylanasi", "Окружность бедер", "Hip circumference", "cm", 1, MeasurementCategory.CIRCUMFERENCE, 0.5, 45.0, 140.0, 10),
            ("SHOULDER_CIRC", "Yelka aylanasi", "Окружность плеча", "Mid-upper arm circumference", "cm", 1, MeasurementCategory.CIRCUMFERENCE, 0.4, 12.0, 50.0, 11),
            ("WRIST_CIRC", "Bilak aylanasi", "Окружность запястья", "Wrist circumference", "cm", 1, MeasurementCategory.CIRCUMFERENCE, 0.3, 8.0, 25.0, 12),
            ("CALF_CIRC", "Boldir aylanasi", "Окружность голени", "Calf circumference", "cm", 1, MeasurementCategory.CIRCUMFERENCE, 0.4, 15.0, 55.0, 13),
            ("HEAD_CIRC", "Bosh aylanasi", "Окружность головы", "Head circumference", "cm", 1, MeasurementCategory.CIRCUMFERENCE, 0.3, 45.0, 65.0, 14),

            # Teri-yog' burmalari (Skinfolds)
            ("SKINFOLD_TRICEPS", "Tritseps ustidagi teri-yog' burmasi", "Кожно-жировая складка трицепса", "Triceps skinfold", "mm", 1, MeasurementCategory.SKINFOLD, 1.0, 2.0, 45.0, 15),
            ("SKINFOLD_BICEPS", "Bitseps ustidagi teri-yog' burmasi", "Кожно-жировая складка бицепса", "Biceps skinfold", "mm", 1, MeasurementCategory.SKINFOLD, 1.0, 1.5, 40.0, 16),
            ("SKINFOLD_SUBSCAPULAR", "Kurak osti teri-yog' burmasi", "Подлопаточная складка", "Subscapular skinfold", "mm", 1, MeasurementCategory.SKINFOLD, 1.0, 2.0, 50.0, 17),
            ("SKINFOLD_SUPRAILIAC", "Yonbosh usti teri-yog' burmasi", "Подвздошная складка", "Suprailiac skinfold", "mm", 1, MeasurementCategory.SKINFOLD, 1.0, 2.0, 55.0, 18),
        ]

        for code, name_uz, name_ru, name_en, unit, prec, cat, tol, min_p, max_p, order in types_data:
            MeasurementType.objects.update_or_create(
                code=code,
                defaults={
                    'name_uz': name_uz,
                    'name_ru': name_ru,
                    'name_en': name_en,
                    'unit': unit,
                    'precision_digits': prec,
                    'category': cat,
                    'tolerance_limit': Decimal(str(tol)),
                    'min_plausible_value': Decimal(str(min_p)),
                    'max_plausible_value': Decimal(str(max_p)),
                    'display_order': order,
                    'is_active': True,
                }
            )

    def _seed_geography(self):
        regions_data = [
            ("UZ-TO", "Toshkent viloyati", "Ташкентская область", "Tashkent Region", [
                ("Chirchiq shahri", "г. Чирчик", "Chirchiq city", [
                    ("CH-01", "1-sonli ixtisoslashtirilgan maktab", ResidenceType.URBAN),
                    ("CH-07", "7-sonli umumiy o'rta ta'lim maktabi", ResidenceType.URBAN),
                ]),
                ("Bo'stonliq tumani", "Бостанлыкский район", "Bostanliq district", [
                    ("BS-12", "12-sonli tog'oldi maktabi", ResidenceType.RURAL),
                    ("BS-25", "25-sonli qishloq maktabi", ResidenceType.RURAL),
                ]),
                ("Zangiota tumani", "Зангиатинский район", "Zangiata district", [
                    ("ZN-03", "3-sonli maktab", ResidenceType.RURAL),
                    ("ZN-18", "18-sonli maktab", ResidenceType.URBAN),
                ])
            ]),
            ("UZ-SA", "Samarqand viloyati", "Самаркандская область", "Samarkand Region", [
                ("Samarqand shahri", "г. Самарканд", "Samarkand city", [
                    ("SM-04", "4-sonli davlat maktabi", ResidenceType.URBAN),
                    ("SM-14", "14-sonli maktab-internat", ResidenceType.URBAN),
                ]),
                ("Urgut tumani", "Ургутский район", "Urgut district", [
                    ("UR-05", "5-sonli umumta'lim maktabi", ResidenceType.RURAL),
                    ("UR-33", "33-sonli qishloq maktabi", ResidenceType.RURAL),
                ])
            ]),
            ("UZ-FA", "Farg'ona viloyati", "Ферганская область", "Fergana Region", [
                ("Farg'ona shahri", "г. Фергана", "Fergana city", [
                    ("FR-02", "2-sonli ixtisoslashgan maktab", ResidenceType.URBAN),
                ]),
                ("Qo'qon shahri", "г. Коканд", "Kokand city", [
                    ("QK-10", "10-sonli gimnaziya", ResidenceType.URBAN),
                ]),
                ("Marg'ilon shahri", "г. Маргилан", "Margilan city", [
                    ("MR-08", "8-sonli maktab", ResidenceType.URBAN),
                ])
            ]),
            ("UZ-BU", "Buxoro viloyati", "Бухарская область", "Bukhara Region", [
                ("Buxoro shahri", "г. Бухара", "Bukhara city", [
                    ("BX-01", "1-sonli ixtisoslashgan maktab", ResidenceType.URBAN),
                ]),
                ("G'ijduvon tumani", "Гиждуванский район", "Gijduvon district", [
                    ("GJ-15", "15-sonli tuman maktabi", ResidenceType.RURAL),
                ])
            ])
        ]

        for code, reg_uz, reg_ru, reg_en, districts in regions_data:
            region, _ = Region.objects.update_or_create(
                code=code,
                defaults={'name_uz': reg_uz, 'name_ru': reg_ru, 'name_en': reg_en}
            )
            for dist_uz, dist_ru, dist_en, schools in districts:
                district, _ = District.objects.update_or_create(
                    region=region,
                    name_uz=dist_uz,
                    defaults={'name_ru': dist_ru, 'name_en': dist_en}
                )
                for sch_code, sch_name, res_type in schools:
                    School.objects.update_or_create(
                        code=sch_code,
                        defaults={
                            'district': district,
                            'name': sch_name,
                            'residence_type': res_type
                        }
                    )

    def _seed_users(self):
        password = os.getenv('DEMO_USER_PASSWORD')
        if not password:
            password = secrets.token_urlsafe(9)
            self.stdout.write(self.style.WARNING(
                f"DEMO_USER_PASSWORD o'rnatilmagan. Demo foydalanuvchilar uchun tasodifiy parol: {password}"))
        tashkent_reg = Region.objects.filter(code='UZ-TO').first()
        users_info = [
            ('admin', 'Super', 'Administrator', 'admin@anthro.uz', UserRole.SUPER_ADMIN, None, True),
            ('supervisor', 'Professor', 'Alimov', 'supervisor@anthro.uz', UserRole.SCIENTIFIC_SUPERVISOR, None, False),
            ('researcher', 'Dr.', 'Karimova', 'researcher@anthro.uz', UserRole.RESEARCHER, None, False),
            ('operator_tashkent', 'Regional', 'Operator', 'operator.tashkent@anthro.uz', UserRole.REGIONAL_OPERATOR, tashkent_reg, False),
            ('statistician', 'Biostat', 'Analyst', 'statistician@anthro.uz', UserRole.STATISTICIAN, None, False),
        ]

        for username, fn, ln, email, role, reg, is_super in users_info:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    'first_name': fn,
                    'last_name': ln,
                    'email': email,
                    'role': role,
                    'assigned_region': reg,
                    'institution': "O'zbekiston Fanlar Akademiyasi / Biologiya instituti",
                    'is_staff': is_super,
                    'is_superuser': is_super,
                }
            )
            user.set_password(password)
            user.role = role
            user.assigned_region = reg
            user.save()

    def _seed_instruments(self):
        inst_data = [
            ("Seca 213 ko'chma stadiometr", "Stadiometr", "SN-SECA-9921", date(2026, 1, 15), date(2027, 1, 15)),
            ("Tanita HD-380 elektron tarozi", "Elektron tarozi", "SN-TAN-4402", date(2026, 2, 10), date(2027, 2, 10)),
            ("Holtain Tanner-Whitehouse teri kaliperi", "Kaliper", "SN-HOL-8831", date(2026, 1, 20), date(2027, 1, 20)),
            ("Seca 201 noelastik o'lchov lentasi", "Santimetrli tasma", "SN-SECA-TAPE", date(2026, 1, 10), date(2027, 1, 10)),
            ("Siber-Hegner katta qalinlik sirkuli", "Antropometr / Sirkul", "SN-SH-1109", date(2026, 1, 12), date(2027, 1, 12)),
        ]
        for name, itype, sn, cdate, edate in inst_data:
            Instrument.objects.update_or_create(
                serial_number=sn,
                defaults={
                    'name': name,
                    'instrument_type': itype,
                    'calibration_date': cdate,
                    'calibration_due_date': edate,
                    'notes': "Kalibratsiya sertifikati tasdiqlangan (Metrologiya standarti)"
                }
            )

    def _seed_demo_participants(self):
        schools = list(School.objects.all())
        operator = User.objects.filter(username='researcher').first() or User.objects.first()
        stadiometer = Instrument.objects.filter(instrument_type="Stadiometr").first()
        scale = Instrument.objects.filter(instrument_type="Elektron tarozi").first()
        caliper = Instrument.objects.filter(instrument_type="Kaliper").first()
        tape = Instrument.objects.filter(instrument_type="Santimetrli tasma").first()

        m_height = MeasurementType.objects.get(code="HEIGHT_STANDING")
        m_sitting = MeasurementType.objects.get(code="HEIGHT_SITTING")
        m_weight = MeasurementType.objects.get(code="WEIGHT")
        m_waist = MeasurementType.objects.get(code="WAIST_CIRC")
        m_hip = MeasurementType.objects.get(code="HIP_CIRC")
        m_shoulder = MeasurementType.objects.get(code="SHOULDER_WIDTH")
        m_pelvic = MeasurementType.objects.get(code="PELVIC_WIDTH")
        m_leg = MeasurementType.objects.get(code="LEG_LENGTH")
        m_triceps = MeasurementType.objects.get(code="SKINFOLD_TRICEPS")
        m_subscapular = MeasurementType.objects.get(code="SKINFOLD_SUBSCAPULAR")

        random.seed(42) # Deterministic scientific demo seed

        # Generate 24 demo children across ages 7 to 17 (birth years 2009 to 2019)
        for i in range(1, 25):
            code = f"AM-DEMO-{i:06d}"
            sex = SexChoices.MALE if i % 2 == 1 else SexChoices.FEMALE
            target_age_years = 7 + (i % 11) # 7 to 17 years
            birth_year = 2026 - target_age_years
            birth_month = ((i * 3) % 12) + 1
            birth_day = min(28, ((i * 5) % 28) + 1)
            bdate = date(birth_year, birth_month, birth_day)

            school = schools[i % len(schools)]

            participant, _ = Participant.objects.update_or_create(
                study_code=code,
                defaults={
                    'sex': sex,
                    'birth_date': bdate,
                    'school': school,
                    'enrollment_date': date(2025, 9, 1),
                    'consent_status': ConsentStatus.CONFIRMED,
                    'study_type': StudyType.BOTH if i % 3 == 0 else StudyType.CROSS_SECTIONAL,
                    'is_active': True,
                }
            )

            # Restricted PII (accessible only to superadmin)
            ParticipantIdentity.objects.update_or_create(
                participant=participant,
                defaults={
                    'first_name': f"DemoBola_{i}",
                    'last_name': f"Testov_{i}",
                    'parent_name': f"Valiy_{i}",
                    'contact_phone': f"+9989012345{i:02d}",
                }
            )

            # Realistic biological baseline estimates based on age
            # Height approx: 7y ~ 122cm, 10y ~ 138cm, 14y ~ 162cm, 17y ~ 172cm
            base_height = 80.0 + (target_age_years * 5.6) + random.uniform(-4.0, 4.0)
            base_weight = 12.0 + (target_age_years * 2.8) + (0.15 * (target_age_years**2)) + random.uniform(-3.0, 4.0)

            # Visit 1 (Baseline)
            v1_date = date(2025, 9, 15)
            visit1, _ = StudyVisit.objects.update_or_create(
                participant=participant,
                visit_number=1,
                defaults={
                    'visit_date': v1_date,
                    'notes': "DEMO DATA: Boshlang'ich tadqiqot ko'rigi",
                }
            )

            # Record replicates for Visit 1
            def add_reps(mtype, base_val, inst):
                r1 = round(base_val + random.uniform(-0.15, 0.15), mtype.precision_digits)
                r2 = round(base_val + random.uniform(-0.15, 0.15), mtype.precision_digits)
                AnthropometricValue.objects.update_or_create(
                    visit=visit1, measurement_type=mtype, replicate_number=1,
                    defaults={'value': Decimal(str(r1)), 'instrument': inst, 'operator': operator, 'quality_status': QualityStatus.VALID}
                )
                AnthropometricValue.objects.update_or_create(
                    visit=visit1, measurement_type=mtype, replicate_number=2,
                    defaults={'value': Decimal(str(r2)), 'instrument': inst, 'operator': operator, 'quality_status': QualityStatus.VALID}
                )

            add_reps(m_height, base_height, stadiometer)
            add_reps(m_sitting, base_height * 0.53, stadiometer)
            add_reps(m_weight, base_weight, scale)
            add_reps(m_waist, 52.0 + target_age_years * 1.5, tape)
            add_reps(m_hip, 60.0 + target_age_years * 2.2, tape)
            add_reps(m_shoulder, 24.0 + target_age_years * 1.0, caliper)
            add_reps(m_pelvic, 18.0 + target_age_years * 0.8, caliper)
            add_reps(m_leg, base_height * 0.47, tape)
            add_reps(m_triceps, 9.0 + random.uniform(-2, 3), caliper)
            add_reps(m_subscapular, 7.0 + random.uniform(-2, 3), caliper)

            # Compute visit 1
            ScientificCalculationService.calculate_for_visit(visit1)

            # Additional Research Data (Module 9)
            activity_level = random.choice([PhysicalActivityLevel.LOW, PhysicalActivityLevel.MODERATE, PhysicalActivityLevel.HIGH])
            AdditionalResearchData.objects.update_or_create(
                visit=visit1,
                defaults={
                    'physical_activity_level': activity_level,
                    'sports_hours_per_week': Decimal(str(random.choice([1.5, 3.0, 4.5, 6.0, 8.0]))),
                    'screen_time_hours_per_day': Decimal(str(random.choice([1.5, 2.0, 3.0, 4.0, 5.0]))),
                    'sleep_hours_per_day': Decimal(str(random.choice([7.5, 8.0, 8.5, 9.0, 9.5]))),
                    'dietary_notes': "DEMO: Me'yoriy maktab tushliklari",
                    'chronic_conditions': "Anamnezda og'ir surunkali kasalliklar yo'q"
                }
            )

            # Visit 2 (Longitudinal follow-up for 1/3 of cohort)
            if participant.study_type in [StudyType.LONGITUDINAL, StudyType.BOTH]:
                v2_date = date(2026, 9, 20)
                visit2, _ = StudyVisit.objects.update_or_create(
                    participant=participant,
                    visit_number=2,
                    defaults={
                        'visit_date': v2_date,
                        'notes': "DEMO DATA: 1 yillik dinamik monitoring tashrifi",
                    }
                )
                annual_gain = random.uniform(4.5, 6.8) # 4.5 to 6.8 cm/year height velocity
                weight_gain = random.uniform(2.5, 4.5)
                v2_h = base_height + annual_gain
                v2_w = base_weight + weight_gain

                def add_reps_v2(mtype, base_val, inst):
                    r1 = round(base_val + random.uniform(-0.15, 0.15), mtype.precision_digits)
                    r2 = round(base_val + random.uniform(-0.15, 0.15), mtype.precision_digits)
                    AnthropometricValue.objects.update_or_create(
                        visit=visit2, measurement_type=mtype, replicate_number=1,
                        defaults={'value': Decimal(str(r1)), 'instrument': inst, 'operator': operator, 'quality_status': QualityStatus.VALID}
                    )
                    AnthropometricValue.objects.update_or_create(
                        visit=visit2, measurement_type=mtype, replicate_number=2,
                        defaults={'value': Decimal(str(r2)), 'instrument': inst, 'operator': operator, 'quality_status': QualityStatus.VALID}
                    )

                add_reps_v2(m_height, v2_h, stadiometer)
                add_reps_v2(m_sitting, v2_h * 0.53, stadiometer)
                add_reps_v2(m_weight, v2_w, scale)
                add_reps_v2(m_waist, 53.0 + target_age_years * 1.5, tape)
                add_reps_v2(m_hip, 62.0 + target_age_years * 2.2, tape)
                add_reps_v2(m_shoulder, 24.8 + target_age_years * 1.0, caliper)
                add_reps_v2(m_pelvic, 18.6 + target_age_years * 0.8, caliper)
                add_reps_v2(m_leg, v2_h * 0.47, tape)
                add_reps_v2(m_triceps, 9.2 + random.uniform(-2, 3), caliper)
                add_reps_v2(m_subscapular, 7.3 + random.uniform(-2, 3), caliper)

                # Compute visit 2 (will compute height velocity between V1 and V2!)
                ScientificCalculationService.calculate_for_visit(visit2)

                AdditionalResearchData.objects.update_or_create(
                    visit=visit2,
                    defaults={
                        'physical_activity_level': activity_level,
                        'sports_hours_per_week': Decimal(str(random.choice([2.0, 3.5, 5.0, 6.5]))),
                        'screen_time_hours_per_day': Decimal(str(random.choice([2.0, 2.5, 3.5]))),
                        'sleep_hours_per_day': Decimal(str(random.choice([8.0, 8.5, 9.0]))),
                        'dietary_notes': "DEMO: Dinamik kuzatuv davrida turg'un ratsion",
                        'chronic_conditions': "Yo'q"
                    }
                )

