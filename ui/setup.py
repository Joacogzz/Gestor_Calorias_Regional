import flet as ft
import database as db
import analytics
from ui import theme

def get_setup_view(page: ft.Page, on_finish, on_cancel=None):
    name_input = ft.TextField(
        **theme.get_input_style("Tu Nombre o Alias", ft.Icons.PERSON_ROUNDED),
        expand=True
    )
    
    gender_dropdown = ft.Dropdown(
        options=[ft.dropdown.Option("Hombre"), ft.dropdown.Option("Mujer")],
        value="Hombre",
        expand=True,
        **theme.get_dropdown_style("Sexo Biológico")
    )
    
    age_input = ft.TextField(
        **theme.get_input_style("Edad", ft.Icons.CALENDAR_TODAY_ROUNDED), 
        keyboard_type=ft.KeyboardType.NUMBER,
        value="",
        expand=True
    )
    weight_input = ft.TextField(
        **theme.get_input_style("Peso (kg)", ft.Icons.SCALE_ROUNDED), 
        keyboard_type=ft.KeyboardType.NUMBER,
        value="",
        expand=True
    )
    height_input = ft.TextField(
        **theme.get_input_style("Altura (cm)", ft.Icons.HEIGHT_ROUNDED), 
        keyboard_type=ft.KeyboardType.NUMBER,
        value="",
        expand=True
    )

    activity_dropdown = ft.Dropdown(
        options=[ft.dropdown.Option(opt) for opt in analytics.ACTIVITY_LEVEL_OPTIONS],
        value=analytics.DEFAULT_ACTIVITY_LEVEL,
        **theme.get_dropdown_style("Actividad diaria (sin entrenamiento)")
    )
    
    goal_dropdown = ft.Dropdown(
        options=[
            ft.dropdown.Option("Mantener peso"),
            ft.dropdown.Option("Perder grasa"),
            ft.dropdown.Option("Ganar masa muscular")
        ],
        value="Mantener peso",
        **theme.get_dropdown_style("Objetivo")
    )
    
    # Campo numérico de diferencia calórica diaria (por defecto 300 kcal)
    modifier_input = ft.TextField(
        **theme.get_input_style("Calorías a restar por día (kcal)", ft.Icons.TUNE_ROUNDED),
        value="300",
        keyboard_type=ft.KeyboardType.NUMBER,
    )

    aggressiveness_container = ft.Container(
        content=modifier_input,
        visible=False
    )

    # Vista previa en vivo del cálculo calórico y macros
    preview_cal = ft.Text("— kcal / día", size=17, weight=ft.FontWeight.W_800, color=theme.PRIMARY_LIGHT)
    preview_tdee = ft.Text("Mantenimiento: —", size=11, weight=ft.FontWeight.W_600, color=theme.TEXT_SECONDARY)
    preview_macros = ft.Text("P: —  •  C: —  •  G: —", size=11, weight=ft.FontWeight.W_600, color=theme.TEXT_PRIMARY)
    preview_water = ft.Text("Agua: —", size=11, color=theme.COLOR_WATER_LIGHT)

    preview_card = ft.Container(
        content=ft.Column([
            ft.Row([
                ft.Row([
                    ft.Icon(ft.Icons.INSIGHTS_ROUNDED, size=15, color=theme.PRIMARY_LIGHT),
                    ft.Text("Meta Base", size=12, weight=ft.FontWeight.W_700, color=theme.TEXT_PRIMARY)
                ], spacing=6),
                ft.Container(
                    content=preview_tdee,
                    padding=ft.Padding(left=7, top=2, right=7, bottom=2),
                    border_radius=8,
                    bgcolor=theme.SURFACE_CARD,
                    border=ft.border.all(1, theme.SURFACE_BORDER)
                )
            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            ft.Row([
                preview_cal,
                ft.Row([
                    ft.Icon(ft.Icons.WATER_DROP_ROUNDED, size=13, color=theme.COLOR_WATER_LIGHT),
                    preview_water
                ], spacing=4)
            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN, vertical_alignment=ft.CrossAxisAlignment.CENTER),
            preview_macros,
            ft.Text(
                "Base sin entrenamiento. Luego sumarás tus sesiones en Tipos de Día.",
                size=10,
                color=theme.TEXT_MUTED,
            ),
        ], spacing=6),
        bgcolor=theme.SURFACE_VARIANT,
        padding=12,
        border_radius=14,
        border=ft.border.all(1, theme.SURFACE_BORDER)
    )

    def calculate_plan():
        w = theme.parse_float(weight_input.value)
        h = theme.parse_float(height_input.value)
        a = theme.parse_int(age_input.value)
        g = gender_dropdown.value
        goal = goal_dropdown.value
        
        # Fórmula científica Mifflin-St Jeor
        bmr = analytics.calculate_bmr(g, w, h, a)
        factor = analytics.ACTIVITY_FACTORS.get(activity_dropdown.value, 2655.0 / 1906.25)
        tdee = int(round(bmr * factor))
        
        try:
            mod = theme.parse_int(modifier_input.value)
        except Exception:
            mod = 300
            
        goal_low = str(goal or "").lower()
        is_loss = "perder" in goal_low or "déficit" in goal_low or "deficit" in goal_low
        is_gain = "ganar" in goal_low or "superávit" in goal_low or "superavit" in goal_low

        if is_loss:
            target_cal = max(1000, int(tdee - mod))
        elif is_gain:
            target_cal = int(tdee + mod)
        else:
            target_cal = int(tdee)
            
        macros = analytics.calculate_profile_macros(
            weight_kg=w,
            target_calories=target_cal,
            gender=g,
            activity_level=activity_dropdown.value,
            goal=goal,
        )
        target_prot = macros['protein']
        target_fat = macros['fat']
        target_carbs = macros['carbs']
        water_goal = analytics.calculate_water_goal(
            weight_kg=w,
            gender=g,
            height_cm=h,
            age_years=a,
            activity_level=activity_dropdown.value,
            goal=goal,
            calorie_modifier=mod if (is_loss or is_gain) else 0,
        )
        
        return {
            'w': w, 'h': h, 'a': a, 'g': g, 'goal': goal,
            'tdee': int(tdee), 'target_cal': target_cal,
            'target_prot': target_prot, 'target_carbs': target_carbs,
            'target_fat': target_fat, 'water_goal': water_goal
        }

    def recalculate_preview(e=None):
        goal = goal_dropdown.value
        goal_low = str(goal or "").lower()
        is_loss = "perder" in goal_low or "déficit" in goal_low or "deficit" in goal_low
        is_gain = "ganar" in goal_low or "superávit" in goal_low or "superavit" in goal_low

        if not (is_loss or is_gain):
            aggressiveness_container.visible = False
        else:
            aggressiveness_container.visible = True
            modifier_input.label = (
                "Calorías a restar por día (kcal)" if is_loss else "Calorías a sumar por día (kcal)"
            )
            if (not e or e.control != modifier_input) and (not modifier_input.value or modifier_input.value == "0"):
                modifier_input.value = "300"

        has_data = bool(weight_input.value.strip() and height_input.value.strip() and age_input.value.strip())
        if not has_data:
            preview_cal.value = "— kcal / día"
            preview_tdee.value = "Mantenimiento: —"
            preview_macros.value = "P: —  •  C: —  •  G: —"
            preview_water.value = "Agua: —"
        else:
            try:
                plan = calculate_plan()
                preview_cal.value = f"{theme.fmt_int(plan['target_cal'])} kcal / día"
                preview_tdee.value = f"Mantenimiento: {theme.fmt_int(plan['tdee'])} kcal"
                preview_macros.value = f"P: {theme.fmt_int(plan['target_prot'])}g  •  C: {theme.fmt_int(plan['target_carbs'])}g  •  G: {theme.fmt_int(plan['target_fat'])}g"
                preview_water.value = f"Agua: {theme.fmt_int(plan['water_goal'])} ml"
            except Exception:
                pass
        page.update()

    name_input.on_change = recalculate_preview
    gender_dropdown.on_change = recalculate_preview
    age_input.on_change = recalculate_preview
    weight_input.on_change = recalculate_preview
    height_input.on_change = recalculate_preview
    activity_dropdown.on_change = recalculate_preview
    goal_dropdown.on_change = recalculate_preview
    modifier_input.on_change = recalculate_preview

    def save_setup(e):
        if not (age_input.value.strip() and weight_input.value.strip() and height_input.value.strip()):
            page.snack_bar = theme.create_snackbar(
                content=ft.Text("Por favor, ingresa tu edad, peso y altura.", color="white"), 
                bgcolor=theme.DANGER_BG
            )
            page.snack_bar.open = True
            page.update()
            return

        try:
            plan = calculate_plan()
            goal_low = str(plan['goal'] or "").lower()
            is_adj = any(k in goal_low for k in ("perder", "déficit", "deficit", "ganar", "superávit", "superavit"))
            mod_val = theme.parse_int(modifier_input.value) if is_adj else 0
            if not (10 <= plan['a'] <= 120 and 25 <= plan['w'] <= 300 and 100 <= plan['h'] <= 250 and mod_val >= 0):
                page.snack_bar = theme.create_snackbar(
                    content=ft.Text("Ingresa valores válidos (edad 10-120, peso 25-300 kg, altura 100-250 cm).", color="white"),
                    bgcolor=theme.DANGER_BG
                )
                page.snack_bar.open = True
                page.update()
                return
            db.save_profile(
                name_input.value.strip() or "Usuario",
                plan['g'],
                plan['a'],
                plan['w'],
                plan['h'],
                plan['goal'],
                plan['target_cal'],
                plan['target_prot'],
                plan['target_carbs'],
                plan['target_fat'],
                plan['water_goal'],
                activity_dropdown.value
            )
            
            profiles = db.get_profiles()
            if profiles:
                latest_id = profiles[-1]['id']
                db.set_active_profile_id(latest_id)
            
            on_finish()
                
        except ValueError:
            page.snack_bar = theme.create_snackbar(
                content=ft.Text("Por favor, completa correctamente los campos numéricos.", color="white"), 
                bgcolor=theme.DANGER_BG
            )
            page.snack_bar.open = True
            page.update()

    continue_btn = ft.ElevatedButton(
        "Finalizar y Entrar", 
        icon=ft.Icons.CHECK_CIRCLE_ROUNDED,
        on_click=save_setup, 
        style=theme.get_button_style(), 
        width=float('inf')
    )

    cancel_btn = ft.TextButton(
        "Cancelar",
        icon=ft.Icons.ARROW_BACK_ROUNDED,
        on_click=lambda e: on_cancel(),
        style=ft.ButtonStyle(color=theme.TEXT_SECONDARY),
    ) if on_cancel else None

    card_controls = [
            ft.Container(
                content=ft.Image(
                    src="icon.png",
                    width=64,
                    height=64,
                    fit=ft.ImageFit.CONTAIN,
                    border_radius=16,
                ),
                alignment=ft.Alignment(0, 0),
            ),
            ft.Text("Crea tu Perfil", size=22, weight=ft.FontWeight.W_800, color=theme.TEXT_PRIMARY),
            ft.Text(
                "Ingresa tus datos para calcular tus calorías y nutrientes diarios.", 
                color=theme.TEXT_SECONDARY, 
                size=12, 
                text_align=ft.TextAlign.CENTER
            ),
            ft.Container(height=4),
            name_input,
            ft.Row([gender_dropdown, age_input], spacing=10),
            ft.Row([weight_input, height_input], spacing=10),
            activity_dropdown,
            goal_dropdown,
            aggressiveness_container,
            preview_card,
            ft.Container(height=4),
            continue_btn,
    ]
    if cancel_btn is not None:
        card_controls.append(cancel_btn)

    form_card = ft.Container(
        content=ft.Column(card_controls, horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=11),
        **theme.get_card_style(padding=20),
        width=float('inf')
    )

    setup_container = ft.Container(
        content=ft.Column([
            form_card
        ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, scroll=ft.ScrollMode.HIDDEN),
        padding=16,
        expand=True,
        alignment=ft.Alignment(0, 0),
        opacity=0,
        animate_opacity=ft.Animation(600, "easeOut")
    )
    
    # Calcular vista previa inicial
    try:
        recalculate_preview()
    except Exception:
        pass

    return setup_container
