import csv
from decimal import Decimal
from pathlib import Path
import pandas as pd
from django.core.management.base import BaseCommand, CommandError
from django.conf import settings
from apps.references.models import WhoReferenceLms, IndicatorChoices

class Command(BaseCommand):
    help = "Import official WHO 2007 Growth Reference LMS tables (5-19 years) from /data/who/ directory."

    def add_arguments(self, parser):
        parser.add_argument(
            '--dir',
            type=str,
            default=str(settings.BASE_DIR / 'data' / 'who'),
            help='Directory containing official WHO 2007 LMS data files.'
        )

    def handle(self, *args, **options):
        data_dir = Path(options['dir'])
        self.stdout.write(f"Scanning for official WHO data files in: {data_dir}")

        if not data_dir.exists():
            data_dir.mkdir(parents=True, exist_ok=True)

        found_files = list(data_dir.glob("*.txt")) + list(data_dir.glob("*.csv")) + list(data_dir.glob("*.xlsx"))

        if not found_files:
            error_message = (
                "\n" + "=" * 70 + "\n"
                "XATOLIK: /data/who/ papkasida rasmiy JSST (WHO 2007) LMS fayllari topilmadi!\n"
                "Iltimos, rasmiy fayllarni JSST veb-saytidan yuklab oling va quyidagi papkaga joylashtiring:\n"
                f"  --> {data_dir.resolve()}\n\n"
                "Rasmiy manba:\n"
                "  https://www.who.int/tools/growth-reference-data-for-5to19-years/indicators\n"
                "  yoki WHO AnthroPlus R-package (WHO2007_R.zip)\n\n"
                "Kutilayotgan fayl nomlari (kamida bittasi):\n"
                "  - hfawho2007.txt / bfawho2007.txt (Bo'y va TVI uchun rasmiy LMS jadvali)\n"
                "  - yoki hfa_boys.csv, hfa_girls.csv, bmi_boys.csv, bmi_girls.csv\n"
                + "=" * 70 + "\n"
            )
            raise CommandError(error_message)

        imported_total = 0

        for file_path in found_files:
            filename = file_path.name.lower()
            self.stdout.write(f"Processing: {filename}...")
            
            try:
                # 1. Parse unified official files (hfawho2007.txt, bfawho2007.txt, wfawho2007.txt)
                if 'hfawho2007' in filename or 'bfawho2007' in filename or 'wfawho2007' in filename:
                    indicator = (
                        IndicatorChoices.HEIGHT_FOR_AGE if 'hfawho' in filename
                        else IndicatorChoices.BMI_FOR_AGE if 'bfawho' in filename
                        else IndicatorChoices.WEIGHT_FOR_AGE
                    )
                    df = pd.read_csv(file_path, sep=r'\s+', engine='python')
                    imported_total += self._import_unified_dataframe(df, indicator)

                # 2. Parse individual CSV or Excel files (e.g. hfa_boys.csv, etc.)
                elif 'hfa' in filename or 'height' in filename:
                    sex = 'M' if ('boy' in filename or '_m' in filename or 'male' in filename) else 'F'
                    df = self._read_file_to_df(file_path)
                    imported_total += self._import_single_indicator_dataframe(df, IndicatorChoices.HEIGHT_FOR_AGE, sex)

                elif 'bmi' in filename or 'bfa' in filename:
                    sex = 'M' if ('boy' in filename or '_m' in filename or 'male' in filename) else 'F'
                    df = self._read_file_to_df(file_path)
                    imported_total += self._import_single_indicator_dataframe(df, IndicatorChoices.BMI_FOR_AGE, sex)

                elif 'wfa' in filename or 'weight' in filename:
                    sex = 'M' if ('boy' in filename or '_m' in filename or 'male' in filename) else 'F'
                    df = self._read_file_to_df(file_path)
                    imported_total += self._import_single_indicator_dataframe(df, IndicatorChoices.WEIGHT_FOR_AGE, sex)
                else:
                    self.stdout.write(self.style.WARNING(f"Noma'lum fayl formati o'tkazib yuborildi: {filename}"))

            except Exception as e:
                self.stdout.write(self.style.ERROR(f"Xatolik yuz berdi ({filename}): {e}"))

        self.stdout.write(self.style.SUCCESS(f"\nJami {imported_total} ta JSST 2007 LMS yozuvi bazaga muvaffaqiyatli saqlandi."))

    def _read_file_to_df(self, file_path):
        if file_path.suffix == '.xlsx':
            return pd.read_excel(file_path)
        # Try delimiter detection
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            first_line = f.readline()
            sep = '\t' if '\t' in first_line else ',' if ',' in first_line else r'\s+'
        return pd.read_csv(file_path, sep=sep, engine='python')

    def _import_unified_dataframe(self, df, indicator):
        # Normalize column names
        df.columns = [c.strip().lower() for c in df.columns]
        # Expected columns: age, sex, l, m, s
        age_col = next((c for c in df.columns if c in ['age', 'month', 'months']), None)
        sex_col = next((c for c in df.columns if c in ['sex', 'gender']), None)
        l_col = next((c for c in df.columns if c in ['l', 'box_cox']), None)
        m_col = next((c for c in df.columns if c in ['m', 'median']), None)
        s_col = next((c for c in df.columns if c in ['s', 'cv']), None)

        if not all([age_col, l_col, m_col, s_col]):
            self.stdout.write(self.style.ERROR(f"Kutilgan ustunlar (age, L, M, S) topilmadi. Mavjud ustunlar: {df.columns.tolist()}"))
            return 0

        count = 0
        for _, row in df.iterrows():
            try:
                age_months = int(round(float(row[age_col])))
                # Only 61 to 228 months (5 to 19 years)
                if not (61 <= age_months <= 228):
                    continue

                if sex_col and pd.notna(row[sex_col]):
                    sex_val = str(row[sex_col]).strip()
                    sex = 'M' if sex_val in ['1', 'm', 'M', 'male', 'boy', 'Boys'] else 'F'
                else:
                    sex = 'M' # default if unspecified

                WhoReferenceLms.objects.update_or_create(
                    indicator=indicator,
                    sex=sex,
                    age_months=age_months,
                    version='2007',
                    defaults={
                        'L': Decimal(str(round(float(row[l_col]), 5))),
                        'M': Decimal(str(round(float(row[m_col]), 5))),
                        'S': Decimal(str(round(float(row[s_col]), 5))),
                    }
                )
                count += 1
            except Exception:
                continue

        return count

    def _import_single_indicator_dataframe(self, df, indicator, sex):
        df.columns = [c.strip().lower() for c in df.columns]
        age_col = next((c for c in df.columns if c in ['age', 'month', 'months']), None)
        l_col = next((c for c in df.columns if c in ['l', 'box_cox']), None)
        m_col = next((c for c in df.columns if c in ['m', 'median']), None)
        s_col = next((c for c in df.columns if c in ['s', 'cv']), None)

        if not all([age_col, l_col, m_col, s_col]):
            return 0

        count = 0
        for _, row in df.iterrows():
            try:
                age_months = int(round(float(row[age_col])))
                if not (61 <= age_months <= 228):
                    continue
                WhoReferenceLms.objects.update_or_create(
                    indicator=indicator,
                    sex=sex,
                    age_months=age_months,
                    version='2007',
                    defaults={
                        'L': Decimal(str(round(float(row[l_col]), 5))),
                        'M': Decimal(str(round(float(row[m_col]), 5))),
                        'S': Decimal(str(round(float(row[s_col]), 5))),
                    }
                )
                count += 1
            except Exception:
                continue

        return count

