import math
from decimal import Decimal
from scipy.stats import norm

ALGORITHM_VERSION = 'ANTHRO_ALGO_1.0.0'
WHO_REFERENCE_VERSION = 'WHO_2007_v1.0'

def calculate_lms_zscore(X: float, L: float, M: float, S: float, apply_tail_adjustment: bool = False) -> float:
    """
    Computes exact Z-score using Cole & Green's LMS method with WHO 2007 tail adjustments.
    
    Formula:
        If L == 0:
            Z = ln(X / M) / S
        Else:
            Z = ((X / M)^L - 1) / (L * S)
            
    WHO Tail Adjustment (Mandatory for BMI-for-age when |Z| > 3):
        If Z > 3:
            SD3pos = M * (1 + L * S * 3)^(1 / L)
            SD23pos = SD3pos - M * (1 + L * S * 2)^(1 / L)
            Z_adj = 3 + (X - SD3pos) / SD23pos
        If Z < -3:
            SD3neg = M * (1 + L * S * (-3))^(1 / L)
            SD23neg = M * (1 + L * S * (-2))^(1 / L) - SD3neg
            Z_adj = -3 + (X - SD3neg) / SD23neg
    """
    if X <= 0 or M <= 0 or S <= 0:
        raise ValueError(f"X, M, and S must be strictly positive. Got X={X}, M={M}, S={S}")

    # Standard Box-Cox calculation
    if abs(L) < 1e-7:
        z = math.log(X / M) / S
    else:
        z = ((math.pow(X / M, L)) - 1.0) / (L * S)

    # WHO Tail Adjustment for BMI-for-age
    if apply_tail_adjustment:
        if z > 3.0:
            if abs(L) < 1e-7:
                sd3pos = M * math.exp(S * 3.0)
                sd2pos = M * math.exp(S * 2.0)
            else:
                sd3pos = M * math.pow(1.0 + L * S * 3.0, 1.0 / L)
                sd2pos = M * math.pow(1.0 + L * S * 2.0, 1.0 / L)
            sd23pos = sd3pos - sd2pos
            if abs(sd23pos) > 1e-7:
                z = 3.0 + (X - sd3pos) / sd23pos
        elif z < -3.0:
            if abs(L) < 1e-7:
                sd3neg = M * math.exp(S * (-3.0))
                sd2neg = M * math.exp(S * (-2.0))
            else:
                sd3neg = M * math.pow(1.0 + L * S * (-3.0), 1.0 / L)
                sd2neg = M * math.pow(1.0 + L * S * (-2.0), 1.0 / L)
            sd23neg = sd2neg - sd3neg
            if abs(sd23neg) > 1e-7:
                z = -3.0 + (X - sd3neg) / sd23neg

    return z

def calculate_percentile_from_z(z: float) -> float:
    """
    Computes percentile corresponding to Z-score using Gaussian cumulative distribution function Phi(Z) * 100.
    """
    p = float(norm.cdf(z)) * 100.0
    return max(0.01, min(99.99, p))

def classify_bmi_for_age(z: float) -> str:
    """
    Official WHO 2007 BMI-for-age classification (5-19 years):
    - Z < -3: Severe thinness (O'ta ozg'inlik)
    - -3 <= Z < -2: Thinness (Ozg'inlik)
    - -2 <= Z <= +1: Normal (Me'yor)
    - +1 < Z <= +2: Overweight (Ortiqcha vazn)
    - Z > +2: Obesity (Semizlik)
    """
    if z < -3.0:
        return "O'ta ozg'inlik (Severe thinness)"
    elif z < -2.0:
        return "Ozg'inlik (Thinness)"
    elif z <= 1.0:
        return "Me'yor (Normal)"
    elif z <= 2.0:
        return "Ortiqcha vazn (Overweight)"
    else:
        return "Semizlik (Obesity)"

def classify_height_for_age(z: float) -> str:
    """
    Official WHO 2007 Height-for-age classification (5-19 years):
    - Z < -2: Stunting (Past bo'ylilik)
    - -2 <= Z < -1: Mild stunting (O'rtacha past bo'y)
    - -1 <= Z <= +2: Normal (Me'yor)
    - Z > +2: Tall stature (Baland bo'ylilik)
    """
    if z < -2.0:
        return "Past bo'ylilik (Stunting)"
    elif z < -1.0:
        return "O'rtacha past bo'y (Mild shortness)"
    elif z <= 2.0:
        return "Me'yor (Normal)"
    else:
        return "Baland bo'ylilik (Tall stature)"

