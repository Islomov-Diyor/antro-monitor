# ANTHRO-MONITOR: Foydalanuvchi Qo'llanmasi (Field Researcher Guide)

Ushbu qo'llanma O'zbekiston maktab o'quvchilari antropometrik ko'rsatkichlarini tadqiq etayotgan dala tadqiqotchilari (Researchers) va hududiy operatorlar (Regional Operators) uchun mo'ljallangan.

---

## 1. Tizimga Kirish va Hududiy Cheklovlar

1. Brauzeringizda tizim manzilini oching (masalan, `http://localhost:8000`).
2. Login va parolingizni kiriting:
   - **Tadqiqotchi:** `researcher`
   - **Toshkent viloyati operatori:** `operator_tashkent`
   - Parolni tizim administratoridan oling.
3. **Eslatma:** Hududiy operatorlar faqat o'zlariga biriktirilgan viloyat maktablari va o'quvchilari ma'lumotlarini ko'rishlari va kiritishlari mumkin.

---

## 2. Yangi Ishtirokchini Ro'yxatga Olish

1. Bosh sahifadagi **"Yangi o'quvchi qo'shish"** yoki **"O'quvchilar bazasi"** modulidagi tugmani bosing.
2. **Kaskadli tanlov:**
   - Avval **Viloyat**ni tanlang.
   - Keyin ushbu viloyatga tegishli **Tuman / Shahar** ro'yxatdan chiqadi.
   - So'ngra tanlangan tuman maktabini tanlang (Maktab yonida shahar yoki qishloq toifasi ko'rsatiladi).
3. **Tadqiqot kodi (ID):** Har bir o'quvchiga unikal `AM-XXXXXX` (masalan, `AM-000101`) formati beriladi.
4. **Jinsi va Tug'ilgan sanasi:** 7–17 yosh oralig'idagi o'quvchilar qabul qilinadi.
5. **Etik Rozilik Holati (Muhim!):**
   - Ota-onaning yozma rozilik xati bo'lmasa, tizim o'lchov olishga ruxsat bermaydi.
   - Holat **"Tasdiqlangan (Confirmed)"** bo'lishi shart.
6. **Saqlash** tugmasini bosing.

---

## 3. Tadqiqot Tashrifini Qayd Etish

1. O'quvchi kartasiga o'ting va **"Yangi tashrif qo'shish"** tugmasini bosing.
2. Tashrif tartib raqami (`1` = Boshlang'ich, `2`, `3`... = Dinamik monitoring) va tashrif sanasini kiriting.
3. Tizim tashrif sanasi va tug'ilgan sana asosida o'quvchining oylardagi aniq yoshini avtomatik hisoblaydi:
   $$\text{Yosh (oyda)} = \frac{\text{Tashrif sanasi} - \text{Tug'ilgan sana}}{30.4375}$$

---

## 4. Antropometrik O'lchovlar va Jonli QC Nazorati

1. **Standart kalibratsiyalangan asbob**ni tanlang (masalan, *Seca 213 stadiometr*, *Tanita tarozi*, *Holtain kaliper*).
2. **Ko'p takrorli o'lchov qoidasi:**
   - Har bir parametr uchun **1-o'lchov (R1)** va **2-o'lchov (R2)** kiritiladi.
   - Tizim real vaqtda $|R_1 - R_2|$ farqini hisoblaydi.
   - Agar farq tolerans limitidan kam yoki teng bo'lsa: yashil belgi chiqadi, yakuniy qiymat $(R_1 + R_2) / 2$ bo'ladi.
   - Agar farq tolerans limitidan oshsa: qizil ogohlantirish chiqadi va **3-o'lchov (R3)** talab etiladi. Yakuniy qiymat sifatida uchta o'lchov medianasi olinadi.
3. **Biologik ehtimollik nazorati:**
   - Agar kiritilgan qiymat me'yordan favqulodda og'sa (masalan, 10 yoshli bolaning bo'yi 60 sm yoki 230 sm kiritilsa), tizim uni "Shubhali qiymat" sifatida bayroqcha (flag) bilan belgilaydi. Hech qachon o'chirib yuborilmaydi.
4. **"Saqlash va Avtomatik hisoblash"** tugmasini bosing.

---

## 5. Avtomatik Ilmiy Natijalar va O'sish Grafiklari

Saqlangandan so'ng, tizim avtomatik ravishda quyidagilarni hisoblaydi:
- **Tana vazni indeksi (BMI):** $\text{Vazn (kg)} / (\text{Bo'y (m)})^2$
- **WHO 2007 Bo'y Z-score va Persentili** (Stunting tekshiruvi)
- **WHO 2007 BMI Z-score va Persentili** (Semizlik, ortiqcha vazn yoki ozg'inlik tekshiruvi)
- **Bel / Bo'y nisbati (WHtR):** Yurak-qon tomir xavfi indikatori
- **O'tirish bo'yi nisbati va Oyoq uzunligi nisbati**
- **Teri-yog' burmalari yig'indisi (mm)**
- **Yillik bo'y o'sish tezligi (Velocity, cm/yil):** 2 va undan ortiq tashriflar mavjud bo'lganda.

---

## 6. Individual PDF Hisobotini Chop Etish

1. O'quvchi kartasida **"PDF hisobot"** tugmasini bosing.
2. Tizim rasmiy, chop etishga tayyor ilmiy PDF hujjatini shakllantiradi:
   - Demografik ma'lumotlar
   - Barcha tashriflar bo'yicha dinamik o'zgarishlar jadvali
   - JSST toifalari bo'yicha antropometrik baholash
   - Tadqiqotchi va Ilmiy rahbarning imzo joyi.

