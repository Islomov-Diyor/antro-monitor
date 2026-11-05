# RASMIY JSST (WHO 2007) O'SISH STANDARTLARI JADVALLARI

Ushbu papka (`/data/who/`) **JSST (WHO) 2007 5–19 yosh** me'yoriy LMS parametrlarini saqlash uchun mo'ljallangan.

## 1. Rasmiy fayllarni qayerdan yuklab olish mumkin?
Rasmiy manba:
- **JSST rasmiy portali:** https://www.who.int/tools/growth-reference-data-for-5to19-years/indicators
- **WHO 2007 R Macro to'plami:** `WHO2007_R.zip` arxivini ochib, quyidagi fayllarni shu papkaga ko'chiring:
  - `hfawho2007.txt` (Bo'y uzunligi / Yosh bo'yicha LMS jadvali, o'g'il va qiz bolalar)
  - `bfawho2007.txt` (TVI / Yosh bo'yicha LMS jadvali, o'g'il va qiz bolalar)
  - `wfawho2007.txt` (Vazn / Yosh bo'yicha LMS jadvali, 5-10 yosh)

Yoki alohida CSV fayllari:
- `hfa_boys.csv` va `hfa_girls.csv`
- `bmi_boys.csv` va `bmi_girls.csv`

## 2. Jadvallar tuzilishi
Fayl bo'shliq yoki vergul bilan ajratilgan quyidagi ustunlarni o'z ichiga oladi:
- `age` (yoki `month`): 61 dan 228 gacha oylardagi yosh
- `sex`: 1 (o'g'il bola), 2 (qiz bola) - *agar yagona faylda bo'lsa*
- `L`: Box-Cox quvvat koeffitsiyenti (skewness)
- `M`: Mediana qiymati (median)
- `S`: Variatsiya koeffitsiyenti (coefficient of variation)

## 3. Ma'lumotlarni bazaga yuklash buyrug'i
Fayllar ushbu papkaga joylashtirilgach, quyidagi buyruqni bajaring:
```bash
python manage.py import_who_reference
```
Fayllar mavjud bo'lmasa, buyruq aniq va tushunarli ilmiy ogohlantirish beradi.

