# ANTHRO-MONITOR: Administrator va Xavfsizlik Qo'llanmasi (Admin Guide)

Ushbu qo'llanma tizim Super Administratori va Ilmiy rahbarlar uchun platformani sozlash, foydalanuvchilar va rollarni boshqarish, axborot xavfsizligi va zaxiralash tartiblarini bayon qiladi.

---

## 1. 5 Darajali RBAC Rollar Boshqaruvi

Tizimda 5 ta asosiy ilmiy rol mavjud:
1. **Super Admin:** Barcha huquqlar, tizim sozlamalari, foydalanuvchilar, protokol yangilash, audit jurnali, va eng muhimi &mdash; bolalarning maxfiy shaxsiy identifikatsiya ma'lumotlariga (PII) ruxsati bor yagona shaxs.
2. **Scientific Supervisor (Ilmiy rahbar):** Barcha hududlar bo'yicha tahliliy o'qish, guruhlar statistikasi, dinamik modellar va eksport huquqi.
3. **Researcher (Tadqiqotchi):** Biriktirilgan maktablarda o'quvchilarni ro'yxatga olish, ko'p takrorli o'lchovlarni kiritish va shaxsiy o'sish kartalarini monitoring qilish.
4. **Regional Operator (Hududiy operator):** Faqat o'z viloyatiga cheklangan; boshqa viloyat o'quvchilarini ko'ra olmaydi yoki tahrirlay olmaydi.
5. **Statistician (Biostatistik):** Anonim ma'lumotlar bazasida gipotezalarni tekshirish (t-test, ANOVA, Mann-Whitney), ko'p o'zgaruvchili regressiya, MixedLM modellarini shakllantirish va eksport qilish.

---

## 2. Bolalar Shaxsiy Ma'lumotlarini Himoyalash (PII Isolation)

Bioetika va ilmiy standartlarga muvofiq:
- O'quvchilarning ismi, familiyasi, ota-onasining ismi va telefon raqamlari asosiy tahlil jadvallarida **saqlanmaydi**.
- Ushbu ma'lumotlar `ParticipantIdentity` alohida jadvalida saqlanadi va faqat `Super Admin` akkaunti orqali ko'rinadi.
- API, CSV, Excel va umumiy tahlillarda faqat anonimlashtirilgan `AM-XXXXXX` kodi aks etadi.

---

## 3. Audit Jurnali (Audit Trail)

Tizimdagi har bir muhim operatsiya avtomatik ravishda qayd etiladi:
- Yangi ishtirokchi yaratish (`CREATE`)
- O'lchovlarni o'zgartirish (`UPDATE`)
- O'chirish (`DELETE`)
- Ma'lumotlarni Excel yoki CSV formatida yuklab olish (`EXPORT`)

Jurnalda foydalanuvchi nomi, roli, amal vaqti, model nomi, o'zgarishlar diff-formati va foydalanuvchining IP-manzili qayd etiladi.
Ko'rish manzili: `/audit/` (Faqat Super Admin va Ilmiy rahbar ko'ra oladi).

---

## 4. Ma'lumotlar Bazasini Zaxiralash va Qayta Tiklash

### Avtomatik Zaxira Yaratish
Quyidagi boshqaruv buyrug'i orqali istalgan vaqtda to'liq bazaning zaxira nusxasi (SHA-256 xeshi bilan) olinadi:
```bash
python manage.py backup_database
```
Zaxira fayllari `backups/` papkasida vaqt tamg'asi bilan saqlanadi (masalan, `anthro_backup_20261105_201033.sqlite3` yoki PostgreSQL `.sql`).

### Zaxiradan Qayta Tiklash (Disaster Recovery)
1. Serverni to'xtating:
   ```bash
   docker compose down
   # yoki mahalliy serverni to'xtating
   ```
2. Zaxira nusxasini asosiy baza fayliga qaytaring:
   ```bash
   cp backups/anthro_backup_YYYYMMDD_HHMMSS.sqlite3 db.sqlite3
   ```
3. Tekshiruvni ishga tushiring:
   ```bash
   python manage.py check
   pytest
   ```

---

## 5. Xavfsizlik Sozlamalari (Production Hardening)

`config/settings/production.py` faylida quyidagi xavfsizlik direktivalari faollashtirilgan:
- `DEBUG = False`
- `SESSION_COOKIE_SECURE = True` va `CSRF_COOKIE_SECURE = True`
- `SESSION_COOKIE_HTTPONLY = True` (XSS hujumlaridan himoya)
- `X_FRAME_OPTIONS = 'DENY'` (Clickjacking himoyasi)
- `SECURE_CONTENT_TYPE_NOSNIFF = True` (MIME sniffing himoyasi)
- `SECURE_HSTS_SECONDS = 31536000` (HTTPS Strict Transport Security)
- Parol talablari: kamida 8 belgi, raqamlar, murakkablik tekshiruvi.

