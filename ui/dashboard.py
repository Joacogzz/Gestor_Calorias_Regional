import flet as ft
import database as db
from ui import theme

def get_dashboard_view(page: ft.Page, navigate_to_diary, refresh_dashboard, on_navigate_profile=None):
    bundle = db.get_dashboard_bundle()
    if not bundle:
        return ft.Container(
            content=ft.Column([
                ft.Icon(ft.Icons.ACCOUNT_CIRCLE_ROUNDED, size=60, color=theme.PRIMARY),
                theme.header_text("Bienvenido al Gestor"),
                theme.normal_text("Por favor, configura tu perfil para calcular tus metas diarias.", color=theme.TEXT_SECONDARY),
            ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=10),
            alignment=ft.Alignment(0, 0),
            **theme.get_card_style(padding=30)
        )

    profile = bundle['profile']
    pid = profile['id']
    plateau_cut = bundle['plateau_cut']

    # -------------------------------------------------------------
    # 1. METAS DEL TIPO DE DÍA CONFIGURADO (DINÁMICO CRUD)
    # -------------------------------------------------------------
    presets_list = bundle['presets_list']
    presets_dict = {p['day_key']: p for p in presets_list}
    current_day_type = bundle['current_day_type']
    
    option_labels = {}
    dropdown_options = []
    
    if not presets_list:
        selected_value = "NONE"
        dropdown_options.append(ft.dropdown.Option("NONE", "+ Configurar Tipos de Día en Perfil"))
        option_labels["NONE"] = "Sin tipos de día"
        target_cal = max(1000, int(profile.get('target_calories', 2000) - plateau_cut)) if plateau_cut > 0 else int(profile.get('target_calories', 2000))
        t_prot = profile.get('target_protein', 150)
        t_fat = profile.get('target_fat', 60)
        if plateau_cut > 0:
            t_carb = max(0, int(round((target_cal - (t_prot * 4 + t_fat * 9)) / 4.0)))
        else:
            t_carb = profile.get('target_carbs', 200)
    else:
        raw_dt_setting = db.get_setting(f"day_type_{pid}_{db.get_today_date()}")
        if not raw_dt_setting or raw_dt_setting not in presets_dict:
            db.set_day_type_preset(pid, current_day_type)
            profile = db.get_profile(pid) or profile
        selected_value = current_day_type
        current_preset = presets_dict[selected_value]
        
        target_cal = max(1000, int(current_preset.get('target_calories', 2500) - plateau_cut)) if plateau_cut > 0 else int(current_preset.get('target_calories', 2500))
        t_prot = current_preset.get('protein_g', 155)
        t_fat = current_preset.get('fat_g', 70)
        if plateau_cut > 0:
            t_carb = max(0, int(round((target_cal - (t_prot * 4 + t_fat * 9)) / 4.0)))
        else:
            t_carb = current_preset.get('carbs_g', max(0, int(round((target_cal - (t_prot * 4 + t_fat * 9)) / 4.0))))

        for p in presets_list:
            name_str = p.get('name') or p.get('short_name', p['day_key'])
            raw_cal = p.get('target_calories', 2500)
            cal_str = max(1000, int(raw_cal - plateau_cut)) if plateau_cut > 0 else int(raw_cal)
            lbl = f"{name_str} | {theme.fmt_int(cal_str)} kcal"
            option_labels[p['day_key']] = lbl
            dropdown_options.append(ft.dropdown.Option(p['day_key'], lbl))

    total_cal = bundle['total_cal']
    total_prot = bundle['total_prot']
    total_carb = bundle['total_carb']
    total_fat = bundle['total_fat']
    
    remaining_cal = int(target_cal - total_cal)
    is_over_cal = total_cal > target_cal
    cal_progress = min(total_cal / target_cal, 1.0) if target_cal > 0 else 0
    cal_color = theme.DANGER if is_over_cal else theme.PRIMARY

    water_ml = bundle['water_ml']
    manual_extra_kcal = bundle['manual_extra_kcal']
    water_target = int(round(profile.get('water_goal', 2000) + manual_extra_kcal))
    water_progress = min(water_ml / water_target, 1.0) if water_target > 0 else 0
    water_pct = int(water_progress * 100)

    # -------------------------------------------------------------
    # 3. CONTROLES REACTIVOS (REFERENCIAS PERSISTENTES EN MEMORIA)
    # -------------------------------------------------------------
    water_pct_text = ft.Text(f"{water_pct}%", size=10.5, weight=ft.FontWeight.W_700, color=theme.COLOR_WATER_LIGHT)
    water_target_text = ft.Text(f"/ {theme.fmt_int(water_target)} ml", size=12, color=theme.TEXT_SECONDARY)
    water_bar_control = ft.ProgressBar(
        value=water_progress, 
        color=theme.COLOR_WATER, 
        bgcolor=theme.SURFACE_VARIANT, 
        height=7, 
        border_radius=4
    )
    # Anillo Central
    ring_progress_control = ft.ProgressRing(
        value=cal_progress,
        color=cal_color,
        bgcolor=theme.SURFACE_VARIANT,
        width=145,
        height=145,
        stroke_width=11,
        stroke_cap=ft.StrokeCap.ROUND,
        animate_opacity=theme.STANDARD_ANIMATION,
    )
    total_cal_text = ft.Text(theme.fmt_int(total_cal), size=28, weight=ft.FontWeight.W_800, color=theme.TEXT_PRIMARY)
    target_cal_text = ft.Text(f"de {theme.fmt_int(target_cal)} kcal", size=11, color=theme.TEXT_SECONDARY, weight=ft.FontWeight.W_500)
    
    badge_icon = ft.Icon(
        ft.Icons.BOLT_ROUNDED if remaining_cal >= 0 else ft.Icons.WARNING_AMBER_ROUNDED,
        size=11,
        color=theme.PRIMARY_LIGHT if remaining_cal >= 0 else theme.DANGER_LIGHT
    )
    badge_text = ft.Text(
        f"{theme.fmt_int(abs(remaining_cal))} kcal {'restantes' if remaining_cal >= 0 else 'excedidas'}",
        size=9.5,
        weight=ft.FontWeight.W_700,
        color=theme.PRIMARY_LIGHT if remaining_cal >= 0 else theme.DANGER_LIGHT
    )
    badge_container = ft.Container(
        content=ft.Row([badge_icon, badge_text], spacing=3, alignment=ft.MainAxisAlignment.CENTER),
        bgcolor=theme.PRIMARY_BG if remaining_cal >= 0 else theme.DANGER_BG,
        padding=ft.Padding(left=7, top=2, right=7, bottom=2),
        border_radius=8,
        margin=ft.Margin(top=2, left=0, right=0, bottom=0)
    )

    progress_ring = ft.Stack(
        controls=[
            ring_progress_control,
            ft.Container(
                content=ft.Column([
                    total_cal_text,
                    target_cal_text,
                    badge_container
                ], alignment=ft.MainAxisAlignment.CENTER, horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=1),
                alignment=ft.Alignment(0, 0),
                width=145,
                height=145,
            )
        ],
        alignment=ft.Alignment(0, 0)
    )

    # Filas de Macronutrientes
    def build_macro_item(name, current_g, target_g, color, light_color):
        ratio = (current_g / target_g) if target_g and target_g > 0 else 0
        pct = int(min(ratio, 1.0) * 100)
        
        cur_text = ft.Text(f"{theme.fmt_int(current_g)}g", size=12.5, weight=ft.FontWeight.W_700, color=theme.TEXT_PRIMARY)
        tgt_text = ft.Text(f"/ {theme.fmt_int(target_g)}g", size=11, color=theme.TEXT_MUTED)
        pct_text = ft.Text(f"{pct}%", size=9.5, weight=ft.FontWeight.W_700, color=light_color)
        pct_box = ft.Container(
            content=pct_text,
            padding=ft.Padding(left=5, top=1, right=5, bottom=1),
            border_radius=6,
            bgcolor=theme.with_opacity(0.12, color),
        )
        bar = ft.ProgressBar(
            value=min(ratio, 1.0),
            color=color,
            bgcolor=theme.SURFACE_CARD,
            height=6,
            border_radius=3
        )
        row = ft.Column([
            ft.Row([
                ft.Row([
                    ft.Container(width=8, height=8, border_radius=4, bgcolor=color),
                    ft.Text(name, size=12.5, weight=ft.FontWeight.W_600, color=theme.TEXT_PRIMARY),
                ], spacing=7),
                ft.Row([cur_text, tgt_text, pct_box], spacing=4)
            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            bar
        ], spacing=4)

        def update_val(new_cur, new_tgt):
            cur_text.value = f"{theme.fmt_int(new_cur)}g"
            tgt_text.value = f"/ {theme.fmt_int(new_tgt)}g"
            r = (new_cur / new_tgt) if new_tgt and new_tgt > 0 else 0
            p = int(min(r, 1.0) * 100)
            pct_text.value = f"{p}%"
            bar.value = min(r, 1.0)

        return {'control': row, 'update': update_val}

    macro_prot_item = build_macro_item("Proteínas", total_prot, t_prot, theme.COLOR_PROTEIN, theme.COLOR_PROTEIN_LIGHT)
    macro_carb_item = build_macro_item("Carbohidratos", total_carb, t_carb, theme.COLOR_CARBS, theme.COLOR_CARBS_LIGHT)
    macro_fat_item = build_macro_item("Grasas", total_fat, t_fat, theme.COLOR_FAT, theme.COLOR_FAT_LIGHT)

    # Alerta de exceso de calorías
    excess_cal = int(total_cal - target_cal) if is_over_cal else 0
    alert_msg = ft.Text(f"Has sobrepasado tu meta por {theme.fmt_int(excess_cal)} kcal hoy.", color=theme.TEXT_SECONDARY, size=11.5)
    alert = ft.Container(
        content=ft.Row([
            ft.Container(
                content=ft.Icon(ft.Icons.WARNING_ROUNDED, color=theme.DANGER_LIGHT, size=20),
                bgcolor=theme.DANGER_BG,
                padding=8,
                border_radius=10,
            ),
            ft.Column([
                ft.Text("Límite calórico superado", color=theme.DANGER_LIGHT, weight=ft.FontWeight.W_700, size=13),
                alert_msg,
            ], spacing=1, expand=True)
        ], spacing=10),
        padding=12,
        border=ft.border.all(1, theme.DANGER),
        border_radius=14,
        bgcolor=theme.DANGER_BG,
        margin=ft.Margin(0, 0, 0, 8),
        visible=is_over_cal
    )

    # -------------------------------------------------------------
    # 4. CALLBACK REACTIVO IN-PLACE (SIN PARPADEO NEGRO NI RE-RENDER)
    # -------------------------------------------------------------
    def on_day_type_change(e):
        selected = day_type_dropdown.value
        if selected == "NONE":
            if on_navigate_profile:
                on_navigate_profile()
            return

        # 1. Guardar preset en la base de datos
        db.set_day_type_preset(pid, selected)

        # 2. Recalcular valores dinámicos basados en el preset configurado
        preset_cfg = db.get_day_preset(selected)
        if not preset_cfg:
            return
            
        new_target_cal = max(1000, int(preset_cfg['target_calories'] - plateau_cut)) if plateau_cut > 0 else int(preset_cfg['target_calories'])

        new_entries = db.get_diary_entries()
        new_total_cal = sum(x['calories'] for x in new_entries)
        new_total_prot = sum(x['protein'] for x in new_entries)
        new_total_carb = sum(x['carbs'] for x in new_entries)
        new_total_fat = sum(x['fat'] for x in new_entries)

        new_remaining_cal = int(new_target_cal - new_total_cal)
        new_is_over = new_total_cal > new_target_cal
        new_progress = min(new_total_cal / new_target_cal, 1.0) if new_target_cal > 0 else 0
        new_cal_color = theme.DANGER if new_is_over else theme.PRIMARY

        new_t_prot = preset_cfg.get('protein_g', 155)
        new_t_fat = preset_cfg.get('fat_g', 70)
        if plateau_cut > 0:
            new_t_carb = max(0, int(round((new_target_cal - (new_t_prot * 4 + new_t_fat * 9)) / 4.0)))
        else:
            new_t_carb = preset_cfg.get('carbs_g', max(0, int(round((new_target_cal - (new_t_prot * 4 + new_t_fat * 9)) / 4.0))))

        # 3. Actualización in-place de propiedades (cero recreación de controles)
        ring_progress_control.value = new_progress
        ring_progress_control.color = new_cal_color
        total_cal_text.value = theme.fmt_int(new_total_cal)
        target_cal_text.value = f"de {theme.fmt_int(new_target_cal)} kcal"

        badge_text.value = f"{theme.fmt_int(abs(new_remaining_cal))} kcal {'restantes' if new_remaining_cal >= 0 else 'excedidas'}"
        badge_container.bgcolor = theme.PRIMARY_BG if new_remaining_cal >= 0 else theme.DANGER_BG
        badge_text.color = theme.PRIMARY_LIGHT if new_remaining_cal >= 0 else theme.DANGER_LIGHT
        badge_icon.name = ft.Icons.BOLT_ROUNDED if new_remaining_cal >= 0 else ft.Icons.WARNING_AMBER_ROUNDED
        badge_icon.color = theme.PRIMARY_LIGHT if new_remaining_cal >= 0 else theme.DANGER_LIGHT

        macro_prot_item['update'](new_total_prot, new_t_prot)
        macro_carb_item['update'](new_total_carb, new_t_carb)
        macro_fat_item['update'](new_total_fat, new_t_fat)

        # Actualizar meta de hidratación reactivamente según actividad del tipo de día + actividades manuales
        updated_prof = db.get_profile(pid)
        cur_manual_extra = sum(a.get('calories_burned', 0) for a in db.get_activities_today() if a.get('category') != 'preset')
        base_water_goal = updated_prof.get('water_goal', water_target) if updated_prof else water_target
        new_water_target = int(round(base_water_goal + cur_manual_extra))
        new_water_progress = min(water_ml / new_water_target, 1.0) if new_water_target > 0 else 0
        new_water_pct = int(new_water_progress * 100)
        water_target_text.value = f"/ {theme.fmt_int(new_water_target)} ml"
        water_pct_text.value = f"{new_water_pct}%"
        water_bar_control.value = new_water_progress

        if new_is_over:
            ex = int(new_total_cal - new_target_cal)
            alert_msg.value = f"Has sobrepasado tu meta por {theme.fmt_int(ex)} kcal hoy."
            alert.visible = True
        else:
            alert.visible = False

        # 4. Feedback en snackbar sobrio
        label = option_labels.get(selected, selected)
        page.snack_bar = theme.create_snackbar(
            content=ft.Text(f"Tipo de día activo: {label}", size=12, color=theme.TEXT_PRIMARY),
            bgcolor=theme.SURFACE_CARD,
            duration=1200
        )
        page.snack_bar.open = True

        # 5. Actualización fluida instantánea
        page.update()

    # Dropdown y Contenedor
    day_type_dropdown = ft.Dropdown(
        value=selected_value,
        options=dropdown_options,
        border=ft.InputBorder.NONE,
        filled=False,
        dense=True,
        bgcolor="#1E293B",
        color=theme.TEXT_PRIMARY,
        text_size=11.5,
        text_style=ft.TextStyle(size=11.5, weight=ft.FontWeight.W_500, color=theme.TEXT_PRIMARY),
        content_padding=ft.Padding(left=0, top=0, right=0, bottom=0),
        select_icon=ft.Icons.EXPAND_MORE_ROUNDED,
        select_icon_enabled_color="#94A3B8",
        select_icon_size=18,
        alignment=ft.Alignment(-1, 0),
        on_change=on_day_type_change,
        expand=True
    )

    day_type_container = ft.Container(
        content=day_type_dropdown,
        bgcolor="#1E293B",
        border_radius=9,
        border=ft.border.all(1, "#334155"),
        padding=ft.Padding(left=12, top=0, right=8, bottom=0),
        height=38,
        alignment=ft.Alignment(-1, 0),
    )

    # -------------------------------------------------------------
    # 5. TARJETA DE MACRONUTRIENTES
    # -------------------------------------------------------------
    macros_section = ft.Container(
        content=ft.Column([
            theme.subheader_text("Macronutrientes"),
            ft.Container(height=2),
            macro_prot_item['control'],
            ft.Container(height=1),
            macro_carb_item['control'],
            ft.Container(height=1),
            macro_fat_item['control'],
        ], spacing=5),
        padding=ft.Padding(left=12, top=9, right=12, bottom=9),
        bgcolor=theme.SURFACE_VARIANT,
        border_radius=14,
        border=ft.border.all(1, theme.SURFACE_BORDER)
    )

    # -------------------------------------------------------------
    # 6. TARJETA HERO PRINCIPAL (BALANCE DIARIO)
    # -------------------------------------------------------------
    hero_card = ft.Container(
        content=ft.Column([
            theme.subheader_text("Balance Diario"),
            ft.Container(height=2),
            day_type_container,
            ft.Container(height=6),
            ft.Row([progress_ring], alignment=ft.MainAxisAlignment.CENTER),
            ft.Container(height=6),
            macros_section
        ]),
        **theme.get_card_style(padding=14)
    )

    # -------------------------------------------------------------
    # 7. WIDGET DE HIDRATACIÓN
    # -------------------------------------------------------------
    water_card = ft.Container(
        content=ft.Column([
            ft.Row([
                ft.Row([
                    ft.Container(
                        content=ft.Icon(ft.Icons.WATER_DROP_ROUNDED, color=theme.COLOR_WATER_LIGHT, size=22),
                        bgcolor=theme.COLOR_WATER_BG,
                        border_radius=12,
                        padding=8,
                        border=ft.border.all(1, theme.with_opacity(0.3, theme.COLOR_WATER_LIGHT))
                    ),
                    ft.Column([
                        ft.Row([
                            theme.subheader_text("Hidratación"),
                            ft.Container(
                                content=water_pct_text,
                                bgcolor=theme.COLOR_WATER_BG,
                                padding=ft.Padding(left=6, top=1, right=6, bottom=1),
                                border_radius=6,
                            )
                        ], spacing=6),
                        ft.Row([
                            ft.Text(theme.fmt_int(water_ml), size=17, weight=ft.FontWeight.W_800, color=theme.TEXT_PRIMARY),
                            water_target_text
                        ], spacing=4)
                    ], spacing=1)
                ], spacing=10),
                ft.IconButton(
                    ft.Icons.CHEVRON_RIGHT_ROUNDED,
                    icon_color=theme.TEXT_MUTED,
                    tooltip="Registrar hidratación",
                    on_click=lambda _: navigate_to_diary("hydration")
                )
            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            ft.Container(height=6),
            water_bar_control,
        ]),
        on_click=lambda _: navigate_to_diary("hydration"),
        **theme.get_card_style(padding=12)
    )

    register_btn = ft.ElevatedButton(
        "Registrar Consumo o Alimento", 
        icon=ft.Icons.ADD_ROUNDED, 
        on_click=lambda _: navigate_to_diary("top"), 
        style=theme.get_button_style(), 
        width=float('inf')
    )

    return ft.Column([
        alert,
        hero_card,
        water_card,
        ft.Container(register_btn, margin=ft.Margin(top=2, left=0, right=0, bottom=6)),
    ], expand=True, scroll=ft.ScrollMode.HIDDEN, spacing=6)
