# ANTHRO-MONITOR: Ilmiy Metodologiya va Biostatistika (Scientific Methodology)

Ushbu hujjat **ANTHRO-MONITOR** tizimida realizatsiya qilingan matematik, biostatistik va antropometrik formulalarni, Jahon Sog'liqni Saqlash Tashkiloti (WHO 2007) me'yoriy modellari bilan hisoblash qoidalarini hamda O'zbekiston milliy me'yorlarini ishlab chiqish metodologiyasini bayon qiladi.

---

## 1. Yoshi Hisoblash va Oylarga O'tkazish

Maktab o'quvchilarining jismoniy rivojlanishi va o'sish sur'atlari oylarga bog'liq bo'lganligi sababli, yosh kalendar sanalar farqi orqali aniq oylarda hisoblanadi:

$$\text{Aniq yosh (oylarda)} = \frac{\text{Tashrif sanasi} - \text{Tug'ilgan sana}}{30.4375 \text{ kun}}$$

- $30.4375$ &mdash; o'rtacha quyosh oyi davomiyligi ($365.25 / 12$).
- Tizim $61 \le \text{yosh} \le 228$ oy (5.0 dan 19.0 yoshgacha, maqsadli kohorta 7–17 yosh $\approx 84–204$ oy) oralig'ida JSST standartlarini qo'llaydi.

---

## 2. JSST (WHO 2007) LMS Metodologiyasi

Cole va Green tomonidan ishlab chiqilgan LMS usuli har bir yosh oyi bo'yicha taqsimotni uchta parametr bilan ifodalaydi:
- $L$ (Box-Cox power) &mdash; taqsimotning asimmetriya (skewness) ko'rsatkichi;
- $M$ (Median) &mdash; yoshga mos mediana qiymati;
- $S$ (Coefficient of variation) &mdash; variatsiya koeffitsiyenti ($SD / M$).

### Asosiy Box-Cox Formulalari:
Agar $L \neq 0$ bo'lsa:
$$Z = \frac{(X / M)^L - 1}{L \cdot S}$$

Agar $L = 0$ bo'lsa (Log-normal holat):
$$Z = \frac{\ln(X / M)}{S}$$

### Chetki Qiymatlar Uchun WHO Tail Adjustment ($|Z| > 3$):
Tana vazni indeksi (BMI-for-age) kabi kuchli asimmetrik taqsimotlarda chetki qiymatlarda Box-Cox funksiyasi eksponensial noaniqlik keltirib chiqarishi mumkin. JSST tavsiyasiga ko'ra quyidagi chiziqli ekstrapolyatsiya qo'llaniladi:

1. Agar $Z > +3$ bo'lsa:
   $$SD_{3pos} = M \cdot (1 + L \cdot S \cdot 3)^{1/L}$$
   $$SD_{23pos} = SD_{3pos} - M \cdot (1 + L \cdot S \cdot 2)^{1/L}$$
   $$Z^* = 3 + \frac{X - SD_{3pos}}{SD_{23pos}}$$

2. Agar $Z < -3$ bo'lsa:
   $$SD_{3neg} = M \cdot (1 + L \cdot S \cdot (-3))^{1/L}$$
   $$SD_{23neg} = M \cdot (1 + L \cdot S \cdot (-2))^{1/L} - SD_{3neg}$$
   $$Z^* = -3 + \frac{X - SD_{3neg}}{SD_{23neg}}$$

### Persentilga O'tkazish:
$$\text{Persentil} = \Phi(Z^*) \times 100 = \frac{1}{\sqrt{2\pi}} \int_{-\infty}^{Z^*} e^{-t^2/2} dt \times 100$$
*(Hisoblash `scipy.stats.norm.cdf` orqali amalga oshiriladi)*.

---

## 3. Antropometrik Tasnif Toifalari

| Ko'rsatkich | Z-score diapazoni | Ilmiy baholash | Izoh |
| :--- | :--- | :--- | :--- |
| **BMI-for-age** | $Z < -3.0$ | O'ta ozg'inlik (Severe thinness) | Oqsil-energiya yetishmovchiligi xavfi |
| **BMI-for-age** | $-3.0 \le Z < -2.0$ | Ozg'inlik (Thinness) | Tana vazni yetishmovchiligi |
| **BMI-for-age** | $-2.0 \le Z \le +1.0$ | Me'yor (Normal) | Tavsiya etilgan oraliq |
| **BMI-for-age** | $+1.0 < Z \le +2.0$ | Ortiqcha vazn (Overweight) | Semizlikka moyillik |
| **BMI-for-age** | $Z > +2.0$ | Semizlik (Obesity) | Moddalar almashinuvi xavfi |
| **Height-for-age** | $Z < -2.0$ | Past bo'ylilik (Stunting) | Surunkali rivojlanishdan orqada qolish |
| **Height-for-age** | $-2.0 \le Z < -1.0$ | O'rtacha past bo'ylilik | Subnormal bo'y |
| **Height-for-age** | $-1.0 \le Z \le +2.0$ | Me'yor (Normal) | O'rtacha bo'y ko'rsatkichi |
| **Height-for-age** | $Z > +2.0$ | Baland bo'ylilik (Tall stature) | Giperstaturiya |

> [!NOTE]
> Barcha baholashlar ilmiy-antropometrik monitoring toifalari bo'lib, klinik tashxis hisoblanmaydi.

---

## 4. Olingan Morfologik Indekslar

1. **Tana Vazni Indeksi (BMI):**
   $$\text{BMI} = \frac{\text{Vazn (kg)}}{(\text{Tik turgan bo'y (m)})^2}$$

2. **Bel / Bo'y Nisbati (Waist-to-Height Ratio - WHtR):**
   $$\text{WHtR} = \frac{\text{Bel aylanasi (cm)}}{\text{Tik turgan bo'y (cm)}}$$
   - $\text{WHtR} \le 0.5$ &mdash; Normal metabolik oraliq.
   - $\text{WHtR} > 0.5$ &mdash; Qorin (vissseral) semirishi va kardiovaskulyar xavf ko'rsatkichi.

3. **O'tirish Bo'yi Indeksi (Sitting Height Ratio):**
   $$\text{SHR} = \frac{\text{O'tirgan holdagi bo'y (cm)}}{\text{Tik turgan bo'y (cm)}} \times 100$$

4. **Yelka / Chanoq Nisbati (Biacromial / Bicristal ratio):**
   $$\text{S/P} = \frac{\text{Akromial yelka kengligi (cm)}}{\text{Kristal chanoq kengligi (cm)}}$$

5. **Teri-Yog' Burmalari Yig'indisi:**
   $$\Sigma \text{SF} = \text{Tritseps} + \text{Bitseps} + \text{Kurak osti} + \text{Yonbosh usti (mm)}$$

6. **Yillik Bo'y O'sish Tezligi (Annual Height Velocity):**
   $$\text{Velocity (cm/yil)} = \frac{H_2 - H_1}{(t_2 - t_1) / 365.25}$$

---

## 5. Biostatistika va Gipotezalar Tanlash Daraxti

```mermaid
flowchart TD
    DATA["Ma'lumotlar to'plami"] --> NORM{"Shapiro-Wilk Normallik testi (p >= 0.05?)"}
    NORM -- "Ha (Normal)" --> G2{"Guruhlar soni nechta?"}
    NORM -- "Yo'q (Asimmetrik)" --> NG2{"Guruhlar soni nechta?"}
    
    G2 -- "2 ta guruh (O'g'il vs Qiz)" --> TTEST["Styudent t-testi (Welch t-test)"]
    G2 -- "3+ guruh (Viloyatlar)" --> ANOVA["Bir omilli ANOVA (F-test)"]
    
    NG2 -- "2 ta guruh (O'g'il vs Qiz)" --> MW["Mann-Whitney U testi"]
    NG2 -- "3+ guruh (Viloyatlar)" --> KW["Kruskal-Wallis H testi"]

    ANOVA --> BONF["Bonferroni post-hoc tuzatishi"]
    KW --> BONF
```

---

## 6. Longitudinal Aralash Modellar (Linear Mixed-Effects Models)

O'quvchilar ustida olib boriladigan ko'p yillik monitoringda bir bolaga tegishli takroriy tashriflar o'zaro korrelyatsiyaga ega bo'ladi. Shu sababli statsmodels `MixedLM` quyidagi ierarxik model orqali tahlil qilinadi:

$$Y_{ij} = \beta_0 + \beta_1 \cdot \text{Age}_{ij} + \beta_2 \cdot \text{Sex}_i + u_i + \epsilon_{ij}$$

- $u_i \sim \mathcal{N}(0, \sigma^2_u)$ &mdash; Bolaning individual boshlang'ich o'sish farqi (Random Intercept);
- $\epsilon_{ij} \sim \mathcal{N}(0, \sigma^2_\epsilon)$ &mdash; Qoldiq xatolik (Residual Variance);
- $\text{ICC} = \frac{\sigma^2_u}{\sigma^2_u + \sigma^2_\epsilon}$ &mdash; O'quvchi ichki korrelyatsiya koeffitsiyenti (Intraclass Correlation).

