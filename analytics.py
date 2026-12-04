"""
analytics.py
Módulo de cálculo bioenergético, gasto por actividad física (METs)
y motor analítico de toma de decisiones sobre el peso y detección de estancamiento.
Implementación estricta del Protocolo Nutricional Oficial (Guia_Nutricion-1.pdf y Plan_Nutricional.pdf).
"""

import datetime
import re
from typing import Dict, List, Any, Optional

# -----------------------------------------------------------------------------
# 0. FORMATEO Y PARSEO NUMÉRICO REGIONAL ('.' miles, ',' decimal)
# -----------------------------------------------------------------------------
_THOUSANDS_RE = re.compile(r"^[+-]?\d{1,3}(\.\d{3})+$")

def parse_float(val: Any, default: Optional[float] = None) -> float:
    """Convierte entradas numéricas en formato ES/AR (coma decimal, punto de miles) o estándar a float."""
    if isinstance(val, bool):
        if default is not None:
            return float(default)
        raise ValueError("Valor booleano inválido")
    if isinstance(val, (int, float)):
        return float(val)
    s = str(val).strip().replace(" ", "") if val is not None else ""
    if not s:
        if default is not None:
            return float(default)
        raise ValueError("Valor vacío")
    if "," in s:
        s = s.replace(".", "").replace(",", ".")
    elif _THOUSANDS_RE.match(s):
        s = s.replace(".", "")
    try:
        return float(s)
    except (ValueError, TypeError):
        if default is not None:
            return float(default)
        raise ValueError(f"Número no válido: {val}")

def parse_int(val: Any, default: Optional[int] = None) -> int:
    """Convierte entradas numéricas con formato regional a entero redondeado."""
    try:
        return int(round(parse_float(val)))
    except (ValueError, TypeError):
        if default is not None:
            return int(default)
        raise

def fmt_int(val: Any) -> str:
    """Formatea enteros usando punto como separador de miles (ej. 1.000, 2.850)."""
    try:
        n = int(round(float(val if val is not None else 0)))
        return f"{n:,}".replace(",", ".")
    except (ValueError, TypeError):
        return "0"

def fmt_dec(val: Any, decimals: int = 1, strip_zeros: bool = False) -> str:
    """Formatea decimales con punto de miles y coma decimal (ej. 87,5 o 1.250,5)."""
    try:
        num = float(val if val is not None else 0)
        formatted = f"{num:,.{decimals}f}".replace(",", "_").replace(".", ",").replace("_", ".")
        if strip_zeros and "," in formatted:
            formatted = formatted.rstrip("0").rstrip(",")
        return formatted
    except (ValueError, TypeError):
        return "0"

# -----------------------------------------------------------------------------
# 1. CONSTANTES METABÓLICAS (Compendium of Physical Activities)
# -----------------------------------------------------------------------------
MET_WALKING = 150.0 / (87.5 * 0.5)               # Caminata moderada (150 kcal / 30 min a 87.5 kg)
MET_BIKE_MODERATE = 195.0 / (87.5 * (20.0 / 60.0))  # Bicicleta fija moderada (195 kcal / 20 min a 87.5 kg)
MET_STRENGTH_TRAINING = 350.0 / (87.5 * (50.0 / 60.0))  # Sobrecarga / pesas (350 kcal / 50 min a 87.5 kg)

def calculate_met_calories(met: float, weight_kg: float, minutes: int) -> float:
    """Fórmula científica estándar: Calorías = MET * Peso (kg) * (Minutos / 60)"""
    if weight_kg <= 0 or minutes <= 0:
        return 0.0
    return round(met * weight_kg * (minutes / 60.0), 1)

def calculate_walking_calories(weight_kg: float, minutes: int = 15) -> float:
    return calculate_met_calories(MET_WALKING, weight_kg, minutes)

def calculate_bike_calories(weight_kg: float, minutes: int = 20) -> float:
    return calculate_met_calories(MET_BIKE_MODERATE, weight_kg, minutes)

def calculate_strength_calories(weight_kg: float, minutes: int = 50) -> float:
    return calculate_met_calories(MET_STRENGTH_TRAINING, weight_kg, minutes)

# -----------------------------------------------------------------------------
# 2. ACTIVIDADES POR TIPO DE DÍA
# -----------------------------------------------------------------------------
def get_preset_activities_for_day_type(day_type: str, weight_kg: float = 87.5, preset_override: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
    """
    Devuelve la lista de actividades configuradas para el tipo de día seleccionado
    calculando las calorías quemadas según el peso corporal del perfil.
    """
    if not preset_override:
        return []

    activities = []
    walk_min = preset_override.get('walk_min', 0)
    weights_min = preset_override.get('weights_min', 0)
    bike_min = preset_override.get('bike_min', 0)

    if walk_min > 0:
        cals = calculate_walking_calories(weight_kg, walk_min)
        activities.append({
            'activity_type': 'walk_gym_roundtrip',
            'activity_name': f'Caminata ({walk_min} min)',
            'duration_min': walk_min,
            'calories_burned': cals,
            'category': 'walk'
        })
    if weights_min > 0:
        cals = calculate_strength_calories(weight_kg, weights_min)
        activities.append({
            'activity_type': 'weights_session',
            'activity_name': f'Entrenamiento en Gym ({weights_min} min)',
            'duration_min': weights_min,
            'calories_burned': cals,
            'category': 'strength'
        })
    if bike_min > 0:
        cals = calculate_bike_calories(weight_kg, bike_min)
        activities.append({
            'activity_type': 'bike_session_20',
            'activity_name': f'Bicicleta Fija ({bike_min} min)',
            'duration_min': bike_min,
            'calories_burned': cals,
            'category': 'cardio'
        })
    return activities

# -----------------------------------------------------------------------------
# 3. BMR, MACRONUTRIENTES E HIDRATACIÓN
# -----------------------------------------------------------------------------
def calculate_bmr(gender: str = "Hombre", weight_kg: float = 87.5, height_cm: float = 181.0, age_years: int = 21) -> float:
    """Ecuación Mifflin-St Jeor como referencia biofísica."""
    if gender == "Hombre":
        return 10.0 * weight_kg + 6.25 * height_cm - 5.0 * age_years + 5.0
    else:
        return 10.0 * weight_kg + 6.25 * height_cm - 5.0 * age_years - 161.0

ACTIVITY_LEVEL_OPTIONS = [
    "Sedentario (Oficina / sentado)",
    "Ligero (Caminatas cotidianas)",
    "Moderado (Activo en el día)",
    "Alto (De pie / movimiento)",
    "Muy Alto (Trabajo físico)",
]
DEFAULT_ACTIVITY_LEVEL = "Moderado (Activo en el día)"

_MODERATE_PROT_BASE = (155.0 / 87.5) - 0.1
PROTEIN_ACTIVITY_FACTORS = {
    "Sedentario (Oficina / sentado)": 1.55,
    "Ligero (Caminatas cotidianas)": 1.62,
    "Moderado (Activo en el día)": _MODERATE_PROT_BASE,
    "Alto (De pie / movimiento)": 1.75,
    "Muy Alto (Trabajo físico)": 1.85,
    "Sedentario (Poco o nada)": 1.55,
    "Ligero (1 a 3 días/sem)": 1.62,
    "Moderado (3 a 5 días/sem)": _MODERATE_PROT_BASE,
    "Intenso (6 a 7 días/sem)": 1.75,
    "Muy Intenso (Físico diario)": 1.85,
    "Sedentario: poco o nada de ejercicio al día": 1.55,
    "Actividad ligera: ejercicio ligero o deporte 1-3 días a la semana": 1.62,
    "Actividad moderada: ejercicio moderado o deporte 3-5 días a la semana": _MODERATE_PROT_BASE,
    "Actividad intensa: ejercicio intenso o deporte 6-7 días a la semana": 1.75,
    "Actividad muy intensa: ejercicio muy intenso o trabajo físico y ejercicio diario": 1.85,
}

def calculate_profile_macros(
    weight_kg: float,
    target_calories: int,
    gender: str = "Hombre",
    activity_level: str = DEFAULT_ACTIVITY_LEVEL,
    goal: str = "Mantener peso",
) -> Dict[str, int]:
    """
    Calcula macronutrientes dinámicos adaptados a peso, calorías objetivo,
    sexo biológico, nivel de actividad física y objetivo nutricional.
    """
    w = max(30.0, float(weight_kg or 70.0))
    t_cal = max(0, int(target_calories or 0))
    act_str = str(activity_level or "")
    goal_low = str(goal or "").lower()
    is_female = str(gender or "").strip().lower() == "mujer"

    base_prot_per_kg = PROTEIN_ACTIVITY_FACTORS.get(act_str, _MODERATE_PROT_BASE)

    if "déficit" in goal_low or "deficit" in goal_low or "perder" in goal_low:
        prot_goal_adj = 0.1
        fat_base_per_kg = 0.8
    elif "superávit" in goal_low or "superavit" in goal_low or "ganar" in goal_low:
        prot_goal_adj = 0.05
        fat_base_per_kg = 1.0
    else:
        prot_goal_adj = 0.0
        fat_base_per_kg = 0.9

    sex_prot_factor = 0.92 if is_female else 1.0
    sex_fat_adj = 0.1 if is_female else 0.0

    protein_g = int(round(w * (base_prot_per_kg + prot_goal_adj) * sex_prot_factor))
    fat_g = int(round(w * (fat_base_per_kg + sex_fat_adj)))
    carbs_g = max(0, int(round((t_cal - (protein_g * 4) - (fat_g * 9)) / 4.0)))

    return {
        'protein': protein_g,
        'fat': fat_g,
        'carbs': carbs_g,
    }

_MODERATE_NEAT_FACTOR = 2655.0 / 1906.25
ACTIVITY_FACTORS = {
    "Sedentario (Oficina / sentado)": 1.25,
    "Ligero (Caminatas cotidianas)": 1.32,
    "Moderado (Activo en el día)": _MODERATE_NEAT_FACTOR,
    "Alto (De pie / movimiento)": 1.48,
    "Muy Alto (Trabajo físico)": 1.58,
    "Sedentario (Poco o nada)": 1.25,
    "Ligero (1 a 3 días/sem)": 1.32,
    "Moderado (3 a 5 días/sem)": _MODERATE_NEAT_FACTOR,
    "Intenso (6 a 7 días/sem)": 1.48,
    "Muy Intenso (Físico diario)": 1.58,
    "Sedentario: poco o nada de ejercicio al día": 1.25,
    "Actividad ligera: ejercicio ligero o deporte 1-3 días a la semana": 1.32,
    "Actividad moderada: ejercicio moderado o deporte 3-5 días a la semana": _MODERATE_NEAT_FACTOR,
    "Actividad intensa: ejercicio intenso o deporte 6-7 días a la semana": 1.48,
    "Actividad muy intensa: ejercicio muy intenso o trabajo físico y ejercicio diario": 1.58,
}

WATER_ACTIVITY_ADDITIONS = {
    "Sedentario (Oficina / sentado)": 0,
    "Ligero (Caminatas cotidianas)": 350,
    "Moderado (Activo en el día)": 500,
    "Alto (De pie / movimiento)": 750,
    "Muy Alto (Trabajo físico)": 1000,
    "Sedentario (Poco o nada)": 0,
    "Ligero (1 a 3 días/sem)": 350,
    "Moderado (3 a 5 días/sem)": 500,
    "Intenso (6 a 7 días/sem)": 750,
    "Muy Intenso (Físico diario)": 1000,
    "Sedentario: poco o nada de ejercicio al día": 0,
    "Actividad ligera: ejercicio ligero o deporte 1-3 días a la semana": 350,
    "Actividad moderada: ejercicio moderado o deporte 3-5 días a la semana": 500,
    "Actividad intensa: ejercicio intenso o deporte 6-7 días a la semana": 750,
    "Actividad muy intensa: ejercicio muy intenso o trabajo físico y ejercicio diario": 1000,
}

def calculate_water_goal(
    weight_kg: float,
    gender: str = "Hombre",
    height_cm: float = 181.0,
    age_years: int = 21,
    activity_level: str = DEFAULT_ACTIVITY_LEVEL,
    goal: str = "Mantener peso",
    calorie_modifier: int = 0,
    weights_min: int = 0,
    walk_min: int = 0,
    bike_min: int = 0,
    extra_burned_kcal: float = 0.0,
) -> int:
    """
    Calcula la meta diaria de hidratación (ml) ajustada integralmente por:
    peso corporal, sexo biológico, altura, edad, nivel o minutos de actividad física,
    calorías quemadas extra y objetivo calórico (déficit, superávit o mantenimiento).
    """
    w = max(30.0, float(weight_kg or 70.0))
    h = max(120.0, float(height_cm or 170.0))
    a = max(12, int(age_years or 25))
    mod = int(calorie_modifier or 0)

    base_ml = w * 35.0
    sex_adj = -200.0 if str(gender or "").strip().lower() == "mujer" else 0.0
    height_adj = (h - 181.0) * 3.0
    age_adj = max(-150.0, min(100.0, (21 - a) * 3.0))

    w_min = max(0, int(weights_min or 0))
    wk_min = max(0, int(walk_min or 0))
    bk_min = max(0, int(bike_min or 0))
    extra_kcal = max(0.0, float(extra_burned_kcal or 0.0))

    if w_min > 0 or wk_min > 0 or bk_min > 0:
        activity_adj = float(w_min * 8 + wk_min * 5 + bk_min * 10)
    else:
        act_str = str(activity_level or "")
        if act_str in WATER_ACTIVITY_ADDITIONS:
            activity_adj = float(WATER_ACTIVITY_ADDITIONS[act_str])
        elif "tipo de día" in act_str.lower() or "protocolo" in act_str.lower():
            activity_adj = 0.0 if extra_kcal > 0 else 500.0
        else:
            activity_adj = 500.0

    extra_adj = extra_kcal * 1.0

    goal_low = str(goal or "").lower()
    if "déficit" in goal_low or "deficit" in goal_low or "perder" in goal_low:
        goal_adj = (abs(mod) - 500) * 0.2
    elif "superávit" in goal_low or "superavit" in goal_low or "ganar" in goal_low:
        goal_adj = abs(mod) * 0.2
    else:
        goal_adj = 0.0

    total = base_ml + sex_adj + height_adj + age_adj + activity_adj + extra_adj + goal_adj
    return max(1500, int(round(total)))

# -----------------------------------------------------------------------------
# 5. MOTOR ANALÍTICO DE PROGRESO Y DETECCIÓN DE MESETA (14 DÍAS)
# -----------------------------------------------------------------------------
def compute_weekly_weight_trends(weight_logs: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Calcula el promedio aritmético semanal de los pesajes en ayunas, agrupándolos
    en bloques cronológicos de 7 días, y evalúa la tendencia comparando la semana actual
    con la semana previa.
    """
    if not weight_logs:
        return {
            'has_data': False,
            'weeks': [],
            'current_week': None,
            'previous_week': None,
            'delta_kg': 0.0,
            'delta_pct': 0.0,
            'trend_direction': 'neutral'
        }

    parsed_logs = []
    for l in weight_logs:
        date_str = str(l['date']).strip()
        try:
            d = datetime.datetime.strptime(date_str, '%Y-%m-%d').date()
            parsed_logs.append({'date': d, 'weight': float(l['weight'])})
        except Exception:
            continue

    parsed_logs.sort(key=lambda x: x['date'])
    if not parsed_logs:
        return {
            'has_data': False,
            'weeks': [],
            'current_week': None,
            'previous_week': None,
            'delta_kg': 0.0,
            'delta_pct': 0.0,
            'trend_direction': 'neutral'
        }

    grouped_weeks: Dict[str, List[float]] = {}
    week_info: Dict[str, Dict[str, Any]] = {}

    for item in parsed_logs:
        iso_year, iso_week, _ = item['date'].isocalendar()
        key = f"{iso_year}-W{iso_week:02d}"
        if key not in grouped_weeks:
            grouped_weeks[key] = []
            week_info[key] = {
                'key': key,
                'dates': [],
                'weights': []
            }
        grouped_weeks[key].append(item['weight'])
        week_info[key]['dates'].append(item['date'])
        week_info[key]['weights'].append(item['weight'])

    sorted_keys = sorted(grouped_weeks.keys())
    weeks_summary = []

    for k in sorted_keys:
        w_list = grouped_weeks[k]
        avg_w = round(sum(w_list) / len(w_list), 2)
        min_date = min(week_info[k]['dates'])
        max_date = max(week_info[k]['dates'])
        label = f"Semana {min_date.strftime('%d/%m')}"
        weeks_summary.append({
            'key': k,
            'label': label,
            'avg_weight': avg_w,
            'count': len(w_list),
            'start_date': min_date.strftime('%Y-%m-%d'),
            'end_date': max_date.strftime('%Y-%m-%d'),
        })

    current_week = weeks_summary[-1] if weeks_summary else None
    previous_week = weeks_summary[-2] if len(weeks_summary) >= 2 else None

    delta_kg = 0.0
    delta_pct = 0.0
    trend_direction = 'neutral'

    if current_week and previous_week:
        delta_kg = round(current_week['avg_weight'] - previous_week['avg_weight'], 2)
        if previous_week['avg_weight'] > 0:
            delta_pct = round((delta_kg / previous_week['avg_weight']) * 100.0, 2)
        if delta_kg < -0.1:
            trend_direction = 'down'
        elif delta_kg > 0.1:
            trend_direction = 'up'
        else:
            trend_direction = 'flat'

    return {
        'has_data': True,
        'weeks': weeks_summary,
        'current_week': current_week,
        'previous_week': previous_week,
        'delta_kg': delta_kg,
        'delta_pct': delta_pct,
        'trend_direction': trend_direction
    }

def evaluate_plateau_condition(weight_logs: List[Dict[str, Any]], goal: str) -> Dict[str, Any]:
    """
    Algoritmo de Detección de Meseta:
    Identifica si han transcurrido al menos 14 días (2 semanas consecutivas)
    sin descenso significativo en el promedio semanal en contexto de déficit.
    """
    trends = compute_weekly_weight_trends(weight_logs)
    is_deficit = "déficit" in goal.lower() or "perder" in goal.lower()

    result = {
        'trends': trends,
        'is_plateau': False,
        'days_analyzed': 0,
        'diagnosis': 'Progreso normal.',
        'recommendation_a': None,
        'recommendation_b': None
    }

    if not trends['has_data'] or len(trends['weeks']) < 2:
        result['diagnosis'] = 'Datos insuficientes (se requieren al menos 2 semanas de pesajes en ayunas).'
        return result

    dates = []
    for l in weight_logs:
        try:
            dates.append(datetime.datetime.strptime(str(l['date']).strip(), '%Y-%m-%d').date())
        except Exception:
            pass
    if dates:
        dates.sort()
        days_span = (dates[-1] - dates[0]).days + 1
    else:
        days_span = 14

    result['days_analyzed'] = days_span

    # Evaluar meseta: delta_kg >= -0.10 kg en 14 días
    if is_deficit and days_span >= 14:
        delta_kg = trends['delta_kg']
        if delta_kg >= -0.10:
            result['is_plateau'] = True
            cur_w_str = fmt_dec(trends['current_week']['avg_weight'], 2, strip_zeros=True)
            prev_w_str = fmt_dec(trends['previous_week']['avg_weight'], 2, strip_zeros=True)
            sign_str = "+" if delta_kg >= 0 else ""
            delta_str = f"{sign_str}{fmt_dec(delta_kg, 2, strip_zeros=True)}"
            result['diagnosis'] = (
                f"Estancamiento detectado: El promedio semanal ({cur_w_str} kg) "
                f"no muestra descenso respecto a la semana previa ({prev_w_str} kg, diferencia de {delta_str} kg). "
                f"Llevas 14 días sin cambios de peso y conviene ajustar tu plan."
            )
            result['recommendation_a'] = {
                'id': 'cut_150',
                'title': 'Opción A: Recorte Calórico (-150 kcal)',
                'summary': 'Reducir 150 kcal de la meta diaria (ajustando carbohidratos, -38g).',
                'calorie_delta': -150
            }
            result['recommendation_b'] = {
                'id': 'cardio_15',
                'title': 'Opción B: Aumentar Cardio (+15 min)',
                'summary': 'Extender la sesión de bicicleta fija de 20 a 35 min (+15 min de cardio diario).',
                'cardio_extra_min': 15
            }
        else:
            result['diagnosis'] = (
                f"Ritmo saludable: Descenso de {fmt_dec(abs(delta_kg), 2, strip_zeros=True)} kg ({fmt_dec(abs(trends['delta_pct']), 2, strip_zeros=True)}%) "
                f"en el promedio semanal. Buen ritmo de progreso."
            )
    else:
        result['diagnosis'] = "Sin estancamiento en el periodo analizado."

    return result
