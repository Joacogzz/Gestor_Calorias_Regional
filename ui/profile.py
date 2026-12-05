"""
profile.py
Módulo de visualización y configuración del perfil del usuario,
sincronizado con la matriz del Protocolo Nutricional Oficial (Guia_Nutricion-1.pdf y Plan_Nutricional.pdf),
pesaje diario en ayunas y motor analítico de detección de meseta (14 días).
"""

import datetime
import flet as ft
import database as db
import analytics
from ui import theme

def get_profile_view(page: ft.Page, on_save_callback, on_create_profile=None):
    profiles = db.get_profiles()
    active_profile = db.get_profile()
    pid = active_profile['id'] if active_profile else None
    
    # -------------------------------------------------------------
    # 1. SELECTOR DE PERFILES
    # -------------------------------------------------------------
    profile_options = [ft.dropdown.Option(key=str(p['id']), text=p['name']) for p in profiles]
    
    def on_profile_change(e):
        if profile_dropdown.value == "NEW":
            if on_create_profile:
                on_create_profile()
            return
        db.set_active_profile_id(int(profile_dropdown.value))
        if on_save_callback:
            on_save_callback()
        page.update()

    profile_dropdown = ft.Dropdown(
        options=[ft.dropdown.Option(key="NEW", text="+ Crear Nuevo Perfil")] + profile_options,
        value=str(pid) if pid else "NEW",
        expand=True,
        **theme.get_dropdown_style("Perfil Activo")
    )
    profile_dropdown.on_change = on_profile_change
    
    # -------------------------------------------------------------
    # 2. METAS OFICIALES Y CÁLCULO ACTIVO
    # -------------------------------------------------------------
    active_dt = db.get_current_day_type(pid) if pid else None
    
    try:
        plateau_cut = int(db.get_setting(f"plateau_cut_{pid}", "0")) if pid else 0
    except Exception:
        plateau_cut = 0

    presets_cfg = db.get_day_presets(pid) if (pid and hasattr(db, 'get_day_presets')) else {}
    if active_dt and active_dt in presets_cfg:
        active_matrix = presets_cfg[active_dt]
    elif presets_cfg:
        active_matrix = next(iter(presets_cfg.values()))
        active_dt = active_matrix['day_key']
    else:
        active_matrix = {
            'day_key': 'NONE',
            'name': 'Sin Tipo de Día',
            'short_name': 'Sin Tipo',
            'activities_desc': 'Crea un tipo de día para configurar metas',
            'target_calories': active_profile.get('target_calories', 2000) if active_profile else 2000,
            'protein_g': active_profile.get('target_protein', 150) if active_profile else 150,
            'fat_g': active_profile.get('target_fat', 60) if active_profile else 60,
            'carbs_g': active_profile.get('target_carbs', 200) if active_profile else 200,
        }
        
    saved_goal = (db.get_setting(f"base_goal_{pid}") if pid else None) or (active_profile.get('goal', 'Mantener peso') if active_profile else 'Mantener peso')
    saved_activity_level = (db.get_setting(f"base_activity_{pid}") if pid else None) or (active_profile.get('activity_level', analytics.DEFAULT_ACTIVITY_LEVEL) if active_profile else analytics.DEFAULT_ACTIVITY_LEVEL)
    saved_cal_mod = 0
    if active_profile:
        base_w_raw = db.get_setting(f"base_weight_{pid}") if pid else None
        base_w_ref = float(base_w_raw) if base_w_raw is not None else float(active_profile.get('weight', 70.0))
        init_bmr = analytics.calculate_bmr(
            active_profile.get('gender', 'Hombre'),
            base_w_ref,
            float(active_profile.get('height', 170.0)),
            int(active_profile.get('age', 25))
        )
        init_tdee = init_bmr * analytics.ACTIVITY_FACTORS.get(saved_activity_level, 2655.0 / 1906.25)
        base_tgt_raw = db.get_setting(f"base_target_cal_{pid}") if pid else None
        init_tgt = int(float(base_tgt_raw)) if base_tgt_raw is not None else int(active_profile.get('target_calories', int(init_tdee)))
        g_low = saved_goal.lower()
        if "déficit" in g_low or "deficit" in g_low or "perder" in g_low:
            saved_cal_mod = max(0, int(round(init_tdee - init_tgt)))
        elif "superávit" in g_low or "superavit" in g_low or "ganar" in g_low:
            saved_cal_mod = max(0, int(round(init_tgt - init_tdee)))

    base_target = max(1000, int(active_matrix.get('target_calories', 2000) - plateau_cut)) if plateau_cut > 0 else int(active_matrix.get('target_calories', 2000))
    p_prot = active_matrix.get('protein_g', 150)
    p_fat = active_matrix.get('fat_g', 60)
    if plateau_cut > 0:
        p_carbs = max(0, int(round((base_target - (p_prot * 4 + p_fat * 9)) / 4.0)))
    else:
        p_carbs = active_matrix.get('carbs_g', max(0, int(round((base_target - (p_prot * 4 + p_fat * 9)) / 4.0))))

    # Referencias de Macros de la meta activa hoy
    macro_cal = ft.Text(f"{theme.fmt_int(base_target)} kcal", size=15, weight=ft.FontWeight.W_800, color=theme.PRIMARY_LIGHT)
    macro_prot = ft.Text(f"{theme.fmt_int(p_prot)}g", size=15, weight=ft.FontWeight.W_800, color=theme.COLOR_PROTEIN_LIGHT)
    macro_carbs = ft.Text(f"{theme.fmt_int(p_carbs)}g", size=15, weight=ft.FontWeight.W_800, color=theme.COLOR_CARBS_LIGHT)
    macro_fat = ft.Text(f"{theme.fmt_int(p_fat)}g", size=15, weight=ft.FontWeight.W_800, color=theme.COLOR_FAT_LIGHT)

    def auto_recalculate(e=None):
        try:
            fallback_w = float(active_profile.get('weight', 87.5)) if active_profile else 87.5
            fallback_h = float(active_profile.get('height', 181.0)) if active_profile else 181.0
            fallback_a = int(active_profile.get('age', 21)) if active_profile else 21
            fallback_g = active_profile.get('gender', 'Hombre') if active_profile else 'Hombre'
            fallback_water = int(active_profile.get('water_goal', 3562)) if active_profile else 3562

            w = theme.parse_float(weight_input.value) if weight_input.value and weight_input.value.strip() else fallback_w
            h = theme.parse_float(height_input.value) if height_input.value and height_input.value.strip() else fallback_h
            a = theme.parse_int(age_input.value) if age_input.value and age_input.value.strip() else fallback_a
            g = gender_dropdown.value or fallback_g
            water_g = theme.parse_int(water_input.value) if water_input.value and water_input.value.strip() else fallback_water

            if profile_dropdown.value != "NEW" and pid:
                if not (10 <= a <= 120 and 25 <= w <= 300 and 100 <= h <= 250 and water_g >= 500):
                    page.update()
                    return

                ctrl = getattr(e, "control", None) if e is not None else None
                is_manual_water = (ctrl == water_input)
                is_name_only = (ctrl == name_input)

                db.update_profile_basic(
                    pid,
                    name_input.value,
                    g,
                    a,
                    w,
                    h,
                    water_g,
                )
                if active_profile is not None:
                    active_profile['name'] = name_input.value
                    active_profile['gender'] = g
                    active_profile['age'] = a
                    active_profile['weight'] = w
                    active_profile['height'] = h
                    active_profile['water_goal'] = water_g

                if not is_manual_water and not is_name_only:
                    synced_p = db.recalculate_profile_all_targets(pid)
                    if synced_p:
                        water_g = int(synced_p.get('water_goal') or water_g)
                        water_input.value = theme.fmt_int(water_g)
                        if active_profile is not None:
                            active_profile.update(synced_p)
                    render_matrix_cards()
                    refresh_active_macro_display()

            page.update()
        except ValueError:
            page.update()

    # -------------------------------------------------------------
    # 3. CAMPOS DEL FORMULARIO DE PERFIL
    # -------------------------------------------------------------
    name_input = ft.TextField(
        **theme.get_input_style("Nombre o Alias", ft.Icons.PERSON_ROUNDED), 
        value=active_profile['name'] if active_profile else "", 
        on_change=auto_recalculate
    )
    
    gender_dropdown = ft.Dropdown(
        options=[ft.dropdown.Option("Hombre"), ft.dropdown.Option("Mujer")],
        value=active_profile['gender'] if active_profile else "Hombre",
        expand=True,
        **theme.get_dropdown_style("Sexo Biológico")
    )
    gender_dropdown.on_change = auto_recalculate
    
    age_input = ft.TextField(
        **theme.get_input_style("Edad", ft.Icons.CALENDAR_TODAY_ROUNDED), 
        value=str(active_profile['age']) if active_profile else "21", 
        keyboard_type=ft.KeyboardType.NUMBER, 
        on_change=auto_recalculate,
        expand=True
    )
    weight_input = ft.TextField(
        **theme.get_input_style("Peso (kg)", ft.Icons.SCALE_ROUNDED), 
        value=theme.fmt_dec(active_profile['weight'], 1, strip_zeros=True) if active_profile else "87,5", 
        keyboard_type=ft.KeyboardType.NUMBER, 
        on_change=auto_recalculate,
        expand=True
    )
    height_input = ft.TextField(
        **theme.get_input_style("Altura (cm)", ft.Icons.HEIGHT_ROUNDED), 
        value=theme.fmt_dec(active_profile['height'], 1, strip_zeros=True) if active_profile else "181", 
        keyboard_type=ft.KeyboardType.NUMBER, 
        on_change=auto_recalculate,
        expand=True
    )
    
    water_input = ft.TextField(
        **theme.get_input_style("Meta de Agua Diaria (ml)", ft.Icons.WATER_DROP_ROUNDED),
        value=theme.fmt_int(active_profile.get('water_goal', 3562)) if active_profile else "3.562",
        keyboard_type=ft.KeyboardType.NUMBER,
        on_change=auto_recalculate
    )

    def delete_profile_click(e):
        if not active_profile:
            return
        prof_name = active_profile.get('name', 'este perfil')

        def close_del_prof(ev=None):
            if hasattr(page, "close"):
                page.close(dlg_del_prof)
            else:
                dlg_del_prof.open = False
                if dlg_del_prof in page.overlay:
                    page.overlay.remove(dlg_del_prof)
                page.update()

        def do_del_prof(ev=None):
            close_del_prof()
            db.delete_profile(active_profile['id'])
            page.snack_bar = theme.create_snackbar(ft.Text("Perfil eliminado."), bgcolor=theme.SURFACE_CARD)
            page.snack_bar.open = True
            page.update()
            if on_save_callback:
                on_save_callback()

        dlg_del_prof = ft.AlertDialog(
            modal=False,
            inset_padding=ft.Padding(left=16, top=20, right=16, bottom=20),
            content_padding=ft.Padding(left=18, top=14, right=18, bottom=10),
            actions_padding=ft.Padding(left=18, top=4, right=18, bottom=14),
            actions_alignment=ft.MainAxisAlignment.END,
            title=ft.Row([
                ft.Icon(ft.Icons.DELETE_ROUNDED, color=theme.DANGER_LIGHT, size=18),
                ft.Text("Eliminar Perfil", size=15, weight=ft.FontWeight.W_700, color=theme.TEXT_PRIMARY)
            ], spacing=6),
            content=ft.Text(
                f"¿Estás seguro de que deseas eliminar permanentemente el perfil '{prof_name}' y todos sus registros?",
                size=12,
                color=theme.TEXT_SECONDARY
            ),
            actions=[
                ft.TextButton("Cancelar", on_click=close_del_prof, style=ft.ButtonStyle(color=theme.TEXT_SECONDARY)),
                ft.ElevatedButton(
                    "Eliminar",
                    icon=ft.Icons.DELETE_ROUNDED,
                    on_click=do_del_prof,
                    style=ft.ButtonStyle(
                        bgcolor=theme.DANGER,
                        color="#FFFFFF",
                        shape=ft.RoundedRectangleBorder(radius=8),
                        padding=ft.Padding(left=14, top=8, right=14, bottom=8)
                    )
                )
            ],
            bgcolor=theme.SURFACE_CARD,
            shape=ft.RoundedRectangleBorder(radius=14)
        )
        if hasattr(page, "open"):
            page.open(dlg_del_prof)
        else:
            if dlg_del_prof not in page.overlay:
                page.overlay.append(dlg_del_prof)
            dlg_del_prof.open = True
            page.update()

    delete_btn = ft.IconButton(
        ft.Icons.DELETE_OUTLINE_ROUNDED, 
        icon_color=theme.DANGER_LIGHT, 
        tooltip="Eliminar perfil actual",
        on_click=delete_profile_click
    ) if active_profile else ft.Container()
    
    profile_row = ft.Row([profile_dropdown, delete_btn], spacing=6)

    # -------------------------------------------------------------
    # 4. RESUMEN DE METAS ACTIVAS HOY
    # -------------------------------------------------------------
    active_meta_title = ft.Text(f"Meta Activa: {active_matrix.get('short_name') or active_matrix.get('name', 'Personalizada')}", size=12, weight=ft.FontWeight.W_700, color=theme.TEXT_PRIMARY)
    macro_info = ft.Container(
        content=ft.Column([
            ft.Row([
                ft.Icon(ft.Icons.SYNC_ALT_ROUNDED, size=14, color=theme.PRIMARY_LIGHT),
                active_meta_title,
            ], spacing=6),
            ft.Container(height=2),
            ft.Row([
                ft.Column([
                    ft.Text("Calorías", color=theme.TEXT_SECONDARY, size=10.5), 
                    macro_cal
                ], spacing=1),
                ft.Column([
                    ft.Text("Proteínas", color=theme.TEXT_SECONDARY, size=10.5), 
                    macro_prot
                ], spacing=1),
                ft.Column([
                    ft.Text("Carbos", color=theme.TEXT_SECONDARY, size=10.5), 
                    macro_carbs
                ], spacing=1),
                ft.Column([
                    ft.Text("Grasas", color=theme.TEXT_SECONDARY, size=10.5), 
                    macro_fat
                ], spacing=1),
            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
        ], spacing=6),
        padding=12,
        bgcolor=theme.SURFACE_VARIANT,
        border_radius=12,
        border=ft.border.all(1, theme.SURFACE_BORDER_ACTIVE if active_profile else theme.SURFACE_BORDER),
        visible=(profile_dropdown.value != "NEW")
    )

    card_content = ft.Column([
        profile_row,
        macro_info,
        name_input,
        ft.Row([gender_dropdown, age_input], spacing=10),
        ft.Row([weight_input, height_input], spacing=10),
        water_input,
    ], spacing=10)

    # -------------------------------------------------------------
    # 5. MATRIZ DE TIPOS DE DÍA (SISTEMA CRUD COMPLETO)
    # -------------------------------------------------------------
    matrix_column = ft.Column(spacing=6)
    days_counter_text = ft.Text("0 tipos configurados", size=10.5, color=theme.TEXT_MUTED)

    def refresh_active_macro_display():
        """Sincroniza el banner de meta activa de la cabecera y la meta de agua."""
        nonlocal active_dt
        curr_dt = db.get_current_day_type(pid) if pid else None
        active_dt = curr_dt
        p_dict = db.get_day_presets(pid) if pid else {}
        if curr_dt and curr_dt in p_dict:
            info = p_dict[curr_dt]
        elif p_dict:
            info = next(iter(p_dict.values()))
            active_dt = info['day_key']
        else:
            info = None
            active_dt = None

        if info is not None:
            cut = int(db.get_setting(f"plateau_cut_{pid}", "0")) if pid else 0
            target_cal = max(1000, int(info.get('target_calories', 2000) - cut)) if cut > 0 else int(info.get('target_calories', 2000))
            t_p = info.get('protein_g', 150)
            t_f = info.get('fat_g', 60)
            if cut > 0:
                t_c = max(0, int(round((target_cal - (t_p * 4 + t_f * 9)) / 4.0)))
            else:
                t_c = info.get('carbs_g', max(0, int(round((target_cal - (t_p * 4 + t_f * 9)) / 4.0))))
            macro_cal.value = f"{theme.fmt_int(target_cal)} kcal"
            macro_prot.value = f"{theme.fmt_int(t_p)}g"
            macro_carbs.value = f"{theme.fmt_int(t_c)}g"
            macro_fat.value = f"{theme.fmt_int(t_f)}g"
            active_meta_title.value = f"Meta Activa: {info.get('short_name') or info.get('name', 'Personalizada')}"
        else:
            active_meta_title.value = "Meta Activa: Base del Perfil"
            updated_prof = db.get_profile(pid) if pid else active_profile
            if updated_prof:
                cut = int(db.get_setting(f"plateau_cut_{pid}", "0")) if pid else 0
                target_cal = max(1000, int(updated_prof.get('target_calories', 2000) - cut)) if cut > 0 else int(updated_prof.get('target_calories', 2000))
                t_p = updated_prof.get('target_protein', 150)
                t_f = updated_prof.get('target_fat', 60)
                if cut > 0:
                    t_c = max(0, int(round((target_cal - (t_p * 4 + t_f * 9)) / 4.0)))
                else:
                    t_c = updated_prof.get('target_carbs', max(0, int(round((target_cal - (t_p * 4 + t_f * 9)) / 4.0))))
                macro_cal.value = f"{theme.fmt_int(target_cal)} kcal"
                macro_prot.value = f"{theme.fmt_int(t_p)}g"
                macro_carbs.value = f"{theme.fmt_int(t_c)}g"
                macro_fat.value = f"{theme.fmt_int(t_f)}g"
        prof_w_sync = db.get_profile(pid) if pid else None
        if prof_w_sync and prof_w_sync.get('water_goal'):
            water_input.value = theme.fmt_int(prof_w_sync['water_goal'])
            if active_profile is not None:
                active_profile['water_goal'] = prof_w_sync['water_goal']

    # Diálogo de confirmación para eliminar un tipo de día
    def confirm_delete_dialog(preset):
        def close_delete(e=None):
            if hasattr(page, "close"):
                page.close(dlg_del)
            else:
                dlg_del.open = False
                page.update()

        def do_delete(e=None):
            day_key = preset['day_key']
            curr_active = db.get_current_day_type(pid) if pid else None
            db.delete_day_preset(day_key)
            
            # Si era el día activo, reasignar o limpiar
            if pid and curr_active == day_key:
                remaining = db.get_day_presets_list(pid)
                if remaining:
                    db.set_day_type_preset(pid, remaining[0]['day_key'])
                else:
                    db.set_day_type_preset(pid, "NONE")
            
            close_delete()
            render_matrix_cards()
            refresh_active_macro_display()
            page.snack_bar = theme.create_snackbar(
                content=ft.Text(f"Tipo de día '{preset.get('short_name') or preset.get('name')}' eliminado.", size=12, color=theme.TEXT_PRIMARY),
                bgcolor=theme.SURFACE_CARD,
                duration=2000
            )
            page.snack_bar.open = True
            page.update()

        dlg_del = ft.AlertDialog(
            modal=False,
            inset_padding=ft.Padding(left=16, top=20, right=16, bottom=20),
            content_padding=ft.Padding(left=18, top=14, right=18, bottom=10),
            actions_padding=ft.Padding(left=18, top=4, right=18, bottom=14),
            actions_alignment=ft.MainAxisAlignment.END,
            title=ft.Row([
                ft.Icon(ft.Icons.DELETE_ROUNDED, color=theme.DANGER_LIGHT, size=18),
                ft.Text("Eliminar Tipo de Día", size=15, weight=ft.FontWeight.W_700, color=theme.TEXT_PRIMARY)
            ], spacing=6),
            content=ft.Text(
                f"¿Estás seguro de que deseas eliminar permanentemente '{preset.get('name')}'?",
                size=12,
                color=theme.TEXT_SECONDARY
            ),
            actions=[
                ft.TextButton("Cancelar", on_click=close_delete, style=ft.ButtonStyle(color=theme.TEXT_SECONDARY)),
                ft.ElevatedButton(
                    "Eliminar",
                    icon=ft.Icons.DELETE_ROUNDED,
                    on_click=do_delete,
                    style=ft.ButtonStyle(
                        bgcolor=theme.DANGER,
                        color="#FFFFFF",
                        shape=ft.RoundedRectangleBorder(radius=8),
                        padding=ft.Padding(left=14, top=8, right=14, bottom=8)
                    )
                )
            ],
            bgcolor=theme.SURFACE_CARD,
            shape=ft.RoundedRectangleBorder(radius=14)
        )
        if hasattr(page, "open"):
            page.open(dlg_del)
        else:
            if dlg_del not in page.overlay:
                page.overlay.append(dlg_del)
            dlg_del.open = True
            page.update()

    # Diálogo de Crear / Editar Tipo de Día
    def open_day_dialog(preset=None):
        is_edit = (preset is not None)
        dialog_title = "Editar Tipo de Día" if is_edit else "Nuevo Tipo de Día"

        def build_field(label_text, val="", suffix=None, is_num=False, hint="", expand=True):
            tf = ft.TextField(
                value=str(val) if val is not None else "",
                hint_text=hint,
                keyboard_type=ft.KeyboardType.NUMBER if is_num else ft.KeyboardType.TEXT,
                dense=True,
                border_radius=8,
                filled=True,
                fill_color="#161B26",
                border_color="#334155",
                focused_border_color=theme.PRIMARY,
                color=theme.TEXT_PRIMARY,
                text_size=12,
                content_padding=ft.Padding(left=10, top=8, right=10, bottom=8),
                suffix_text=suffix,
                suffix_style=ft.TextStyle(size=10, color=theme.TEXT_MUTED),
            )
            col = ft.Column([
                ft.Text(label_text, size=10.5, color=theme.TEXT_SECONDARY, weight=ft.FontWeight.W_600),
                tf
            ], spacing=3, expand=expand)
            return tf, col

        def section_header(title):
            return ft.Row([
                ft.Text(title, size=11, weight=ft.FontWeight.W_700, color=theme.PRIMARY_LIGHT),
                ft.Container(expand=True, height=1, bgcolor="#334155")
            ], spacing=8)

        try:
            w_cur = theme.parse_float(weight_input.value) if weight_input.value and weight_input.value.strip() else float(active_profile.get('weight', 87.5) if active_profile else 87.5)
        except Exception:
            w_cur = 87.5
        try:
            h_cur = theme.parse_float(height_input.value) if height_input.value and height_input.value.strip() else float(active_profile.get('height', 170.0) if active_profile else 170.0)
        except Exception:
            h_cur = 170.0
        try:
            a_cur = theme.parse_int(age_input.value) if age_input.value and age_input.value.strip() else int(active_profile.get('age', 25) if active_profile else 25)
        except Exception:
            a_cur = 25
        g_cur = gender_dropdown.value or (active_profile.get('gender', 'Hombre') if active_profile else 'Hombre')

        bmr_cur = analytics.calculate_bmr(g_cur, w_cur, h_cur, a_cur)
        base_rest_tdee = int(round(bmr_cur * analytics.ACTIVITY_FACTORS.get(saved_activity_level, 2655.0 / 1906.25)))

        goal_low = saved_goal.lower()
        if "déficit" in goal_low or "deficit" in goal_low or "perder" in goal_low:
            goal_offset = -(saved_cal_mod if saved_cal_mod > 0 else 500)
        elif "superávit" in goal_low or "superavit" in goal_low or "ganar" in goal_low:
            goal_offset = saved_cal_mod if saved_cal_mod > 0 else 300
        else:
            goal_offset = 0

        if is_edit:
            init_pes = int(preset.get('weights_min', 0) or 0)
            init_cam = int(preset.get('walk_min', 0) or 0)
            init_bic = int(preset.get('bike_min', 0) or 0)
            init_burned = (
                analytics.calculate_strength_calories(w_cur, init_pes)
                + analytics.calculate_walking_calories(w_cur, init_cam)
                + analytics.calculate_bike_calories(w_cur, init_bic)
            )
            default_maint = int(preset.get('maintenance_tdee', base_rest_tdee))
            default_cal = int(preset.get('target_calories', max(1000, default_maint + goal_offset)))
            dialog_base_tdee = max(1000, default_maint - int(round(init_burned)))
            dialog_cal_offset = default_cal - default_maint
            default_macros = {
                'protein': preset.get('protein_g', 155),
                'fat': preset.get('fat_g', 70),
                'carbs': preset.get('carbs_g', 0),
            }
        else:
            dialog_cal_offset = goal_offset
            base_cal_s = db.get_setting(f"base_target_cal_{pid}") if pid else None
            base_prot_s = db.get_setting(f"base_prot_{pid}") if pid else None
            base_fat_s = db.get_setting(f"base_fat_{pid}") if pid else None
            base_carbs_s = db.get_setting(f"base_carbs_{pid}") if pid else None
            if base_cal_s is not None:
                default_cal = max(1000, int(float(base_cal_s)))
                dialog_base_tdee = max(1000, default_cal - dialog_cal_offset)
                default_maint = dialog_base_tdee
                if None not in (base_prot_s, base_fat_s, base_carbs_s):
                    default_macros = {
                        'protein': int(float(base_prot_s)),
                        'fat': int(float(base_fat_s)),
                        'carbs': int(float(base_carbs_s)),
                    }
                else:
                    default_macros = analytics.calculate_profile_macros(
                        w_cur, default_cal, g_cur, saved_activity_level, saved_goal
                    )
            else:
                dialog_base_tdee = base_rest_tdee
                default_maint = dialog_base_tdee
                default_cal = max(1000, default_maint + dialog_cal_offset)
                default_macros = analytics.calculate_profile_macros(
                    w_cur, default_cal, g_cur, saved_activity_level, saved_goal
                )

        name_tf, name_col = build_field("Nombre del Día", preset.get('name', '') if preset else "", hint="Ej: Día Completo (Pesas + Bici)", expand=False)
        short_tf, short_col = build_field("Etiqueta Corta", preset.get('short_name', '') if preset else "", hint="Ej: Día Completo", expand=False)
        desc_tf, desc_col = build_field("Descripción de Actividades", preset.get('activities_desc', '') if preset else "", hint="Ej: Pesas + Caminata + Bici 20'", expand=False)

        cal_tf, cal_col = build_field("Meta Diaria", theme.fmt_int(default_cal), suffix="kcal", is_num=True)
        maint_tf, maint_col = build_field("Mantenimiento", theme.fmt_int(default_maint), suffix="kcal", is_num=True)

        prot_tf, prot_col = build_field("Proteínas", theme.fmt_int(default_macros['protein']), suffix="g", is_num=True)
        fat_tf, fat_col = build_field("Grasas", theme.fmt_int(default_macros['fat']), suffix="g", is_num=True)
        carb_tf, carb_col = build_field("Carbos", theme.fmt_int(default_macros['carbs']), suffix="g", is_num=True)

        pes_tf, pes_col = build_field("Pesas", preset.get('weights_min', 0) if preset else 0, suffix="min", is_num=True)
        cam_tf, cam_col = build_field("Caminata", preset.get('walk_min', 0) if preset else 0, suffix="min", is_num=True)
        bic_tf, bic_col = build_field("Bici", preset.get('bike_min', 0) if preset else 0, suffix="min", is_num=True)

        def auto_calc_carbs(e=None):
            try:
                kcal = theme.parse_int(cal_tf.value, 0)
                p = theme.parse_int(prot_tf.value, 0)
                f = theme.parse_int(fat_tf.value, 0)
                rem_cals = kcal - (p * 4 + f * 9)
                c = max(0, int(round(rem_cals / 4.0)))
                carb_tf.value = theme.fmt_int(c)
                if not maint_tf.value or theme.parse_int(maint_tf.value, 0) == 0:
                    maint_tf.value = theme.fmt_int(max(1000, kcal - dialog_cal_offset))
                page.update()
            except Exception:
                pass

        def on_activity_min_change(e=None):
            try:
                pes_m = max(0, theme.parse_int(pes_tf.value, 0))
                cam_m = max(0, theme.parse_int(cam_tf.value, 0))
                bic_m = max(0, theme.parse_int(bic_tf.value, 0))
                burned = (
                    analytics.calculate_strength_calories(w_cur, pes_m)
                    + analytics.calculate_walking_calories(w_cur, cam_m)
                    + analytics.calculate_bike_calories(w_cur, bic_m)
                )
                new_maint = int(round(dialog_base_tdee + burned))
                new_cal = max(1000, new_maint + dialog_cal_offset)
                maint_tf.value = theme.fmt_int(new_maint)
                cal_tf.value = theme.fmt_int(new_cal)
                auto_calc_carbs()
            except Exception:
                pass

        pes_tf.on_change = on_activity_min_change
        cam_tf.on_change = on_activity_min_change
        bic_tf.on_change = on_activity_min_change
        cal_tf.on_change = auto_calc_carbs
        prot_tf.on_change = auto_calc_carbs
        fat_tf.on_change = auto_calc_carbs

        def close_dialog(e=None):
            if hasattr(page, "close"):
                page.close(dlg_form)
            else:
                dlg_form.open = False
                page.update()

        def save_day_preset(e=None):
            try:
                name_val = name_tf.value.strip()
                if not name_val:
                    page.snack_bar = theme.create_snackbar(
                        content=ft.Text("Por favor, ingresa el nombre del día.", size=12, color=theme.DANGER_LIGHT),
                        bgcolor=theme.SURFACE_CARD,
                        duration=2000
                    )
                    page.snack_bar.open = True
                    page.update()
                    return

                short_val = short_tf.value.strip() or name_val
                desc_val = desc_tf.value.strip()
                cal_val = theme.parse_int(cal_tf.value)
                maint_val = theme.parse_int(maint_tf.value) if maint_tf.value and maint_tf.value.strip() else max(1000, cal_val - dialog_cal_offset)
                prot_val = theme.parse_int(prot_tf.value) if prot_tf.value and prot_tf.value.strip() else int(default_macros['protein'])
                fat_val = theme.parse_int(fat_tf.value) if fat_tf.value and fat_tf.value.strip() else int(default_macros['fat'])
                carb_val = theme.parse_int(carb_tf.value) if carb_tf.value and carb_tf.value.strip() else max(0, int((cal_val - (prot_val * 4 + fat_val * 9)) / 4.0))
                pes_val = theme.parse_int(pes_tf.value, 0)
                cam_val = theme.parse_int(cam_tf.value, 0)
                bic_val = theme.parse_int(bic_tf.value, 0)

                if is_edit:
                    db.update_day_preset_full(
                        day_key=preset['day_key'],
                        name=name_val,
                        short_name=short_val,
                        activities_desc=desc_val,
                        target_calories=cal_val,
                        protein_g=prot_val,
                        fat_g=fat_val,
                        carbs_g=carb_val,
                        weights_min=pes_val,
                        walk_min=cam_val,
                        bike_min=bic_val,
                        maintenance_tdee=maint_val
                    )
                    curr_active = db.get_current_day_type(pid)
                    if curr_active == preset['day_key']:
                        db.set_day_type_preset(pid, preset['day_key'])
                else:
                    new_key = db.create_day_preset(
                        name=name_val,
                        short_name=short_val,
                        activities_desc=desc_val,
                        target_calories=cal_val,
                        protein_g=prot_val,
                        fat_g=fat_val,
                        carbs_g=carb_val,
                        weights_min=pes_val,
                        walk_min=cam_val,
                        bike_min=bic_val,
                        maintenance_tdee=maint_val,
                        profile_id=pid
                    )
                    all_presets = db.get_day_presets_list(pid)
                    if len(all_presets) == 1 or not db.get_current_day_type(pid):
                        db.set_day_type_preset(pid, new_key)

                close_dialog()
                render_matrix_cards()
                refresh_active_macro_display()

                page.snack_bar = theme.create_snackbar(
                    content=ft.Text(f"Tipo de día '{short_val}' guardado correctamente.", size=12, color=theme.TEXT_PRIMARY),
                    bgcolor=theme.SURFACE_CARD,
                    duration=2000
                )
                page.snack_bar.open = True
                page.update()
            except ValueError:
                page.snack_bar = theme.create_snackbar(
                    content=ft.Text("Error: ingresa números enteros válidos en los campos numéricos.", size=12, color=theme.DANGER_LIGHT),
                    bgcolor=theme.SURFACE_CARD,
                    duration=2500
                )
                page.snack_bar.open = True
                page.update()

        dlg_form = ft.AlertDialog(
            modal=False,
            inset_padding=ft.Padding(left=12, top=16, right=12, bottom=16),
            content_padding=ft.Padding(left=14, top=10, right=14, bottom=6),
            actions_padding=ft.Padding(left=14, top=4, right=14, bottom=12),
            actions_alignment=ft.MainAxisAlignment.END,
            title=ft.Row([
                ft.Icon(ft.Icons.FITNESS_CENTER_ROUNDED if not is_edit else ft.Icons.EDIT_ROUNDED, color=theme.PRIMARY_LIGHT, size=18),
                ft.Text(dialog_title, size=15, weight=ft.FontWeight.W_700, color=theme.TEXT_PRIMARY, expand=True, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS)
            ], spacing=6),
            content=ft.Container(
                content=ft.Column([
                    section_header("Identificación"),
                    name_col,
                    short_col,
                    desc_col,
                    ft.Container(height=2),
                    section_header("Balance Calórico"),
                    ft.Row([cal_col, maint_col], spacing=8),
                    ft.Container(height=2),
                    section_header("Macronutrientes"),
                    ft.Row([prot_col, fat_col, carb_col], spacing=6),
                    ft.Container(height=2),
                    section_header("Actividad Física (minutos)"),
                    ft.Text("Los minutos se suman sobre tu mantenimiento base sin entrenamiento.", size=9.5, color=theme.TEXT_MUTED),
                    ft.Row([pes_col, cam_col, bic_col], spacing=6),
                ], spacing=6, scroll=ft.ScrollMode.ADAPTIVE),
                width=340,
                height=445
            ),
            actions=[
                ft.TextButton("Cancelar", on_click=close_dialog, style=ft.ButtonStyle(color=theme.TEXT_SECONDARY)),
                ft.ElevatedButton(
                    "Guardar",
                    icon=ft.Icons.CHECK_ROUNDED,
                    on_click=save_day_preset,
                    style=ft.ButtonStyle(
                        bgcolor=theme.PRIMARY,
                        color="#FFFFFF",
                        shape=ft.RoundedRectangleBorder(radius=8),
                        padding=ft.Padding(left=16, top=8, right=16, bottom=8)
                    )
                )
            ],
            bgcolor=theme.SURFACE_CARD,
            shape=ft.RoundedRectangleBorder(radius=14)
        )

        if hasattr(page, "open"):
            page.open(dlg_form)
        else:
            if dlg_form not in page.overlay:
                page.overlay.append(dlg_form)
            dlg_form.open = True
            page.update()

    def render_matrix_cards():
        matrix_column.controls.clear()
        presets_list = db.get_day_presets_list(pid) if pid else []
        days_counter_text.value = f"{len(presets_list)} tipos configurados"
        curr_active_dt = db.get_current_day_type(pid) if pid else None
        try:
            cur_plateau_cut = int(db.get_setting(f"plateau_cut_{pid}", "0")) if pid else 0
        except Exception:
            cur_plateau_cut = 0

        if not presets_list:
            empty_state = ft.Container(
                content=ft.Column([
                    ft.Icon(ft.Icons.EVENT_BUSY_ROUNDED, size=36, color=theme.TEXT_MUTED),
                    ft.Text("No hay tipos de día creados", size=13, weight=ft.FontWeight.W_700, color=theme.TEXT_PRIMARY),
                    ft.Text(
                        "Crea tipos de día personalizados para ajustar tus calorías y macronutrientes según tu rutina.",
                        size=10.5,
                        color=theme.TEXT_SECONDARY,
                        text_align=ft.TextAlign.CENTER
                    ),
                    ft.Container(height=4),
                    ft.ElevatedButton(
                        "Crear Primer Tipo de Día",
                        icon=ft.Icons.ADD_ROUNDED,
                        on_click=lambda e: open_day_dialog(None),
                        style=ft.ButtonStyle(
                            bgcolor=theme.PRIMARY,
                            color="#FFFFFF",
                            shape=ft.RoundedRectangleBorder(radius=8),
                            padding=ft.Padding(left=14, top=8, right=14, bottom=8)
                        )
                    ),
                ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=6),
                padding=ft.Padding(left=14, top=20, right=14, bottom=20),
                bgcolor=theme.SURFACE_VARIANT,
                border_radius=12,
                border=ft.border.all(1, theme.SURFACE_BORDER),
                alignment=ft.Alignment(0, 0)
            )
            matrix_column.controls.append(empty_state)
            return

        for info in presets_list:
            dt_key = info['day_key']
            is_current = (dt_key == curr_active_dt or info.get('short_name') == curr_active_dt or info.get('name') == curr_active_dt)
            
            target_cal_disp = info.get('target_calories', 2500)
            p_val = info.get('protein_g', 155)
            f_val = info.get('fat_g', 70)
            carbs_disp = info.get('carbs_g', max(0, int((target_cal_disp - (p_val * 4 + f_val * 9)) / 4.0)))
            if cur_plateau_cut > 0:
                target_cal_disp = max(1000, int(target_cal_disp - cur_plateau_cut))
                carbs_disp = max(0, int(round((target_cal_disp - (p_val * 4 + f_val * 9)) / 4.0)))
                
            badge_indicator = ft.Container(
                content=ft.Row([
                    ft.Icon(ft.Icons.CHECK_CIRCLE_ROUNDED, size=11, color=theme.PRIMARY_LIGHT),
                    ft.Text("ACTIVO HOY", size=9, weight=ft.FontWeight.W_800, color=theme.PRIMARY_LIGHT)
                ], spacing=3),
                padding=ft.Padding(left=6, top=2, right=6, bottom=2),
                border_radius=6,
                bgcolor=theme.PRIMARY_BG,
                border=ft.border.all(1, theme.PRIMARY)
            ) if is_current else None

            card_border = ft.border.all(1.5, theme.PRIMARY) if is_current else ft.border.all(1, theme.SURFACE_BORDER)
            card_bg = theme.with_opacity(0.08, theme.PRIMARY) if is_current else theme.SURFACE_VARIANT

            short_name = info.get('short_name') or info.get('name', dt_key)
            activities_desc = info.get('activities_desc', '')
            maintenance_tdee = info.get('maintenance_tdee', target_cal_disp + 500)

            # Botones de acción (Editar y Eliminar)
            btn_edit = ft.IconButton(
                icon=ft.Icons.EDIT_OUTLINED,
                icon_color=theme.PRIMARY_LIGHT,
                icon_size=15,
                tooltip="Editar tipo de día",
                on_click=lambda e, p=info: open_day_dialog(p)
            )
            btn_delete = ft.IconButton(
                icon=ft.Icons.DELETE_OUTLINE_ROUNDED,
                icon_color=theme.DANGER_LIGHT,
                icon_size=15,
                tooltip="Eliminar tipo de día",
                on_click=lambda e, p=info: confirm_delete_dialog(p)
            )

            actions_row_children = []
            if badge_indicator:
                actions_row_children.append(badge_indicator)
            actions_row_children.extend([btn_edit, btn_delete])

            # Actividades resumen
            act_chips = []
            if info.get('weights_min', 0) > 0:
                act_chips.append(f"Pesas: {info['weights_min']}m")
            if info.get('walk_min', 0) > 0:
                act_chips.append(f"Caminata: {info['walk_min']}m")
            if info.get('bike_min', 0) > 0:
                act_chips.append(f"Bici: {info['bike_min']}m")
            
            act_row = ft.Text(" • ".join(act_chips), size=9.5, color=theme.TEXT_MUTED) if act_chips else ft.Container()

            matrix_column.controls.append(
                ft.Container(
                    content=ft.Column([
                        ft.Row([
                            ft.Column([
                                ft.Text(short_name, size=12.5, weight=ft.FontWeight.W_700, color=theme.TEXT_PRIMARY),
                                ft.Text(activities_desc, size=10, color=theme.TEXT_SECONDARY) if activities_desc else ft.Container(),
                            ], spacing=1, expand=True),
                            ft.Row(actions_row_children, spacing=2)
                        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                        ft.Container(height=1),
                        ft.Row([
                            ft.Row([
                                ft.Text("Mantenimiento:", size=10, color=theme.TEXT_MUTED),
                                ft.Text(f"{theme.fmt_int(maintenance_tdee)} kcal", size=10.5, color=theme.TEXT_SECONDARY, weight=ft.FontWeight.W_600),
                            ], spacing=4),
                            ft.Row([
                                ft.Text("Meta:", size=10, color=theme.PRIMARY_LIGHT if is_current else theme.TEXT_PRIMARY, weight=ft.FontWeight.W_600),
                                ft.Text(f"{theme.fmt_int(target_cal_disp)} kcal", size=12.5, weight=ft.FontWeight.W_800, color=theme.PRIMARY_LIGHT if is_current else theme.TEXT_PRIMARY),
                            ], spacing=4),
                        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                        ft.Row([
                            ft.Text(f"P: {theme.fmt_int(p_val)}g", size=9.5, color=theme.COLOR_PROTEIN_LIGHT, weight=ft.FontWeight.W_600),
                            ft.Text("•", size=9, color=theme.TEXT_MUTED),
                            ft.Text(f"C: {theme.fmt_int(carbs_disp)}g", size=9.5, color=theme.COLOR_CARBS_LIGHT, weight=ft.FontWeight.W_600),
                            ft.Text("•", size=9, color=theme.TEXT_MUTED),
                            ft.Text(f"G: {theme.fmt_int(f_val)}g", size=9.5, color=theme.COLOR_FAT_LIGHT, weight=ft.FontWeight.W_600),
                        ], spacing=6),
                        act_row
                    ], spacing=3),
                    padding=10,
                    border_radius=10,
                    bgcolor=card_bg,
                    border=card_border
                )
            )

    render_matrix_cards()

    btn_add_day = ft.Container(
        content=ft.Row([
            ft.Icon(ft.Icons.ADD_ROUNDED, size=13, color=theme.PRIMARY_LIGHT),
            ft.Text("Nuevo Día", size=11, weight=ft.FontWeight.W_600, color=theme.PRIMARY_LIGHT)
        ], spacing=4),
        bgcolor=theme.SURFACE_VARIANT,
        border=ft.border.all(1, theme.SURFACE_BORDER_ACTIVE),
        border_radius=8,
        padding=ft.Padding(left=8, top=4, right=8, bottom=4),
        on_click=lambda e: open_day_dialog(None),
        animate=theme.STANDARD_ANIMATION
    )

    protocol_card = ft.Container(
        content=ft.Column([
            ft.Row([
                ft.Row([
                    ft.Icon(ft.Icons.FITNESS_CENTER_ROUNDED, size=18, color=theme.PRIMARY_LIGHT),
                    theme.subheader_text("Tipos de Día"),
                ], spacing=6),
                btn_add_day
            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            ft.Row([
                ft.Icon(ft.Icons.CALENDAR_MONTH_ROUNDED, size=13, color=theme.TEXT_MUTED),
                days_counter_text,
            ], spacing=5),
            ft.Text(
                "Configura tus días (calorías, nutrientes y actividad) para cambiar tu meta diaria desde Inicio:",
                size=11, 
                color=theme.TEXT_SECONDARY
            ),
            matrix_column,
        ], spacing=8),
        visible=(profile_dropdown.value != "NEW"),
        **theme.get_card_style(padding=14)
    )
    
    # -------------------------------------------------------------
    # 6. REGISTRO RÁPIDO DE PESAJE EN AYUNAS Y MOTOR ANALÍTICO
    # -------------------------------------------------------------
    def to_display_date(iso_str):
        try:
            d = datetime.datetime.strptime(str(iso_str).strip(), '%Y-%m-%d').date()
            return d.strftime('%d/%m/%Y')
        except Exception:
            return str(iso_str)

    def parse_user_date(raw_str):
        s = (raw_str or "").strip()
        if not s:
            return datetime.date.today().strftime('%Y-%m-%d')
        for fmt in ('%d/%m/%Y', '%d-%m-%Y', '%Y-%m-%d'):
            try:
                return datetime.datetime.strptime(s, fmt).strftime('%Y-%m-%d')
            except ValueError:
                continue
        raise ValueError("Fecha inválida")

    fasting_weight_input = ft.TextField(
        hint_text="Peso (kg) ej: 87,5",
        keyboard_type=ft.KeyboardType.NUMBER,
        border_radius=12,
        filled=True,
        fill_color=theme.SURFACE_VARIANT,
        border_color=theme.SURFACE_BORDER,
        focused_border_color=theme.PRIMARY,
        color=theme.TEXT_PRIMARY,
        content_padding=ft.Padding(left=12, top=10, right=12, bottom=10),
        dense=True,
        expand=True
    )

    fasting_date_input = ft.TextField(
        hint_text="DD/MM/AAAA",
        value=datetime.date.today().strftime('%d/%m/%Y'),
        border_radius=12,
        filled=True,
        fill_color=theme.SURFACE_VARIANT,
        border_color=theme.SURFACE_BORDER,
        focused_border_color=theme.PRIMARY,
        color=theme.TEXT_PRIMARY,
        text_size=12,
        content_padding=ft.Padding(left=10, top=10, right=10, bottom=10),
        dense=True,
        width=112
    )

    analytics_container = ft.Column(spacing=10)

    def render_analytics_and_plateau(do_update=True):
        analytics_container.controls.clear()
        if not active_profile or not pid:
            return
            
        logs = db.get_weight_logs()

        def open_dialog(dlg):
            if hasattr(page, "open"):
                page.open(dlg)
            else:
                if dlg not in page.overlay:
                    page.overlay.append(dlg)
                dlg.open = True
                page.update()

        def close_dialog(dlg):
            if hasattr(page, "close"):
                page.close(dlg)
            else:
                dlg.open = False
                page.update()
        
        # 1. Tarjeta de pesaje diario + CRUD de Historial de Pesajes
        def submit_fasting_weight(e=None):
            try:
                val = theme.parse_float(fasting_weight_input.value)
                if val < 25 or val > 300:
                    fasting_weight_input.error_text = "Ingresa un peso válido (25-300 kg)"
                    page.update()
                    return
                fasting_weight_input.error_text = None
                try:
                    iso_date = parse_user_date(fasting_date_input.value)
                    fasting_date_input.error_text = None
                except ValueError:
                    fasting_date_input.error_text = "DD/MM/AAAA"
                    page.update()
                    return

                latest_w = db.add_weight_log(pid, val, date=iso_date)
                if latest_w is not None:
                    weight_input.value = theme.fmt_dec(latest_w, 1, strip_zeros=True)
                    if active_profile is not None:
                        active_profile['weight'] = latest_w
                refreshed_p = db.get_profile(pid)
                if refreshed_p and refreshed_p.get('water_goal'):
                    water_input.value = theme.fmt_int(refreshed_p['water_goal'])
                    if active_profile is not None:
                        active_profile.update(refreshed_p)
                render_matrix_cards()
                refresh_active_macro_display()
                render_analytics_and_plateau(do_update=False)
                fasting_weight_input.value = ""
                fasting_date_input.value = datetime.date.today().strftime('%d/%m/%Y')
                page.snack_bar = theme.create_snackbar(
                    content=ft.Row([
                        ft.Icon(ft.Icons.CHECK_CIRCLE_ROUNDED, color=theme.PRIMARY_LIGHT, size=18),
                        ft.Text(f"Pesaje guardado ({theme.fmt_dec(val, 1)} kg - {to_display_date(iso_date)}).", size=12, color=theme.TEXT_PRIMARY)
                    ], spacing=6),
                    bgcolor=theme.SURFACE_CARD,
                    duration=2000
                )
                page.snack_bar.open = True
                page.update()
            except Exception:
                fasting_weight_input.error_text = "Número no válido"
                page.update()

        def open_edit_weight_dialog(log_item):
            edit_w_tf = ft.TextField(
                label="Peso (kg)",
                value=theme.fmt_dec(log_item['weight'], 1),
                hint_text="Ej: 87,5",
                keyboard_type=ft.KeyboardType.NUMBER,
                dense=True,
                border_radius=10,
                filled=True,
                fill_color="#161B26",
                border_color="#334155",
                focused_border_color=theme.PRIMARY,
                color=theme.TEXT_PRIMARY,
                content_padding=ft.Padding(left=12, top=10, right=12, bottom=10),
            )
            edit_d_tf = ft.TextField(
                label="Fecha (DD/MM/AAAA)",
                value=to_display_date(log_item['date']),
                hint_text="DD/MM/AAAA",
                dense=True,
                border_radius=10,
                filled=True,
                fill_color="#161B26",
                border_color="#334155",
                focused_border_color=theme.PRIMARY,
                color=theme.TEXT_PRIMARY,
                content_padding=ft.Padding(left=12, top=10, right=12, bottom=10),
            )

            def save_edited_weight(ev=None):
                try:
                    new_w = theme.parse_float(edit_w_tf.value)
                    if new_w < 25 or new_w > 300:
                        edit_w_tf.error_text = "Ingresa un peso válido (25-300 kg)"
                        page.update()
                        return
                    edit_w_tf.error_text = None
                except Exception:
                    edit_w_tf.error_text = "Número no válido"
                    page.update()
                    return

                try:
                    new_iso = parse_user_date(edit_d_tf.value)
                    edit_d_tf.error_text = None
                except ValueError:
                    edit_d_tf.error_text = "Formato DD/MM/AAAA"
                    page.update()
                    return

                latest_w = db.update_weight_log(log_item['id'], new_w, date=new_iso)
                if latest_w is not None:
                    weight_input.value = theme.fmt_dec(latest_w, 1, strip_zeros=True)
                    if active_profile is not None:
                        active_profile['weight'] = latest_w
                refreshed_p = db.get_profile(pid)
                if refreshed_p and refreshed_p.get('water_goal'):
                    water_input.value = theme.fmt_int(refreshed_p['water_goal'])
                    if active_profile is not None:
                        active_profile.update(refreshed_p)
                close_dialog(dlg_edit_w)
                render_matrix_cards()
                refresh_active_macro_display()
                render_analytics_and_plateau(do_update=False)
                page.snack_bar = theme.create_snackbar(
                    content=ft.Row([
                        ft.Icon(ft.Icons.CHECK_CIRCLE_ROUNDED, color=theme.PRIMARY_LIGHT, size=18),
                        ft.Text(f"Pesaje actualizado: {theme.fmt_dec(new_w, 1)} kg ({to_display_date(new_iso)}).", size=12, color=theme.TEXT_PRIMARY)
                    ], spacing=6),
                    bgcolor=theme.SURFACE_CARD,
                    duration=2000
                )
                page.snack_bar.open = True
                page.update()

            dlg_edit_w = ft.AlertDialog(
                modal=False,
                inset_padding=ft.Padding(left=16, top=20, right=16, bottom=20),
                content_padding=ft.Padding(left=18, top=12, right=18, bottom=8),
                actions_padding=ft.Padding(left=18, top=4, right=18, bottom=12),
                actions_alignment=ft.MainAxisAlignment.END,
                title=ft.Row([
                    ft.Icon(ft.Icons.EDIT_ROUNDED, color=theme.PRIMARY_LIGHT, size=18),
                    ft.Text("Editar Pesaje", size=15, weight=ft.FontWeight.W_700, color=theme.TEXT_PRIMARY)
                ], spacing=6),
                content=ft.Container(
                    content=ft.Column([edit_w_tf, edit_d_tf], spacing=10, tight=True),
                    width=300
                ),
                actions=[
                    ft.TextButton("Cancelar", on_click=lambda _: close_dialog(dlg_edit_w), style=ft.ButtonStyle(color=theme.TEXT_SECONDARY)),
                    ft.ElevatedButton(
                        "Guardar",
                        icon=ft.Icons.CHECK_ROUNDED,
                        on_click=save_edited_weight,
                        style=ft.ButtonStyle(
                            bgcolor=theme.PRIMARY,
                            color="#FFFFFF",
                            shape=ft.RoundedRectangleBorder(radius=8),
                            padding=ft.Padding(left=16, top=8, right=16, bottom=8)
                        )
                    )
                ],
                bgcolor=theme.SURFACE_CARD,
                shape=ft.RoundedRectangleBorder(radius=14)
            )
            open_dialog(dlg_edit_w)

        def delete_weight_entry(log_item):
            latest_w = db.delete_weight_log(log_item['id'])
            if latest_w is not None:
                weight_input.value = theme.fmt_dec(latest_w, 1, strip_zeros=True)
                if active_profile is not None:
                    active_profile['weight'] = latest_w
            refreshed_p = db.get_profile(pid)
            if refreshed_p and refreshed_p.get('water_goal'):
                water_input.value = theme.fmt_int(refreshed_p['water_goal'])
                if active_profile is not None:
                    active_profile.update(refreshed_p)
            render_matrix_cards()
            refresh_active_macro_display()
            render_analytics_and_plateau(do_update=False)
            page.snack_bar = theme.create_snackbar(
                content=ft.Row([
                    ft.Icon(ft.Icons.DELETE_SWEEP_ROUNDED, color=theme.DANGER_LIGHT, size=16),
                    ft.Text(f"Pesaje del {to_display_date(log_item['date'])} eliminado.", size=12, color=theme.TEXT_PRIMARY)
                ], spacing=6),
                bgcolor=theme.SURFACE_CARD,
                duration=2000
            )
            page.snack_bar.open = True
            page.update()

        weight_history_controls = []
        if logs:
            sorted_logs = sorted(logs, key=lambda x: (x['date'], x['id']), reverse=True)
            weight_rows = []
            for l_item in sorted_logs:
                weight_rows.append(
                    ft.Container(
                        content=ft.Row([
                            ft.Row([
                                ft.Icon(ft.Icons.CALENDAR_TODAY_ROUNDED, size=12, color=theme.TEXT_MUTED),
                                ft.Text(to_display_date(l_item['date']), size=11, color=theme.TEXT_SECONDARY, weight=ft.FontWeight.W_500),
                            ], spacing=5),
                            ft.Row([
                                ft.Text(f"{theme.fmt_dec(l_item['weight'], 1)} kg", size=12, weight=ft.FontWeight.W_700, color=theme.TEXT_PRIMARY),
                                ft.IconButton(
                                    icon=ft.Icons.EDIT_OUTLINED,
                                    icon_color=theme.PRIMARY_LIGHT,
                                    icon_size=15,
                                    tooltip="Editar pesaje",
                                    width=28,
                                    height=28,
                                    padding=0,
                                    on_click=lambda ev, item=l_item: open_edit_weight_dialog(item)
                                ),
                                ft.IconButton(
                                    icon=ft.Icons.DELETE_OUTLINE_ROUNDED,
                                    icon_color=theme.DANGER_LIGHT,
                                    icon_size=15,
                                    tooltip="Eliminar pesaje",
                                    width=28,
                                    height=28,
                                    padding=0,
                                    on_click=lambda ev, item=l_item: delete_weight_entry(item)
                                )
                            ], spacing=2)
                        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                        padding=ft.Padding(left=10, top=4, right=6, bottom=4),
                        bgcolor=theme.SURFACE_VARIANT,
                        border_radius=8,
                        border=ft.border.all(1, theme.SURFACE_BORDER)
                    )
                )
            rows_list = ft.Column(weight_rows, spacing=4)
            if len(sorted_logs) > 4:
                rows_list_wrap = ft.Container(
                    content=ft.Column([rows_list], scroll=ft.ScrollMode.HIDDEN),
                    height=165
                )
            else:
                rows_list_wrap = rows_list

            weight_history_controls = [
                ft.Divider(color=theme.SURFACE_BORDER, height=8),
                ft.Row([
                    ft.Text(f"Historial de Pesajes ({len(sorted_logs)})", size=11, weight=ft.FontWeight.W_600, color=theme.TEXT_SECONDARY),
                ]),
                rows_list_wrap
            ]

        weigh_in_card = ft.Container(
            content=ft.Column([
                ft.Row([
                    ft.Row([
                        ft.Icon(ft.Icons.SCALE_ROUNDED, size=18, color=theme.PRIMARY_LIGHT),
                        theme.subheader_text("Pesaje en Ayunas"),
                    ], spacing=6),
                    theme.badge("Registro", icon=ft.Icons.TODAY_ROUNDED, bg_color=theme.SURFACE_VARIANT, text_color=theme.TEXT_SECONDARY, font_size=10)
                ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                ft.Row([
                    fasting_weight_input,
                    fasting_date_input,
                ], spacing=6),
                ft.ElevatedButton(
                    "Guardar Pesaje",
                    icon=ft.Icons.CHECK_ROUNDED,
                    on_click=submit_fasting_weight,
                    width=float('inf'),
                    style=ft.ButtonStyle(
                        color="white",
                        bgcolor=theme.PRIMARY,
                        shape=ft.RoundedRectangleBorder(radius=12),
                        padding=ft.Padding(left=14, top=10, right=14, bottom=10)
                    )
                ),
                *weight_history_controls
            ], spacing=8),
            **theme.get_card_style(padding=14)
        )
        analytics_container.controls.append(weigh_in_card)

        # 2. Análisis de tendencia semanal
        trends = analytics.compute_weekly_weight_trends(logs)
        goal_val = active_profile.get('goal', 'Perder grasa')
        plateau_eval = analytics.evaluate_plateau_condition(logs, goal_val)
        
        if trends['has_data']:
            cw = trends['current_week']
            pw = trends['previous_week']
            d_kg = trends['delta_kg']
            d_pct = trends['delta_pct']
            
            trend_color = theme.PRIMARY_LIGHT if d_kg < 0 else (theme.DANGER_LIGHT if d_kg > 0 else theme.TEXT_MUTED)
            trend_badge_bg = theme.PRIMARY_BG if d_kg < 0 else (theme.DANGER_BG if d_kg > 0 else theme.SURFACE_VARIANT)
            
            weeks_chips = []
            for w_item in trends['weeks'][-4:]:
                weeks_chips.append(
                    ft.Container(
                        content=ft.Column([
                            ft.Text(w_item['label'], size=9.5, color=theme.TEXT_MUTED, weight=ft.FontWeight.W_500),
                            ft.Text(f"{theme.fmt_dec(w_item['avg_weight'], 1)} kg", size=12, color=theme.TEXT_PRIMARY, weight=ft.FontWeight.W_700),
                            ft.Text(f"{w_item['count']} {'pesaje' if w_item['count'] == 1 else 'pesajes'}", size=9, color=theme.TEXT_MUTED)
                        ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=1),
                        padding=ft.Padding(left=8, top=6, right=8, bottom=6),
                        border_radius=10,
                        bgcolor=theme.SURFACE_VARIANT,
                        border=ft.border.all(1, theme.SURFACE_BORDER)
                    )
                )

            d_kg_str = ("+" if d_kg >= 0 else "") + theme.fmt_dec(d_kg, 1)
            d_pct_str = ("+" if d_pct >= 0 else "") + theme.fmt_dec(d_pct, 1)

            trend_card = ft.Container(
                content=ft.Column([
                    ft.Row([
                        ft.Row([
                            ft.Icon(ft.Icons.ANALYTICS_ROUNDED, size=18, color=theme.PRIMARY_LIGHT),
                            theme.subheader_text("Tendencia Semanal"),
                        ], spacing=6),
                        theme.badge(
                            f"{d_kg_str} kg" if d_pct == 0 else f"{d_kg_str} kg ({d_pct_str}%)", 
                            icon=ft.Icons.TRENDING_DOWN_ROUNDED if d_kg < 0 else ft.Icons.TRENDING_UP_ROUNDED,
                            bg_color=trend_badge_bg, 
                            text_color=trend_color, 
                            font_size=9.5
                        )
                    ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                    ft.Text("Promedio de 7 días para evitar variaciones normales de un día a otro:", size=11, color=theme.TEXT_SECONDARY),
                    ft.Row([
                        ft.Column([
                            ft.Text("Semana Previa", size=10, color=theme.TEXT_MUTED),
                            ft.Text(f"{theme.fmt_dec(pw['avg_weight'], 1)} kg" if pw else "—", size=16, weight=ft.FontWeight.W_800, color=theme.TEXT_SECONDARY),
                        ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, expand=True),
                        ft.Icon(ft.Icons.ARROW_FORWARD_ROUNDED, size=16, color=theme.TEXT_MUTED),
                        ft.Column([
                            ft.Text("Semana Actual", size=10, color=theme.PRIMARY_LIGHT),
                            ft.Text(f"{theme.fmt_dec(cw['avg_weight'], 1)} kg", size=16, weight=ft.FontWeight.W_800, color=theme.PRIMARY_LIGHT),
                        ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, expand=True),
                    ], alignment=ft.MainAxisAlignment.CENTER),
                    ft.Container(height=4),
                    ft.Row(weeks_chips, wrap=True, spacing=6)
                ], spacing=8),
                **theme.get_card_style(padding=14)
            )
            analytics_container.controls.append(trend_card)

        # 3. Banner de Meseta / Estancamiento y Toma de Decisiones
        if plateau_eval['is_plateau']:
            def show_option_a_dialog(e):
                curr_presets = db.get_day_presets(pid) if pid else {}
                curr_dt_key = db.get_current_day_type(pid) if pid else None
                if curr_dt_key and curr_dt_key in curr_presets:
                    curr_target = int(curr_presets[curr_dt_key].get('target_calories', active_profile.get('target_calories', 2850)))
                    curr_prot = int(curr_presets[curr_dt_key].get('protein_g', active_profile.get('target_protein', 155)))
                else:
                    curr_target = int(active_profile.get('target_calories', 2850))
                    curr_prot = int(active_profile.get('target_protein', 155))
                new_target = max(1000, curr_target - 150)
                
                def confirm_a(ev):
                    close_dialog(dlg_a)
                    db.set_setting(f"plateau_cut_{pid}", "150")
                    render_matrix_cards()
                    refresh_active_macro_display()
                    render_analytics_and_plateau(do_update=False)
                    page.snack_bar = theme.create_snackbar(
                        content=ft.Row([
                            ft.Icon(ft.Icons.CHECK_CIRCLE_ROUNDED, color=theme.PRIMARY_LIGHT, size=18),
                            ft.Text(f"Ajuste aplicado: Nueva meta de {theme.fmt_int(new_target)} kcal (-150 kcal en carbos).", size=12, color=theme.TEXT_PRIMARY)
                        ], spacing=6),
                        bgcolor=theme.SURFACE_CARD,
                        duration=2500
                    )
                    page.snack_bar.open = True
                    page.update()

                dlg_a = ft.AlertDialog(
                    modal=True,
                    title=ft.Row([
                        ft.Icon(ft.Icons.TUNE_ROUNDED, color=theme.COLOR_CARBS_LIGHT, size=18),
                        ft.Text("Confirmar Ajuste Nutricional", size=15, weight=ft.FontWeight.W_700, color=theme.TEXT_PRIMARY, expand=True)
                    ], spacing=8),
                    content=ft.Container(
                        content=ft.Text(
                            f"¿Deseas aplicar un recorte calórico de 150 kcal a tu perfil?\n\n"
                            f"• Meta actual: {theme.fmt_int(curr_target)} kcal\n"
                            f"• Nueva meta ajustada: {theme.fmt_int(new_target)} kcal\n\n"
                            f"El ajuste bajará 150 kcal en carbohidratos (-38g), manteniendo tus proteínas en {theme.fmt_int(curr_prot)} g para cuidar tu masa muscular.",
                            size=12.5,
                            color=theme.TEXT_SECONDARY
                        ),
                        width=340
                    ),
                    actions=[
                        ft.TextButton("Cancelar", on_click=lambda _: close_dialog(dlg_a)),
                        ft.ElevatedButton(
                            "Confirmar y Aplicar",
                            on_click=confirm_a,
                            style=ft.ButtonStyle(
                                color="white",
                                bgcolor=theme.PRIMARY,
                                shape=ft.RoundedRectangleBorder(radius=10)
                            )
                        )
                    ],
                    bgcolor=theme.SURFACE_CARD,
                    shape=ft.RoundedRectangleBorder(radius=14)
                )
                open_dialog(dlg_a)

            def show_option_b_dialog(e):
                curr_presets = db.get_day_presets(pid) if pid else {}
                curr_dt_key = db.get_current_day_type(pid) if pid else None
                curr_preset = curr_presets.get(curr_dt_key) if (curr_dt_key and curr_dt_key in curr_presets) else None
                w_prof = float(active_profile.get('weight', 87.5) if active_profile else 87.5)
                extra_kcal = int(round(analytics.calculate_bike_calories(w_prof, 15)))
                cur_bike = int(curr_preset.get('bike_min', 0) or 0) if curr_preset else 0
                new_bike = cur_bike + 15

                def confirm_b(ev):
                    close_dialog(dlg_b)
                    if pid and curr_preset:
                        new_maint = int(curr_preset.get('maintenance_tdee', 2500)) + extra_kcal
                        new_delta = int(curr_preset.get('delta_burned', 0)) + extra_kcal
                        db.update_day_preset_full(
                            day_key=curr_dt_key,
                            name=curr_preset.get('name', ''),
                            short_name=curr_preset.get('short_name', ''),
                            activities_desc=curr_preset.get('activities_desc', ''),
                            target_calories=int(curr_preset.get('target_calories', 2500)),
                            protein_g=int(curr_preset.get('protein_g', 155)),
                            fat_g=int(curr_preset.get('fat_g', 70)),
                            carbs_g=int(curr_preset.get('carbs_g', 0)),
                            weights_min=int(curr_preset.get('weights_min', 0) or 0),
                            walk_min=int(curr_preset.get('walk_min', 0) or 0),
                            bike_min=new_bike,
                            maintenance_tdee=new_maint,
                            delta_burned=new_delta,
                        )
                        db.set_day_type_preset(pid, curr_dt_key)
                        db.set_setting(f"preferred_cardio_{pid}", str(new_bike))
                        render_matrix_cards()
                        refresh_active_macro_display()
                        render_analytics_and_plateau(do_update=False)
                    elif pid:
                        db.add_activity(pid, "bike_extra_15", "Bicicleta Fija (+15 min)", 15, float(extra_kcal), category="cardio")
                        db.set_setting(f"preferred_cardio_{pid}", "15")

                    page.snack_bar = theme.create_snackbar(
                        content=ft.Row([
                            ft.Icon(ft.Icons.DIRECTIONS_BIKE_ROUNDED, color=theme.PRIMARY_LIGHT, size=18),
                            ft.Text(
                                f"Ajuste aplicado: Bicicleta extendida a {new_bike} min (+{theme.fmt_int(extra_kcal)} kcal)."
                                if curr_preset else f"Cardio registrado: +15 min (+{theme.fmt_int(extra_kcal)} kcal).",
                                size=12,
                                color=theme.TEXT_PRIMARY
                            )
                        ], spacing=6),
                        bgcolor=theme.SURFACE_CARD,
                        duration=2500
                    )
                    page.snack_bar.open = True
                    page.update()

                dlg_b = ft.AlertDialog(
                    modal=True,
                    title=ft.Row([
                        ft.Icon(ft.Icons.DIRECTIONS_BIKE_ROUNDED, color=theme.PRIMARY_LIGHT, size=18),
                        ft.Text("Confirmar Incremento de Cardio", size=15, weight=ft.FontWeight.W_700, color=theme.TEXT_PRIMARY, expand=True)
                    ], spacing=8),
                    content=ft.Container(
                        content=ft.Text(
                            (
                                "¿Deseas aumentar tu sesión de cardio en el día activo?\n\n"
                                f"• Bicicleta actual: {cur_bike} min\n"
                                f"• Nueva sesión: {new_bike} min (+15 min de cardio)\n\n"
                                f"Esto incrementará tu gasto calórico en ~{theme.fmt_int(extra_kcal)} kcal adicionales "
                                "y ajustará tu hidratación sin necesidad de recortar comida."
                            ) if curr_preset else (
                                "¿Deseas sumar una sesión extra de 15 min de bicicleta fija hoy?\n\n"
                                f"Esto incrementará tu gasto calórico en ~{theme.fmt_int(extra_kcal)} kcal adicionales "
                                "y ajustará tu hidratación sin necesidad de recortar comida."
                            ),
                            size=12.5,
                            color=theme.TEXT_SECONDARY
                        ),
                        width=340
                    ),
                    actions=[
                        ft.TextButton("Cancelar", on_click=lambda _: close_dialog(dlg_b)),
                        ft.ElevatedButton(
                            "Confirmar y Aplicar",
                            on_click=confirm_b,
                            style=ft.ButtonStyle(
                                color="white",
                                bgcolor=theme.PRIMARY,
                                shape=ft.RoundedRectangleBorder(radius=10)
                            )
                        )
                    ],
                    bgcolor=theme.SURFACE_CARD,
                    shape=ft.RoundedRectangleBorder(radius=14)
                )
                open_dialog(dlg_b)

            plateau_banner = ft.Container(
                content=ft.Column([
                    ft.Row([
                        ft.Icon(ft.Icons.WARNING_AMBER_ROUNDED, color=theme.COLOR_FAT_LIGHT, size=22),
                        ft.Text("Estancamiento Detectado (14 Días)", size=14, weight=ft.FontWeight.W_700, color=theme.COLOR_FAT_LIGHT),
                    ], spacing=6),
                    ft.Text(plateau_eval['diagnosis'], size=12, color=theme.TEXT_SECONDARY),
                    ft.Container(height=4),
                    ft.Text("Selecciona una de las dos opciones para reactivar la pérdida:", size=11.5, weight=ft.FontWeight.W_600, color=theme.TEXT_PRIMARY),
                    ft.Row([
                        ft.ElevatedButton(
                            "Opción A: -150 kcal",
                            icon=ft.Icons.TUNE_ROUNDED,
                            tooltip="Recorte calórico en la meta diaria",
                            on_click=show_option_a_dialog,
                            style=ft.ButtonStyle(
                                color="white",
                                bgcolor=theme.PRIMARY,
                                shape=ft.RoundedRectangleBorder(radius=10),
                                padding=ft.Padding(left=10, top=8, right=10, bottom=8)
                            )
                        ),
                        ft.ElevatedButton(
                            "Opción B: +15 min Cardio",
                            icon=ft.Icons.DIRECTIONS_BIKE_ROUNDED,
                            tooltip="Extender sesión de bicicleta fija a 35 min",
                            on_click=show_option_b_dialog,
                            style=ft.ButtonStyle(
                                color="white",
                                bgcolor=theme.COLOR_FAT,
                                shape=ft.RoundedRectangleBorder(radius=10),
                                padding=ft.Padding(left=10, top=8, right=10, bottom=8)
                            )
                        ),
                    ], wrap=True, spacing=6)
                ], spacing=8),
                padding=14,
                border=ft.border.all(1, theme.COLOR_FAT),
                border_radius=14,
                bgcolor=theme.COLOR_FAT_BG
            )
            analytics_container.controls.append(plateau_banner)
        else:
            analytics_container.controls.append(
                ft.Container(
                    content=ft.Row([
                        ft.Icon(ft.Icons.CHECK_CIRCLE_OUTLINE_ROUNDED, color=theme.PRIMARY_LIGHT, size=18),
                        ft.Text(plateau_eval['diagnosis'], size=11.5, color=theme.TEXT_SECONDARY, expand=True)
                    ], spacing=8),
                    padding=10,
                    bgcolor=theme.SURFACE_VARIANT,
                    border_radius=12,
                    border=ft.border.all(1, theme.SURFACE_BORDER)
                )
            )

        # 4. Gráfico Histórico LineChart
        if len(logs) > 1:
            data_points = []
            min_w = logs[0]['weight']
            max_w = logs[0]['weight']
            
            for i, l in enumerate(logs):
                weight_val = l['weight']
                data_points.append(ft.LineChartDataPoint(i, weight_val))
                if weight_val < min_w: min_w = weight_val
                if weight_val > max_w: max_w = weight_val
                
            chart = ft.LineChart(
                data_series=[
                    ft.LineChartData(
                        data_points=data_points,
                        stroke_width=3.5,
                        color=theme.PRIMARY,
                        curved=True,
                        stroke_cap_round=True,
                    )
                ],
                border=ft.Border(
                    bottom=ft.BorderSide(1, theme.SURFACE_BORDER),
                    left=ft.BorderSide(1, theme.SURFACE_BORDER),
                ),
                min_y=min_w - 3,
                max_y=max_w + 3,
                min_x=0,
                max_x=len(logs)-1,
                tooltip_bgcolor=theme.SURFACE_CARD,
                expand=True,
            )
            
            chart_card = ft.Container(
                content=ft.Column([
                    ft.Row([
                        theme.subheader_text("Historial Gráfico de Peso"),
                        theme.badge(f"{len(logs)} registros", icon=ft.Icons.TRENDING_UP_ROUNDED, bg_color=theme.SURFACE_VARIANT, text_color=theme.TEXT_SECONDARY, font_size=10)
                    ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                    ft.Container(content=chart, height=180, padding=10)
                ], spacing=8),
                **theme.get_card_style(padding=16)
            )
            analytics_container.controls.append(chart_card)
        if do_update:
            page.update()

    render_analytics_and_plateau(do_update=False)

    return ft.Column([
        theme.header_text("Configuración de Perfil"),
        ft.Container(
            content=card_content,
            **theme.get_card_style(padding=14)
        ),
        protocol_card,
        analytics_container,
    ], expand=True, scroll=ft.ScrollMode.HIDDEN, spacing=6)
