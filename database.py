import os
import sqlite3
import datetime

def _default_db_path():
    storage_dir = os.environ.get("FLET_APP_STORAGE_DATA")
    if storage_dir:
        os.makedirs(storage_dir, exist_ok=True)
        return os.path.join(storage_dir, "calorias.db")
    return "calorias.db"

DB_PATH = _default_db_path()
_day_presets_ready_paths = set()
_settings_cache = {}
_foods_cache = {}

def _invalidate_settings_cache():
    _settings_cache.pop(os.path.abspath(DB_PATH), None)

def _invalidate_foods_cache():
    _foods_cache.pop(os.path.abspath(DB_PATH), None)

def get_db_connection():
    conn = sqlite3.connect(DB_PATH, timeout=15)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    c = conn.cursor()
    
    # App Settings
    c.execute('''
        CREATE TABLE IF NOT EXISTS app_settings (
            key TEXT PRIMARY KEY,
            value TEXT
        )
    ''')
    
    # Profile
    c.execute('''
        CREATE TABLE IF NOT EXISTS profile (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            gender TEXT,
            age INTEGER,
            weight REAL,
            height REAL,
            goal TEXT,
            target_calories INTEGER,
            target_protein REAL,
            target_carbs REAL,
            target_fat REAL
        )
    ''')
    
    # Foods
    c.execute('''
        CREATE TABLE IF NOT EXISTS foods (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            calories_per_100g REAL,
            protein_per_100g REAL,
            carbs_per_100g REAL,
            fat_per_100g REAL,
            is_regional INTEGER DEFAULT 0,
            is_recipe INTEGER DEFAULT 0,
            is_favorite INTEGER DEFAULT 0
        )
    ''')
    
    # Diary
    c.execute('''
        CREATE TABLE IF NOT EXISTS diary (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            profile_id INTEGER DEFAULT 0,
            date TEXT,
            food_id INTEGER,
            food_name TEXT,
            amount_g REAL,
            calories REAL,
            protein REAL,
            carbs REAL,
            fat REAL,
            meal_type TEXT DEFAULT 'Snack'
        )
    ''')
    
    # Water Log
    c.execute('''
        CREATE TABLE IF NOT EXISTS water_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            profile_id INTEGER DEFAULT 0,
            date TEXT,
            amount_ml INTEGER
        )
    ''')
    
    # Weight Log
    c.execute('''
        CREATE TABLE IF NOT EXISTS weight_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            profile_id INTEGER DEFAULT 0,
            date TEXT,
            weight REAL
        )
    ''')

    # Activity Log (Gasto Energético Específico)
    c.execute('''
        CREATE TABLE IF NOT EXISTS activity_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            profile_id INTEGER DEFAULT 0,
            date TEXT,
            activity_type TEXT,
            activity_name TEXT,
            duration_min INTEGER,
            calories_burned REAL,
            category TEXT DEFAULT 'manual'
        )
    ''')
    
    try:
        c.execute('ALTER TABLE diary ADD COLUMN profile_id INTEGER DEFAULT 0')
    except Exception:
        pass
    try:
        c.execute('ALTER TABLE water_log ADD COLUMN profile_id INTEGER DEFAULT 0')
    except Exception:
        pass
    try:
        c.execute('ALTER TABLE diary ADD COLUMN meal_type TEXT DEFAULT "Snack"')
    except Exception:
        pass
    try:
        c.execute('ALTER TABLE profile ADD COLUMN target_protein REAL DEFAULT 150')
    except Exception:
        pass
    try:
        c.execute('ALTER TABLE profile ADD COLUMN target_carbs REAL DEFAULT 200')
    except Exception:
        pass
    try:
        c.execute('ALTER TABLE profile ADD COLUMN target_fat REAL DEFAULT 60')
    except Exception:
        pass
        
    try:
        c.execute('ALTER TABLE profile ADD COLUMN water_goal INTEGER DEFAULT 2000')
    except Exception:
        pass
        
    try:
        c.execute('ALTER TABLE profile ADD COLUMN activity_level TEXT DEFAULT "Actividad moderada: ejercicio moderado o deporte 3-5 días a la semana"')
    except Exception:
        pass
        
    try:
        c.execute('CREATE INDEX IF NOT EXISTS idx_foods_name ON foods(name)')
        c.execute('CREATE INDEX IF NOT EXISTS idx_foods_flags ON foods(is_favorite, is_regional, is_recipe)')
        c.execute('CREATE INDEX IF NOT EXISTS idx_diary_date ON diary(date, profile_id)')
        c.execute('CREATE INDEX IF NOT EXISTS idx_activity_date ON activity_log(date, profile_id)')
        c.execute('CREATE INDEX IF NOT EXISTS idx_water_date ON water_log(date, profile_id)')
        c.execute('CREATE INDEX IF NOT EXISTS idx_weight_profile ON weight_log(profile_id, date)')
    except Exception:
        pass
        
    try:
        c.execute('PRAGMA journal_mode=WAL')
        c.execute('PRAGMA synchronous=NORMAL')
        c.execute('PRAGMA temp_store=MEMORY')
        c.execute('PRAGMA cache_size=-4000')
    except Exception:
        pass

    conn.commit()
    conn.close()
    
    _day_presets_ready_paths.discard(os.path.abspath(DB_PATH))
    _invalidate_settings_cache()
    _invalidate_foods_cache()
    init_day_presets()
    seed_regional_foods()

def seed_regional_foods():
    conn = get_db_connection()
    c = conn.cursor()

    c.execute('SELECT COUNT(*) FROM foods')
    count = c.fetchone()[0]
    if count > 0:
        conn.close()
        return

    # Catálogo curado: Alimentos comunes y habituales + Regionales de Misiones
    curated_foods = [
        # --- REGIONALES (Misiones) (is_regional = 1) ---
        ("Mandioca hervida", 160, 1.4, 38.0, 0.3, 1),
        ("Mandioca frita", 310, 1.2, 40.0, 16.0, 1),
        ("Chipa de almidón (chipa tradicional)", 320, 10.0, 40.0, 14.0, 1),
        ("Chipa guasú", 260, 9.0, 25.0, 14.0, 1),
        ("Caburé", 330, 11.0, 38.0, 15.0, 1),
        ("Reviro tradicional", 350, 6.0, 45.0, 18.0, 1),
        ("Reviro con huevo", 310, 9.0, 36.0, 15.0, 1),
        ("Mbeyú", 300, 5.0, 45.0, 12.0, 1),
        ("Sopa paraguaya", 260, 8.5, 23.0, 15.0, 1),
        ("Poroto negro hervido", 132, 8.9, 23.7, 0.5, 1),
        ("Bori bori (Vorí vorí)", 120, 10.0, 12.0, 4.0, 1),
        ("Torta frita", 380, 5.0, 48.0, 20.0, 1),
        ("Mate cocido con leche", 45, 2.2, 4.5, 2.0, 1),

        # --- BÁSICOS (is_regional = 0) ---
        ("Pechuga de pollo", 120, 23.0, 0.0, 2.5, 0),
        ("Milanesa de pollo al horno", 200, 18.0, 20.0, 6.0, 0),
        ("Milanesa de carne vacuna al horno", 220, 15.0, 22.0, 8.0, 0),
        ("Carne picada especial (magra)", 175, 26.0, 0.0, 7.5, 0),
        ("Carne picada común", 250, 18.0, 0.0, 19.0, 0),
        ("Bife de nalga / cuadril", 160, 28.0, 0.0, 5.0, 0),
        ("Costillita de cerdo magra", 190, 23.0, 0.0, 11.0, 0),
        ("Huevo entero", 143, 12.5, 0.7, 9.5, 0),
        ("Clara de huevo", 52, 11.0, 0.7, 0.2, 0),
        ("Arroz blanco", 360, 7.0, 80.0, 0.6, 0),
        ("Arroz integral", 350, 7.5, 76.0, 2.5, 0),
        ("Fideos secos", 350, 12.0, 70.0, 1.5, 0),
        ("Fideos secos integrales", 340, 13.5, 65.0, 2.5, 0),
        ("Avena tradicional", 389, 16.9, 66.3, 6.9, 0),
        ("Papa hervida", 87, 1.9, 20.0, 0.1, 0),
        ("Batata hervida", 86, 1.6, 20.0, 0.1, 0),
        ("Pan francés", 270, 9.0, 50.0, 3.0, 0),
        ("Pan de molde integral", 245, 9.5, 43.0, 3.5, 0),
        ("Leche descremada", 34, 3.4, 5.0, 0.1, 0),
        ("Leche entera", 61, 3.2, 4.8, 3.3, 0),
        ("Queso cremoso", 300, 14.0, 2.0, 25.0, 0),
        ("Queso muzzarella", 300, 22.0, 2.0, 22.0, 0),
        ("Yogur natural descremado", 45, 4.5, 6.0, 0.5, 0),
        ("Banana", 89, 1.1, 23.0, 0.3, 0),
        ("Manzana", 52, 0.3, 14.0, 0.2, 0),
        ("Naranja", 47, 0.9, 12.0, 0.1, 0),
        ("Tomate", 18, 0.9, 3.9, 0.2, 0),
        ("Zanahoria", 41, 0.9, 9.5, 0.2, 0),
        ("Cebolla", 40, 1.1, 9.3, 0.1, 0),
        ("Lechuga", 15, 1.4, 2.9, 0.2, 0),
        ("Aceite de girasol", 884, 0.0, 0.0, 100.0, 0),
        ("Aceite de oliva", 884, 0.0, 0.0, 100.0, 0),
        ("Manteca", 717, 0.8, 0.1, 81.0, 0),
    ]

    for f in curated_foods:
        c.execute('''
            INSERT INTO foods (name, calories_per_100g, protein_per_100g, carbs_per_100g, fat_per_100g, is_regional)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', f)
    conn.commit()
    conn.close()
    _invalidate_foods_cache()

# --- PROFILE METHODS ---
def get_profiles():
    conn = get_db_connection()
    profiles = conn.execute('SELECT * FROM profile').fetchall()
    conn.close()
    return [dict(p) for p in profiles]

def _load_settings_map():
    db_abs = os.path.abspath(DB_PATH)
    cached = _settings_cache.get(db_abs)
    if cached is not None:
        return cached
    conn = get_db_connection()
    rows = conn.execute('SELECT key, value FROM app_settings').fetchall()
    conn.close()
    mapping = {r['key']: r['value'] for r in rows}
    _settings_cache[db_abs] = mapping
    return mapping

def get_active_profile_id():
    val = _load_settings_map().get("active_profile_id")
    return int(val) if val else None

def set_active_profile_id(profile_id):
    conn = get_db_connection()
    conn.execute('INSERT OR REPLACE INTO app_settings (key, value) VALUES ("active_profile_id", ?)', (str(profile_id),))
    conn.commit()
    conn.close()
    _load_settings_map()["active_profile_id"] = str(profile_id)

def get_setting(key, default=None):
    return _load_settings_map().get(key, default)

def set_setting(key, value):
    conn = get_db_connection()
    conn.execute('INSERT OR REPLACE INTO app_settings (key, value) VALUES (?, ?)', (key, str(value)))
    conn.commit()
    conn.close()
    _load_settings_map()[key] = str(value)

def get_profile(profile_id=None):
    if profile_id is not None:
        conn = get_db_connection()
        profile = conn.execute('SELECT * FROM profile WHERE id = ?', (profile_id,)).fetchone()
        conn.close()
        return dict(profile) if profile else None

    pid = get_active_profile_id()
    if not pid:
        # Fallback to first profile if exists
        profiles = get_profiles()
        if profiles:
            set_active_profile_id(profiles[-1]['id'])
            return profiles[-1]
        return None
    conn = get_db_connection()
    profile = conn.execute('SELECT * FROM profile WHERE id = ?', (pid,)).fetchone()
    conn.close()
    if not profile:
        profiles = get_profiles()
        if profiles:
            set_active_profile_id(profiles[-1]['id'])
            return profiles[-1]
        return None
    return dict(profile)

def save_profile(name, gender, age, weight, height, goal, target_calories=2850, target_prot=155.0, target_carbs=400.0, target_fat=70.0, water_goal=2000, activity_level="Protocolo Oficial (4 Tipos de Día)"):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO profile (name, gender, age, weight, height, goal, target_calories, target_protein, target_carbs, target_fat, water_goal, activity_level)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (name, gender, age, weight, height, goal, target_calories, target_prot, target_carbs, target_fat, water_goal, activity_level))
    conn.commit()
    pid = cursor.lastrowid
    conn.close()
    set_active_profile_id(pid)
    set_setting(f"base_weight_{pid}", str(weight))
    set_setting(f"base_target_cal_{pid}", str(int(round(target_calories))))
    set_setting(f"base_prot_{pid}", str(int(round(target_prot))))
    set_setting(f"base_carbs_{pid}", str(int(round(target_carbs))))
    set_setting(f"base_fat_{pid}", str(int(round(target_fat))))
    set_setting(f"base_water_{pid}", str(int(round(water_goal))))
    set_setting(f"base_goal_{pid}", str(goal))
    set_setting(f"base_activity_{pid}", str(activity_level))
    import analytics
    bmr_base = analytics.calculate_bmr(gender, weight, height, age)
    maint_base = int(round(bmr_base * analytics.ACTIVITY_FACTORS.get(activity_level, 2655.0 / 1906.25)))
    cal_mod_val = abs(int(round(target_calories - maint_base)))
    set_setting(f"base_cal_mod_{pid}", str(cal_mod_val))
    add_weight_log(pid, weight)
    return pid

def update_profile_basic(profile_id, name, gender, age, weight, height, water_goal):
    """Actualiza solo datos personales y peso actual sin alterar calorías ni macronutrientes."""
    conn = get_db_connection()
    conn.execute('''
        UPDATE profile 
        SET name=?, gender=?, age=?, weight=?, height=?, water_goal=?
        WHERE id=?
    ''', (name, gender, age, weight, height, water_goal, profile_id))
    conn.commit()
    conn.close()

def delete_profile(profile_id):
    conn = get_db_connection()
    conn.execute('DELETE FROM profile WHERE id = ?', (profile_id,))
    conn.execute('DELETE FROM diary WHERE profile_id = ?', (profile_id,))
    conn.execute('DELETE FROM water_log WHERE profile_id = ?', (profile_id,))
    conn.execute('DELETE FROM weight_log WHERE profile_id = ?', (profile_id,))
    conn.execute('DELETE FROM activity_log WHERE profile_id = ?', (profile_id,))
    try:
        conn.execute('DELETE FROM day_presets WHERE profile_id = ?', (profile_id,))
    except Exception:
        pass
    profile_keys = [
        f'current_day_type_{profile_id}',
        f'plateau_cut_{profile_id}',
        f'preferred_cardio_{profile_id}',
        f'base_weight_{profile_id}',
        f'base_target_cal_{profile_id}',
        f'base_prot_{profile_id}',
        f'base_carbs_{profile_id}',
        f'base_fat_{profile_id}',
        f'base_water_{profile_id}',
        f'base_goal_{profile_id}',
        f'base_activity_{profile_id}',
        f'base_cal_mod_{profile_id}',
    ]
    placeholders = ','.join('?' for _ in profile_keys)
    conn.execute(
        f'DELETE FROM app_settings WHERE key LIKE ? OR key IN ({placeholders})',
        [f'day_type_{profile_id}_%', *profile_keys],
    )
    conn.commit()
    conn.close()
    _invalidate_settings_cache()
    
    active_pid = get_active_profile_id()
    if active_pid == profile_id:
        profiles = get_profiles()
        if profiles:
            set_active_profile_id(profiles[0]['id'])
        else:
            conn = get_db_connection()
            conn.execute('DELETE FROM app_settings WHERE key = "active_profile_id"')
            conn.commit()
            conn.close()
            _invalidate_settings_cache()

def recalculate_profile_water_goal(profile_id, weights_min=None, walk_min=None, bike_min=None):
    """Recalcula y persiste la meta diaria de agua del perfil según su peso, datos, objetivo y minutos activos."""
    if not profile_id:
        return None
    prof = get_profile(profile_id)
    if not prof:
        return None
    import analytics
    w = float(prof.get('weight') or 70.0)
    g = prof.get('gender') or 'Hombre'
    h = float(prof.get('height') or 170.0)
    a = int(prof.get('age') or 25)
    act_lvl = get_setting(f"base_activity_{profile_id}") or prof.get('activity_level') or analytics.DEFAULT_ACTIVITY_LEVEL
    goal = get_setting(f"base_goal_{profile_id}") or prof.get('goal') or 'Mantener peso'

    mod_raw = get_setting(f"base_cal_mod_{profile_id}")
    if mod_raw is not None:
        cal_mod = int(float(mod_raw))
    else:
        bmr_b = analytics.calculate_bmr(g, w, h, a)
        maint_b = bmr_b * analytics.ACTIVITY_FACTORS.get(act_lvl, 2655.0 / 1906.25)
        tgt_raw = get_setting(f"base_target_cal_{profile_id}")
        tgt_b = float(tgt_raw) if tgt_raw is not None else float(prof.get('target_calories') or maint_b)
        cal_mod = abs(int(round(tgt_b - maint_b)))

    if weights_min is None or walk_min is None or bike_min is None:
        dt = get_current_day_type(profile_id)
        preset = get_day_preset(dt, fallback=False, profile_id=profile_id) if dt else None
        w_m = int(preset.get('weights_min', 0) or 0) if preset else 0
        wk_m = int(preset.get('walk_min', 0) or 0) if preset else 0
        bk_m = int(preset.get('bike_min', 0) or 0) if preset else 0
    else:
        w_m = int(weights_min or 0)
        wk_m = int(walk_min or 0)
        bk_m = int(bike_min or 0)

    new_water = analytics.calculate_water_goal(
        weight_kg=w,
        gender=g,
        height_cm=h,
        age_years=a,
        activity_level=act_lvl,
        goal=goal,
        calorie_modifier=cal_mod,
        weights_min=w_m,
        walk_min=wk_m,
        bike_min=bk_m,
    )
    conn = get_db_connection()
    conn.execute('UPDATE profile SET water_goal = ? WHERE id = ?', (new_water, profile_id))
    conn.commit()
    conn.close()
    if w_m == 0 and wk_m == 0 and bk_m == 0:
        set_setting(f"base_water_{profile_id}", str(new_water))
    return new_water

def recalculate_profile_all_targets(profile_id):
    """
    Recalcula integralmente BMR/mantenimiento base, macronutrientes, todos los Tipos de Día
    (conservando el déficit/superávit propio de cada uno), las metas activas del perfil,
    la hidratación diaria y las actividades del preset de hoy según los datos actuales del perfil.
    """
    if not profile_id:
        return None
    prof = get_profile(profile_id)
    if not prof:
        return None
    import analytics

    w = float(prof.get('weight') or 70.0)
    g = prof.get('gender') or 'Hombre'
    h = float(prof.get('height') or 170.0)
    a = int(prof.get('age') or 25)
    act_lvl = get_setting(f"base_activity_{profile_id}") or prof.get('activity_level') or analytics.DEFAULT_ACTIVITY_LEVEL
    goal = get_setting(f"base_goal_{profile_id}") or prof.get('goal') or 'Mantener peso'

    bmr_b = analytics.calculate_bmr(g, w, h, a)
    base_tdee = bmr_b * analytics.ACTIVITY_FACTORS.get(act_lvl, 2655.0 / 1906.25)

    mod_raw = get_setting(f"base_cal_mod_{profile_id}")
    if mod_raw is not None:
        cal_mod = abs(int(float(mod_raw)))
    else:
        tgt_raw = get_setting(f"base_target_cal_{profile_id}")
        tgt_b = float(tgt_raw) if tgt_raw is not None else float(prof.get('target_calories') or base_tdee)
        cal_mod = abs(int(round(tgt_b - base_tdee)))

    goal_low = str(goal or "").lower()
    if "déficit" in goal_low or "deficit" in goal_low or "perder" in goal_low:
        base_target_cal = max(1000, int(round(base_tdee - cal_mod)))
    elif "superávit" in goal_low or "superavit" in goal_low or "ganar" in goal_low:
        base_target_cal = int(round(base_tdee + cal_mod))
    else:
        base_target_cal = int(round(base_tdee))

    base_macros = analytics.calculate_profile_macros(w, base_target_cal, g, act_lvl, goal)
    set_setting(f"base_weight_{profile_id}", str(w))
    set_setting(f"base_target_cal_{profile_id}", str(base_target_cal))
    set_setting(f"base_prot_{profile_id}", str(base_macros['protein']))
    set_setting(f"base_carbs_{profile_id}", str(base_macros['carbs']))
    set_setting(f"base_fat_{profile_id}", str(base_macros['fat']))

    presets = get_day_presets_list(profile_id)
    if presets:
        conn = get_db_connection()
        for p in presets:
            p_tgt = int(p.get('target_calories') or base_target_cal)
            p_maint = int(p.get('maintenance_tdee') or int(round(base_tdee)))
            preset_offset = p_tgt - p_maint

            w_m = int(p.get('weights_min', 0) or 0)
            wk_m = int(p.get('walk_min', 0) or 0)
            bk_m = int(p.get('bike_min', 0) or 0)
            burned = (
                analytics.calculate_strength_calories(w, w_m)
                + analytics.calculate_walking_calories(w, wk_m)
                + analytics.calculate_bike_calories(w, bk_m)
            )
            new_maint = int(round(base_tdee + burned))
            new_delta = int(round(burned))
            new_tgt_cal = max(1000, new_maint + preset_offset)
            new_macros = analytics.calculate_profile_macros(w, new_tgt_cal, g, act_lvl, goal)

            conn.execute('''
                UPDATE day_presets
                SET target_calories = ?, maintenance_tdee = ?, delta_burned = ?,
                    protein_g = ?, fat_g = ?, carbs_g = ?
                WHERE day_key = ?
            ''', (new_tgt_cal, new_maint, new_delta,
                  new_macros['protein'], new_macros['fat'], new_macros['carbs'],
                  p['day_key']))
        conn.commit()
        conn.close()

        active_dt = get_current_day_type(profile_id)
        if active_dt:
            set_day_type_preset(profile_id, active_dt)
    else:
        conn = get_db_connection()
        conn.execute('''
            UPDATE profile
            SET target_calories=?, target_protein=?, target_carbs=?, target_fat=?
            WHERE id=?
        ''', (base_target_cal, base_macros['protein'], base_macros['carbs'], base_macros['fat'], profile_id))
        conn.commit()
        conn.close()
        recalculate_profile_water_goal(profile_id, weights_min=0, walk_min=0, bike_min=0)

    return get_profile(profile_id)

# --- WEIGHT LOG METHODS ---
def sync_profile_latest_weight(profile_id):
    """Sincroniza el peso actual del perfil con el pesaje más reciente registrado y recalcula todas sus metas."""
    if not profile_id:
        return None
    conn = get_db_connection()
    row = conn.execute(
        'SELECT weight FROM weight_log WHERE profile_id = ? ORDER BY date DESC, id DESC LIMIT 1',
        (profile_id,)
    ).fetchone()
    latest_w = float(row['weight']) if row else None
    if latest_w is not None:
        conn.execute('UPDATE profile SET weight = ? WHERE id = ?', (latest_w, profile_id))
        conn.commit()
    conn.close()
    if latest_w is not None:
        recalculate_profile_all_targets(profile_id)
    return latest_w

def add_weight_log(profile_id, weight, date=None):
    if not date:
        date_str = datetime.date.today().strftime('%Y-%m-%d')
    else:
        date_str = str(date).strip()
    conn = get_db_connection()
    # Si ya existe un pesaje para esta fecha, lo actualizamos; si no, insertamos
    existing = conn.execute('SELECT id FROM weight_log WHERE profile_id = ? AND date = ?', (profile_id, date_str)).fetchone()
    if existing:
        conn.execute('UPDATE weight_log SET weight = ? WHERE id = ?', (float(weight), existing['id']))
    else:
        conn.execute('INSERT INTO weight_log (profile_id, date, weight) VALUES (?, ?, ?)', (profile_id, date_str, float(weight)))
    conn.commit()
    conn.close()
    return sync_profile_latest_weight(profile_id)

def update_weight_log(log_id, weight, date=None):
    """Actualiza el peso y/o fecha de un registro de pesaje existente."""
    conn = get_db_connection()
    row = conn.execute('SELECT profile_id, date FROM weight_log WHERE id = ?', (log_id,)).fetchone()
    if not row:
        conn.close()
        return None
    pid = row['profile_id']
    date_str = str(date).strip() if date else row['date']
    # Si la nueva fecha ya tenía otro pesaje del mismo perfil, reemplazarlo para evitar duplicados diarios
    conn.execute('DELETE FROM weight_log WHERE profile_id = ? AND date = ? AND id != ?', (pid, date_str, log_id))
    conn.execute('UPDATE weight_log SET weight = ?, date = ? WHERE id = ?', (float(weight), date_str, log_id))
    conn.commit()
    conn.close()
    return sync_profile_latest_weight(pid)

def delete_weight_log(log_id):
    """Elimina un registro de pesaje y resincroniza el último peso del perfil."""
    conn = get_db_connection()
    row = conn.execute('SELECT profile_id FROM weight_log WHERE id = ?', (log_id,)).fetchone()
    if not row:
        conn.close()
        return None
    pid = row['profile_id']
    conn.execute('DELETE FROM weight_log WHERE id = ?', (log_id,))
    conn.commit()
    conn.close()
    return sync_profile_latest_weight(pid)

def get_weight_logs():
    pid = get_active_profile_id()
    conn = get_db_connection()
    logs = conn.execute('SELECT id, date, weight FROM weight_log WHERE profile_id = ? ORDER BY date ASC, id ASC', (pid,)).fetchall()
    conn.close()
    return [dict(l) for l in logs]

# --- FOOD METHODS (CON CACHÉ EN MEMORIA PARA BÚSQUEDA <1ms) ---
def _load_all_foods():
    db_abs = os.path.abspath(DB_PATH)
    cached = _foods_cache.get(db_abs)
    if cached is not None:
        return cached
    conn = get_db_connection()
    rows = conn.execute('SELECT * FROM foods').fetchall()
    conn.close()
    items = [dict(r) for r in rows]
    _foods_cache[db_abs] = items
    return items

def search_foods(query="", limit=100, offset=0, filter_type="ALL"):
    items = _load_all_foods()
    clean_query = query.strip().lower() if query else ""

    filtered = []
    for f in items:
        if clean_query and clean_query not in (f.get('name') or '').lower():
            continue
        if filter_type == "REGIONAL" and f.get('is_regional', 0) != 1:
            continue
        elif filter_type == "BASIC" and not (f.get('is_regional', 0) == 0 and f.get('is_recipe', 0) == 0):
            continue
        elif filter_type == "FAVORITES" and f.get('is_favorite', 0) != 1:
            continue
        elif filter_type == "RECIPES" and f.get('is_recipe', 0) != 1:
            continue
        elif filter_type == "INGREDIENTS" and f.get('is_recipe', 0) != 0:
            continue
        filtered.append(f)

    if filter_type == "ALL":
        filtered.sort(key=lambda f: (-(f.get('is_favorite', 0) or 0), (f.get('name') or '').lower()))
    else:
        filtered.sort(key=lambda f: (-(f.get('is_favorite', 0) or 0), -(f.get('is_regional', 0) or 0), (f.get('name') or '').lower()))

    if limit is not None:
        sliced = filtered[offset:offset + limit]
    else:
        sliced = filtered[offset:] if offset else filtered
    return [dict(f) for f in sliced]

def get_food_by_id(food_id):
    if food_id is None:
        return None
    for f in _load_all_foods():
        if f['id'] == food_id:
            return dict(f)
    return None

def add_custom_food(name, cal, prot, carb, fat):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO foods (name, calories_per_100g, protein_per_100g, carbs_per_100g, fat_per_100g, is_regional, is_recipe, is_favorite)
        VALUES (?, ?, ?, ?, ?, 0, 0, 0)
    ''', (name, cal, prot, carb, fat))
    conn.commit()
    food_id = cursor.lastrowid
    conn.close()
    _invalidate_foods_cache()
    return food_id

def get_custom_foods():
    return [dict(f) for f in sorted(
        (x for x in _load_all_foods() if x.get('is_regional', 0) == 0 and x.get('is_recipe', 0) == 0),
        key=lambda x: (x.get('name') or '').lower()
    )]

def update_custom_food(food_id, name, cal, prot, carb, fat):
    conn = get_db_connection()
    conn.execute('''
        UPDATE foods 
        SET name = ?, calories_per_100g = ?, protein_per_100g = ?, carbs_per_100g = ?, fat_per_100g = ?
        WHERE id = ? AND is_regional = 0 AND is_recipe = 0
    ''', (name, cal, prot, carb, fat, food_id))
    conn.commit()
    conn.close()
    _invalidate_foods_cache()

def delete_custom_food(food_id):
    conn = get_db_connection()
    conn.execute('DELETE FROM foods WHERE id = ? AND is_regional = 0 AND is_recipe = 0', (food_id,))
    conn.commit()
    conn.close()
    _invalidate_foods_cache()

def toggle_favorite(food_id, is_favorite):
    conn = get_db_connection()
    conn.execute('UPDATE foods SET is_favorite = ? WHERE id = ?', (is_favorite, food_id))
    conn.commit()
    conn.close()
    _invalidate_foods_cache()

# --- RECIPE METHODS ---
def save_recipe(name, total_cal, total_prot, total_carb, total_fat):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO foods (name, calories_per_100g, protein_per_100g, carbs_per_100g, fat_per_100g, is_recipe)
        VALUES (?, ?, ?, ?, ?, 1)
    ''', (name, total_cal, total_prot, total_carb, total_fat))
    conn.commit()
    recipe_id = cursor.lastrowid
    conn.close()
    _invalidate_foods_cache()
    return recipe_id

def get_recipes():
    return [dict(r) for r in sorted(
        (x for x in _load_all_foods() if x.get('is_recipe', 0) == 1),
        key=lambda x: (x.get('name') or '').lower()
    )]

def delete_recipe(recipe_id):
    conn = get_db_connection()
    conn.execute('DELETE FROM foods WHERE id = ? AND is_recipe = 1', (recipe_id,))
    conn.commit()
    conn.close()
    _invalidate_foods_cache()

# --- DIARY METHODS ---
def get_today_date():
    return datetime.date.today().strftime('%Y-%m-%d')

def add_diary_entry(food_id, food_name, amount_g, cal, prot, carb, fat, meal_type="Snack"):
    pid = get_active_profile_id()
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute('''
        INSERT INTO diary (profile_id, date, food_id, food_name, amount_g, calories, protein, carbs, fat, meal_type)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (pid, get_today_date(), food_id, food_name, amount_g, cal, prot, carb, fat, meal_type))
    conn.commit()
    new_id = cur.lastrowid
    conn.close()
    return new_id

def update_diary_entry(entry_id, amount_g, cal, prot, carb, fat, meal_type="Snack"):
    conn = get_db_connection()
    conn.execute('''
        UPDATE diary 
        SET amount_g = ?, calories = ?, protein = ?, carbs = ?, fat = ?, meal_type = ?
        WHERE id = ?
    ''', (amount_g, cal, prot, carb, fat, meal_type, entry_id))
    conn.commit()
    conn.close()

def get_diary_entries(date_str=None):
    if not date_str:
        date_str = get_today_date()
    pid = get_active_profile_id()
    conn = get_db_connection()
    entries = conn.execute('SELECT * FROM diary WHERE date = ? AND profile_id = ? ORDER BY id DESC', (date_str, pid)).fetchall()
    conn.close()
    return [dict(e) for e in entries]

def delete_diary_entry(entry_id):
    conn = get_db_connection()
    conn.execute('DELETE FROM diary WHERE id = ?', (entry_id,))
    conn.commit()
    conn.close()

# --- WATER METHODS ---
def add_water(amount_ml):
    try:
        amt = int(amount_ml)
        if amt <= 0:
            return
    except (ValueError, TypeError):
        return
    pid = get_active_profile_id()
    date_str = get_today_date()
    conn = get_db_connection()
    conn.execute('''
        INSERT INTO water_log (profile_id, date, amount_ml) VALUES (?, ?, ?)
    ''', (pid, date_str, amt))
    conn.commit()
    conn.close()

def subtract_water(amount_ml):
    try:
        amt = int(amount_ml)
        if amt <= 0:
            return 0
    except (ValueError, TypeError):
        return 0
    current = get_water_today()
    if current <= 0:
        return 0
    deduct = min(amt, int(current))
    pid = get_active_profile_id()
    date_str = get_today_date()
    conn = get_db_connection()
    conn.execute('''
        INSERT INTO water_log (profile_id, date, amount_ml) VALUES (?, ?, ?)
    ''', (pid, date_str, -deduct))
    conn.commit()
    conn.close()
    return deduct

def get_water_for_date(date_str=None):
    if not date_str:
        date_str = get_today_date()
    pid = get_active_profile_id()
    conn = get_db_connection()
    res = conn.execute('SELECT SUM(amount_ml) FROM water_log WHERE date = ? AND profile_id = ?', (date_str, pid)).fetchone()
    conn.close()
    return res[0] if res[0] else 0

def get_water_today():
    return get_water_for_date(get_today_date())

def delete_last_water_entry():
    pid = get_active_profile_id()
    date_str = get_today_date()
    conn = get_db_connection()
    row = conn.execute('SELECT id, amount_ml FROM water_log WHERE profile_id = ? AND date = ? ORDER BY id DESC LIMIT 1', (pid, date_str)).fetchone()
    if row:
        conn.execute('DELETE FROM water_log WHERE id = ?', (row['id'],))
        conn.commit()
        deleted_amount = row['amount_ml']
    else:
        deleted_amount = 0
    conn.close()
    return deleted_amount

# --- ACTIVITY LOG METHODS (GASTO ENERGÉTICO ESPECÍFICO) ---
def add_activity(profile_id, activity_type, activity_name, duration_min, calories_burned, category='manual', date=None):
    if not date:
        date_str = get_today_date()
    else:
        date_str = str(date).strip()
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute('''
        INSERT INTO activity_log (profile_id, date, activity_type, activity_name, duration_min, calories_burned, category)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (profile_id, date_str, activity_type, activity_name, int(duration_min), float(calories_burned), category))
    conn.commit()
    new_id = cur.lastrowid
    conn.close()
    return new_id

def get_activities_for_date(profile_id, date_str):
    conn = get_db_connection()
    rows = conn.execute('''
        SELECT id, profile_id, date, activity_type, activity_name, duration_min, calories_burned, category
        FROM activity_log
        WHERE profile_id = ? AND date = ?
        ORDER BY id ASC
    ''', (profile_id, date_str)).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_activities_today():
    pid = get_active_profile_id()
    return get_activities_for_date(pid, get_today_date())

def delete_activity(activity_id):
    conn = get_db_connection()
    conn.execute('DELETE FROM activity_log WHERE id = ?', (activity_id,))
    conn.commit()
    conn.close()

def clear_preset_activities_for_date(profile_id, date_str):
    conn = get_db_connection()
    conn.execute("DELETE FROM activity_log WHERE profile_id = ? AND date = ? AND category = 'preset'", (profile_id, date_str))
    conn.commit()
    conn.close()

def init_day_presets():
    """Inicializa la tabla day_presets si no existe. No inserta registros por defecto para permitir inicio limpio."""
    db_abs = os.path.abspath(DB_PATH)
    if db_abs in _day_presets_ready_paths:
        return
    conn = get_db_connection()
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS day_presets (
            day_key TEXT PRIMARY KEY,
            profile_id INTEGER DEFAULT 0,
            name TEXT,
            short_name TEXT,
            activities_desc TEXT,
            target_calories INTEGER,
            maintenance_tdee INTEGER,
            delta_burned INTEGER,
            weights_min INTEGER DEFAULT 0,
            walk_min INTEGER DEFAULT 0,
            bike_min INTEGER DEFAULT 0,
            protein_g INTEGER DEFAULT 155,
            fat_g INTEGER DEFAULT 70,
            carbs_g INTEGER DEFAULT 0
        )
    ''')
    try:
        c.execute('ALTER TABLE day_presets ADD COLUMN profile_id INTEGER DEFAULT 0')
    except Exception:
        pass
    try:
        c.execute('CREATE INDEX IF NOT EXISTS idx_day_presets_profile ON day_presets(profile_id)')
    except Exception:
        pass
    legacy_count = c.execute('SELECT COUNT(*) FROM day_presets WHERE profile_id IS NULL OR profile_id = 0').fetchone()[0]
    if legacy_count > 0:
        row_active = c.execute('SELECT value FROM app_settings WHERE key = "active_profile_id"').fetchone()
        target_pid = int(row_active[0]) if row_active and row_active[0] else None
        if target_pid is None:
            row_first = c.execute('SELECT id FROM profile ORDER BY id ASC LIMIT 1').fetchone()
            target_pid = int(row_first[0]) if row_first else None
        if target_pid is not None:
            c.execute('UPDATE day_presets SET profile_id = ? WHERE profile_id IS NULL OR profile_id = 0', (target_pid,))
    conn.commit()
    conn.close()
    _day_presets_ready_paths.add(db_abs)

def get_day_presets_list(profile_id=None):
    """Retorna la lista ordenada de presets guardados en la base de datos para el perfil activo o indicado."""
    init_day_presets()
    pid = profile_id if profile_id is not None else get_active_profile_id()
    if pid is None:
        return []
    conn = get_db_connection()
    rows = conn.execute('SELECT * FROM day_presets WHERE profile_id = ? ORDER BY target_calories DESC', (pid,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_day_presets(profile_id=None):
    """Retorna un diccionario de presets indexado por su day_key."""
    presets_list = get_day_presets_list(profile_id=profile_id)
    presets = {}
    for d in presets_list:
        presets[d['day_key']] = d
    return presets

def get_day_preset(day_key, fallback=True, profile_id=None):
    """Obtiene el preset configurado para un tipo de día."""
    presets = get_day_presets(profile_id=profile_id)
    if not presets:
        return None
    if day_key and day_key in presets:
        return presets[day_key]
    # Búsqueda por short_name o name
    if day_key:
        for p in presets.values():
            if p.get('short_name') == day_key or p.get('name') == day_key:
                return p
    if fallback:
        # Primer preset disponible como fallback
        return next(iter(presets.values()), None)
    return None

def create_day_preset(name, short_name=None, activities_desc="", target_calories=2500,
                      protein_g=155, fat_g=70, carbs_g=None,
                      weights_min=0, walk_min=0, bike_min=0,
                      maintenance_tdee=None, delta_burned=None, profile_id=None):
    """Crea un nuevo tipo de día en la base de datos."""
    init_day_presets()
    import uuid
    import re
    pid = profile_id if profile_id is not None else (get_active_profile_id() or 0)
    clean_name = (name or "Nuevo Día").strip()
    clean_short = (short_name or clean_name).strip()
    slug = re.sub(r'[^a-zA-Z0-9_]+', '_', clean_short.lower()).strip('_')
    day_key = f"{slug}_{uuid.uuid4().hex[:6]}"
    
    t_cal = int(target_calories)
    p_g = int(protein_g) if protein_g is not None else 155
    f_g = int(fat_g) if fat_g is not None else 70
    if carbs_g is not None:
        c_g = int(carbs_g)
    else:
        c_g = max(0, int((t_cal - (p_g * 4 + f_g * 9)) / 4.0))
        
    maint = int(maintenance_tdee) if maintenance_tdee is not None else (t_cal + 500)
    delta = int(delta_burned) if delta_burned is not None else max(0, maint - 2655)
    
    conn = get_db_connection()
    conn.execute('''
        INSERT INTO day_presets (
            day_key, profile_id, name, short_name, activities_desc,
            target_calories, maintenance_tdee, delta_burned,
            weights_min, walk_min, bike_min,
            protein_g, fat_g, carbs_g
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (day_key, pid, clean_name, clean_short, activities_desc or '', t_cal, maint, delta,
          int(weights_min or 0), int(walk_min or 0), int(bike_min or 0), p_g, f_g, c_g))
    conn.commit()
    conn.close()
    return day_key

def update_day_preset_full(day_key, name, short_name, activities_desc, target_calories,
                           protein_g=155, fat_g=70, carbs_g=None,
                           weights_min=0, walk_min=0, bike_min=0,
                           maintenance_tdee=None, delta_burned=None):
    """Actualiza completamente todos los datos de un tipo de día."""
    init_day_presets()
    t_cal = int(target_calories)
    p_g = int(protein_g) if protein_g is not None else 155
    f_g = int(fat_g) if fat_g is not None else 70
    if carbs_g is not None:
        c_g = int(carbs_g)
    else:
        c_g = max(0, int((t_cal - (p_g * 4 + f_g * 9)) / 4.0))
        
    clean_name = (name or "").strip()
    clean_short = (short_name or clean_name).strip()
    maint = int(maintenance_tdee) if maintenance_tdee is not None else (t_cal + 500)
    delta = int(delta_burned) if delta_burned is not None else max(0, maint - 2655)
    
    conn = get_db_connection()
    conn.execute('''
        UPDATE day_presets
        SET name = ?, short_name = ?, activities_desc = ?,
            target_calories = ?, maintenance_tdee = ?, delta_burned = ?,
            weights_min = ?, walk_min = ?, bike_min = ?,
            protein_g = ?, fat_g = ?, carbs_g = ?
        WHERE day_key = ?
    ''', (clean_name, clean_short, activities_desc or '', t_cal, maint, delta,
          int(weights_min or 0), int(walk_min or 0), int(bike_min or 0), p_g, f_g, c_g, day_key))
    conn.commit()
    conn.close()

def delete_day_preset(day_key):
    """Elimina un tipo de día de la base de datos."""
    init_day_presets()
    conn = get_db_connection()
    conn.execute('DELETE FROM day_presets WHERE day_key = ?', (day_key,))
    conn.commit()
    conn.close()

def set_day_type_preset(profile_id, day_type, date_str=None):
    """
    Fuente única de verdad:
    Limpia las actividades generadas por preset de la jornada (preservando las manuales)
    y genera los registros estandarizados en activity_log para el tipo de día elegido.
    Sincroniza calorías, macronutrientes y meta de hidratación en el perfil.
    """
    import analytics
    if not date_str:
        date_str = get_today_date()
        
    prof = get_profile(profile_id)
    weight_kg = float(prof.get('weight') or get_setting(f"base_weight_{profile_id}", "87.5")) if prof else float(get_setting(f"base_weight_{profile_id}", "87.5"))
    
    # Limpiar solo actividades del preset previo del día (preservar registros manuales)
    clear_preset_activities_for_date(profile_id, date_str)
    
    if not day_type or day_type == "NONE":
        set_setting(f"day_type_{profile_id}_{date_str}", "")
        base_cal = get_setting(f"base_target_cal_{profile_id}")
        base_prot = get_setting(f"base_prot_{profile_id}")
        base_carbs = get_setting(f"base_carbs_{profile_id}")
        base_fat = get_setting(f"base_fat_{profile_id}")
        if None not in (base_cal, base_prot, base_carbs, base_fat):
            conn = get_db_connection()
            conn.execute('''
                UPDATE profile 
                SET target_calories=?, target_protein=?, target_carbs=?, target_fat=?
                WHERE id=?
            ''', (int(float(base_cal)), float(base_prot), float(base_carbs), float(base_fat), profile_id))
            conn.commit()
            conn.close()
        recalculate_profile_water_goal(profile_id, weights_min=0, walk_min=0, bike_min=0)
        return
        
    set_setting(f"day_type_{profile_id}_{date_str}", str(day_type))
    
    preset_data = get_day_preset(day_type, profile_id=profile_id)
    if not preset_data:
        return
    
    preset_acts = analytics.get_preset_activities_for_day_type(day_type, weight_kg, preset_override=preset_data)
    conn = get_db_connection()
    for act in preset_acts:
        conn.execute('''
            INSERT INTO activity_log (profile_id, date, activity_type, activity_name, duration_min, calories_burned, category)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (profile_id, date_str, act['activity_type'], act['activity_name'], act['duration_min'], act['calories_burned'], 'preset'))
    
    t_cal = preset_data['target_calories']
    t_prot = preset_data.get('protein_g', 155)
    t_fat = preset_data.get('fat_g', 70)
    t_carb = preset_data.get('carbs_g', max(0, int((t_cal - (t_prot * 4 + t_fat * 9)) / 4.0)))
    
    conn.execute('''
        UPDATE profile 
        SET target_calories=?, target_protein=?, target_carbs=?, target_fat=?
        WHERE id=?
    ''', (t_cal, t_prot, t_carb, t_fat, profile_id))
    
    conn.commit()
    conn.close()

    recalculate_profile_water_goal(
        profile_id,
        weights_min=int(preset_data.get('weights_min', 0) or 0),
        walk_min=int(preset_data.get('walk_min', 0) or 0),
        bike_min=int(preset_data.get('bike_min', 0) or 0),
    )

def get_dashboard_bundle(profile_id=None, date_str=None):
    """Carga en una única conexión los datos necesarios para renderizar Inicio."""
    init_day_presets()
    date_val = date_str or get_today_date()
    conn = get_db_connection()

    if profile_id is None:
        settings_map = _load_settings_map()
        pid_raw = settings_map.get("active_profile_id")
        pid = int(pid_raw) if pid_raw else None
    else:
        pid = profile_id
        settings_map = _load_settings_map()

    profile_row = conn.execute('SELECT * FROM profile WHERE id = ?', (pid,)).fetchone() if pid is not None else None
    if not profile_row:
        fallback_row = conn.execute('SELECT * FROM profile ORDER BY id DESC LIMIT 1').fetchone()
        if not fallback_row:
            conn.close()
            return None
        profile = dict(fallback_row)
        pid = profile['id']
        conn.close()
        set_active_profile_id(pid)
        conn = get_db_connection()
    else:
        profile = dict(profile_row)

    presets_rows = conn.execute('SELECT * FROM day_presets WHERE profile_id = ? ORDER BY target_calories DESC', (pid,)).fetchall()
    diary_rows = conn.execute('SELECT calories, protein, carbs, fat FROM diary WHERE date = ? AND profile_id = ?', (date_val, pid)).fetchall()
    water_row = conn.execute('SELECT SUM(amount_ml) as total FROM water_log WHERE date = ? AND profile_id = ?', (date_val, pid)).fetchone()
    act_rows = conn.execute("SELECT calories_burned, category FROM activity_log WHERE profile_id = ? AND date = ?", (pid, date_val)).fetchall()
    conn.close()

    presets_list = [dict(r) for r in presets_rows]
    water_ml = max(0, int(water_row['total'])) if water_row and water_row['total'] else 0
    manual_extra_kcal = sum(float(a['calories_burned'] or 0) for a in act_rows if a['category'] != 'preset')

    try:
        plateau_cut = int(settings_map.get(f"plateau_cut_{pid}", "0"))
    except Exception:
        plateau_cut = 0

    raw_dt = settings_map.get(f"day_type_{pid}_{date_val}")
    current_day_type = None
    if presets_list:
        preset_keys = {p['day_key'] for p in presets_list}
        if raw_dt and raw_dt in preset_keys:
            current_day_type = raw_dt
        elif raw_dt:
            for p in presets_list:
                if p.get('short_name') == raw_dt or p.get('name') == raw_dt:
                    current_day_type = p['day_key']
                    break
        if current_day_type is None:
            current_day_type = presets_list[0]['day_key']

    return {
        'profile': profile,
        'presets_list': presets_list,
        'current_day_type': current_day_type,
        'plateau_cut': plateau_cut,
        'total_cal': sum(float(e['calories'] or 0) for e in diary_rows),
        'total_prot': sum(float(e['protein'] or 0) for e in diary_rows),
        'total_carb': sum(float(e['carbs'] or 0) for e in diary_rows),
        'total_fat': sum(float(e['fat'] or 0) for e in diary_rows),
        'water_ml': water_ml,
        'manual_extra_kcal': manual_extra_kcal,
    }

def get_current_day_type(profile_id=None, date_str=None):
    if profile_id is None:
        profile_id = get_active_profile_id()
    if date_str is None:
        date_str = get_today_date()
    val = get_setting(f"day_type_{profile_id}_{date_str}")
    presets = get_day_presets(profile_id=profile_id)
    if not presets:
        return None
    if val and val in presets:
        return val
    if val:
        for k, p in presets.items():
            if p.get('short_name') == val or p.get('name') == val:
                return k
    return next(iter(presets.keys()), None)

# --- HISTORY METHODS ---
def get_historical_summary():
    pid = get_active_profile_id()
    conn = get_db_connection()
    
    diary = conn.execute('SELECT date, SUM(calories) as cal, SUM(protein) as prot, SUM(carbs) as carb, SUM(fat) as fat FROM diary WHERE profile_id = ? GROUP BY date', (pid,)).fetchall()
    water = conn.execute('SELECT date, SUM(amount_ml) as water FROM water_log WHERE profile_id = ? GROUP BY date', (pid,)).fetchall()
    burned = conn.execute('SELECT date, SUM(calories_burned) as burned FROM activity_log WHERE profile_id = ? GROUP BY date', (pid,)).fetchall()
    
    conn.close()
    
    summary = {}
    for d in diary:
        summary[d['date']] = {
            'date': d['date'],
            'calories': d['cal'] or 0.0,
            'protein': d['prot'] or 0.0,
            'carbs': d['carb'] or 0.0,
            'fat': d['fat'] or 0.0,
            'water': 0,
            'burned': 0.0
        }
    for w in water:
        if w['date'] not in summary:
            summary[w['date']] = {
                'date': w['date'],
                'calories': 0.0, 'protein': 0.0, 'carbs': 0.0, 'fat': 0.0,
                'water': w['water'] or 0,
                'burned': 0.0
            }
        else:
            summary[w['date']]['water'] = w['water'] or 0
            
    for b in burned:
        if b['date'] not in summary:
            summary[b['date']] = {
                'date': b['date'],
                'calories': 0, 'protein': 0, 'carbs': 0, 'fat': 0,
                'water': 0,
                'burned': b['burned'] or 0.0
            }
        else:
            summary[b['date']]['burned'] = b['burned'] or 0.0
            
    result = list(summary.values())
    result.sort(key=lambda x: x['date'], reverse=True)
    return result

def delete_historical_day(date_str):
    pid = get_active_profile_id()
    conn = get_db_connection()
    conn.execute('DELETE FROM diary WHERE profile_id = ? AND date = ?', (pid, date_str))
    conn.execute('DELETE FROM water_log WHERE profile_id = ? AND date = ?', (pid, date_str))
    conn.execute('DELETE FROM activity_log WHERE profile_id = ? AND date = ?', (pid, date_str))
    conn.commit()
    conn.close()

if __name__ == '__main__':
    init_db()
    print("Database initialized successfully.")
