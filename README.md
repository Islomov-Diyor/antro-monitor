# ANTHRO-MONITOR: Scientific Anthropometric Platform & Reference Curves

**ANTHRO-MONITOR** is a full-stack scientific web platform designed for a PhD (Biology) research project: somatometric calculation, anthropometric assessment, and longitudinal monitoring of schoolchildren aged 7–17 across several regions of Uzbekistan, and the development of national growth reference curves.

---

## 1. Scientific & Research Context

### Research Objectives
1. **Precision Field Somatometry:** Multi-replicate measurement entry, automated quality control (QC delta tolerance checks), and exact WHO 2007 Growth Reference (5–19 years) Z-score and percentile calculation.
2. **National Reference Curve Development:** Data structuring and modeling scaffold (LMS / GAMLSS / Quantile Regression) to derive region-specific and national growth reference curves for Uzbek children.
3. **Privacy by Design:** Full separation of child PII (First/Last name, phone) into an isolated table restricted solely to the Super Admin; research and analysis tables operate exclusively on de-identified UUIDs and study codes (`AM-XXXXXX`).

---

## 2. Technical Stack

- **Backend:** Python 3.10+ / 3.12, Django 5.1, Django REST Framework
- **Database:** PostgreSQL 16 (production & Docker) / SQLite (development & testing fallback)
- **Frontend:** Django Templates + Bootstrap 5.3 + Bootstrap Icons + Chart.js (server-rendered, lightweight, zero heavy SPA bloat)
- **Scientific Computations:** NumPy, SciPy (`scipy.stats.norm`, `scipy.stats.shapiro`, `scipy.stats.ttest_ind`, `scipy.stats.mannwhitneyu`), Pandas, Statsmodels (`OLS`, `MixedLM`)
- **Reporting & Export:** `openpyxl` (multisheet Excel), CSV streaming (UTF-8 BOM), `reportlab` (publication-grade PDF reports)
- **i18n & Localization:** Uzbek Latin (default, `uz`), Russian (`ru`), English (`en`) with runtime navbar language switcher
- **Automated Tests:** `pytest` + `pytest-django`

---

## 3. Quickstart Guide

### Option A: Running with Docker Compose (Recommended for Production)

1. Clone or navigate to the repository directory:
   ```bash
   cd antro-monitor
   ```
2. Build and run the containers:
   ```bash
   docker compose up --build
   ```
3. Open your browser at `http://localhost:8000`.

### Option B: Local Python Environment Setup

1. Create and activate a virtual environment:
   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .venv\Scripts\Activate.ps1
   # Linux/macOS:
   source .venv/bin/activate
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements-dev.txt
   ```
3. Copy environment configuration:
   ```bash
   cp .env.example .env
   ```
4. Run migrations:
   ```bash
   python manage.py migrate
   ```
5. Seed demo data (Regions, Schools, Measurement Types, Roles, Demo Children):
   ```bash
   python manage.py seed_demo_data
   ```
6. Start the local server:
   ```bash
   python manage.py runserver
   ```
7. Visit `http://127.0.0.1:8000`.

---

## 4. Role-Based Access Control (RBAC) & Test Accounts

Demo accounts are created by `python manage.py seed_demo_data`. Their password is taken from the `DEMO_USER_PASSWORD` environment variable (a random one is generated and printed if it is unset).

| Role | Username | Scope & Permissions |
| :--- | :--- | :--- |
| **Super Admin** | `admin` | Full system administration, protocol management, audit logs, and exclusive access to the restricted child identity table (PII). |
| **Scientific Supervisor** | `supervisor` | Read access to all regions, cross-sectional and longitudinal analytics, scientific exports. |
| **Researcher** | `researcher` | Participant registration, multi-replicate measurement recording, and visit assessments. |
| **Regional Operator** | `operator_tashkent` | Strictly scoped to participants and schools within their assigned administrative region (Tashkent). |
| **Statistician** | `statistician` | Cross-sectional and longitudinal modeling, hypothesis testing, and scientific reports. |

---

## 5. Home Dashboard (12 Modules)

The dashboard presents a modern 4×3 grid of rounded speech-bubble cards with distinct border colors:
1. 📘 **O'quvchilar bazasi** (*Participants Registry*) - `#2563EB`
2. 📏 **Antropometrik o'lchovlar** (*Measurement Entry*) - `#059669`
3. ⚡ **Avtomatik hisoblash** (*Automatic Calculation: BMI, Z-score*) - `#D97706`
4. 📚 **Me'yorlar bazasi** (*Reference Standards: WHO 2007 + National*) - `#7C3AED`
5. 📊 **Statistik tahlil** (*Statistical Analysis: Descriptive, Tests, Models*) - `#DC2626`
6. 📈 **Dinamik monitoring** (*Longitudinal Growth Trajectories & MixedLM*) - `#0891B2`
7. 🗺️ **Demografik ma'lumotlar** (*Geography: Region/District/School, Urban/Rural*) - `#4F46E5`
8. 🔬 **Tekshirish usullari** (*Protocols, Calibration & QC*) - `#0D9488`
9. 📝 **Qo'shimcha ma'lumotlar** (*Physical Activity & Lifestyle*) - `#EA580C`
10. ⚙️ **Tizim sozlamalari** (*Users, Roles, Languages*) - `#475569`
11. 🛡️ **Ma'lumotlar xavfsizligi** (*Audit Trail & Informed Consent*) - `#0284C7`
12. 📑 **Ilmiy hisobotlar** (*Scientific Reports & Exports: Excel/CSV/PDF*) - `#16A34A`

---

## 6. Official WHO 2007 Data Ingestion

Official LMS reference files must be placed in `/data/who/`:
- `hfawho2007.txt` (or `hfa_boys.csv` & `hfa_girls.csv`)
- `bfawho2007.txt` (or `bmi_boys.csv` & `bmi_girls.csv`)

Import official tables with:
```bash
python manage.py import_who_reference
```
*(If files are missing, the command fails with explicit instructions on downloading the official tables from the WHO website).*

---

## 7. Automated Testing

Run the full automated test suite (LMS formulas, WHO test vectors, QC delta rules, RBAC, statistics, MixedLM, PDF generation, backup command):
```bash
pytest
```
*Current test suite: 28 passed.*

---

## 8. Database Backup & Disaster Recovery

Create a timestamped backup with SHA-256 integrity hash:
```bash
python manage.py backup_database
```
Backups are archived in `backups/`.

---

## 9. Documentation Directory

- [`docs/USER_GUIDE.md`](docs/USER_GUIDE.md): Field Researcher and Operator manual.
- [`docs/ADMIN_GUIDE.md`](docs/ADMIN_GUIDE.md): Administrator and security guide.
- [`docs/SCIENTIFIC_METHODOLOGY.md`](docs/SCIENTIFIC_METHODOLOGY.md): Biostatistical formulations, LMS tail adjustments, and MixedLM clustering specifications.

