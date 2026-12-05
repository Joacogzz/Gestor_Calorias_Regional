import flet as ft
import database as db
import analytics
from ui import theme

def get_diary_view(page: ft.Page, navigate_back, scroll_target=None):
    search_input = ft.TextField(
        **theme.get_input_style("Buscar alimento (ej. chipa, mandioca, pollo)", ft.Icons.SEARCH_ROUNDED),
        expand=True
    )
    
    current_filter = "ALL" # ALL, REGIONAL, FAVORITES, RECIPES
    results_list = ft.ListView(expand=True, spacing=8)
    catalog_list_container = theme.fade_scroll_vertical(
        results_list, 
        bg_color=theme.SURFACE_CARD, 
        mask_height=28, 
        height=270
    )
    diary_list = ft.ListView(expand=True, spacing=10)
    
    # -------------------------------------------------------------
    # 1. RENDERIZADO DEL DIARIO DE HOY (AGRUPADO POR COMIDAS)
    # -------------------------------------------------------------
    def render_diary(do_update=True):
        entries = db.get_diary_entries()
        diary_list.controls.clear()
        
        if not entries:
            diary_list.controls.append(
                ft.Container(
                    content=ft.Column([
                        ft.Icon(ft.Icons.NO_FOOD_ROUNDED, size=36, color=theme.TEXT_MUTED),
                        ft.Text("Aún no has registrado alimentos hoy.", color=theme.TEXT_SECONDARY, size=13),
                        ft.Text("Utiliza el catálogo o buscador superior para agregar tu consumo.", color=theme.TEXT_MUTED, size=11),
                    ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=4),
                    padding=20,
                    alignment=ft.Alignment(0, 0)
                )
            )
            if do_update:
                page.update()
            return
            
        grouped = {
            "Desayuno": {"icon": ft.Icons.WB_SUNNY_ROUNDED, "color": theme.COLOR_CARBS, "items": []},
            "Almuerzo": {"icon": ft.Icons.SUNNY, "color": theme.PRIMARY, "items": []},
            "Cena": {"icon": ft.Icons.NIGHTLIGHT_ROUNDED, "color": theme.COLOR_PROTEIN, "items": []},
            "Snack": {"icon": ft.Icons.COOKIE_ROUNDED, "color": theme.SECONDARY, "items": []}
        }
        
        for e in entries:
            m = e.get('meal_type', 'Snack')
            if m not in grouped:
                grouped[m] = {"icon": ft.Icons.RESTAURANT_ROUNDED, "color": theme.PRIMARY, "items": []}
            grouped[m]["items"].append(e)
            
        for meal_name, data in grouped.items():
            items = data["items"]
            if not items:
                continue
            meal_cals = sum(i['calories'] for i in items)
            
            # Cabecera de grupo de comida
            diary_list.controls.append(
                ft.Container(
                    content=ft.Row([
                        ft.Row([
                            ft.Icon(data["icon"], size=16, color=data["color"]),
                            ft.Text(meal_name, size=14, weight=ft.FontWeight.W_700, color=theme.TEXT_PRIMARY),
                        ], spacing=6),
                        theme.badge(f"{theme.fmt_int(meal_cals)} kcal", icon=ft.Icons.BOLT_ROUNDED, bg_color=theme.SURFACE_VARIANT, text_color=theme.PRIMARY_LIGHT, font_size=10)
                    ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                    padding=ft.Padding(left=4, top=6, right=4, bottom=2)
                )
            )
            
            # Tarjetas de alimentos consumidos (Layout de 2 niveles desahogado)
            for e in items:
                food_name_lower = e['food_name'].lower()
                f_ref = db.get_food_by_id(e.get('food_id'))
                is_recipe_entry = (f_ref is not None and f_ref.get('is_recipe', 0) == 1)
                is_portion_unit = is_recipe_entry or ("porción" in food_name_lower or "porciones" in food_name_lower)
                is_liquid = (not is_portion_unit) and any(w in food_name_lower for w in ['aceite', 'leche', 'yogur', 'salsa', 'jugo', 'agua', 'miel', 'crema'])
                
                if is_portion_unit:
                    portions_val = e['amount_g'] / 100.0
                    unit_word = "porción" if abs(portions_val - 1.0) < 1e-6 else "porciones"
                    amount_str = f"{theme.fmt_dec(portions_val, 2, strip_zeros=True)} {unit_word}"
                elif is_liquid:
                    amount_str = f"{theme.fmt_dec(e['amount_g'], 1, strip_zeros=True)} ml"
                else:
                    amount_str = f"{theme.fmt_dec(e['amount_g'], 1, strip_zeros=True)} g"
                
                diary_list.controls.append(
                    ft.Container(
                        content=ft.Column([
                            # Nivel 1: Título y acciones
                            ft.Row([
                                ft.Text(e['food_name'], size=13, weight=ft.FontWeight.W_600, color=theme.TEXT_PRIMARY, expand=True),
                                ft.Row([
                                    ft.IconButton(
                                        ft.Icons.EDIT_ROUNDED, 
                                        icon_size=16, 
                                        icon_color=theme.PRIMARY_LIGHT, 
                                        tooltip="Modificar cantidad",
                                        on_click=lambda ev, entry=e: open_edit_dialog(entry)
                                    ),
                                    ft.IconButton(
                                        ft.Icons.DELETE_OUTLINE_ROUNDED, 
                                        icon_size=16, 
                                        icon_color=theme.DANGER_LIGHT, 
                                        tooltip="Eliminar",
                                        on_click=lambda ev, eid=e['id']: delete_entry(eid)
                                    )
                                ], spacing=0)
                            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                            
                            # Nivel 2: Métricas sin amontonamiento
                            ft.Row([
                                ft.Container(
                                    content=ft.Text(amount_str, size=11, color=theme.TEXT_SECONDARY, weight=ft.FontWeight.W_500),
                                    bgcolor=theme.SURFACE_CARD,
                                    padding=ft.Padding(left=6, top=2, right=6, bottom=2),
                                    border_radius=6,
                                ),
                                ft.Text(f"{theme.fmt_int(e['calories'])} kcal", size=11, weight=ft.FontWeight.W_700, color=theme.PRIMARY_LIGHT),
                                ft.Text("•", size=10, color=theme.TEXT_MUTED),
                                ft.Text(f"P: {theme.fmt_int(e['protein'])}g", size=10, color=theme.COLOR_PROTEIN_LIGHT, weight=ft.FontWeight.W_600),
                                ft.Text(f"C: {theme.fmt_int(e['carbs'])}g", size=10, color=theme.COLOR_CARBS_LIGHT, weight=ft.FontWeight.W_600),
                                ft.Text(f"G: {theme.fmt_int(e['fat'])}g", size=10, color=theme.COLOR_FAT_LIGHT, weight=ft.FontWeight.W_600),
                            ], spacing=6, vertical_alignment=ft.CrossAxisAlignment.CENTER)
                        ], spacing=3),
                        padding=ft.Padding(left=12, top=8, right=8, bottom=8),
                        bgcolor=theme.SURFACE_VARIANT,
                        border_radius=12,
                        border=ft.border.all(1, theme.SURFACE_BORDER),
                    )
                )
        diary_list.controls.append(ft.Container(height=24))
        if do_update:
            page.update()

    def delete_entry(entry_id):
        db.delete_diary_entry(entry_id)
        render_diary()
        page.snack_bar = theme.create_snackbar(
            content=ft.Row([
                ft.Icon(ft.Icons.DELETE_SWEEP_ROUNDED, color=theme.DANGER_LIGHT, size=18),
                ft.Text("Alimento eliminado del registro.", size=13, color=theme.TEXT_PRIMARY)
            ], spacing=8),
            bgcolor=theme.SURFACE_CARD,
            duration=2500
        )
        page.snack_bar.open = True
        page.update()

    catalog_count_badge = ft.Text("46 disponibles", size=11, color=theme.TEXT_MUTED)

    # -------------------------------------------------------------
    # 2. BÚSQUEDA Y FILTRADO CON CATÁLOGO COMPLETO
    # -------------------------------------------------------------
    def search_click(e=None, do_update=True):
        query = (search_input.value or "").strip()
        results = db.search_foods(query=query, limit=100, filter_type=current_filter)
            
        results_list.controls.clear()
        
        if query:
            catalog_count_badge.value = f"{len(results)} encontrados"
        else:
            catalog_count_badge.value = f"{len(results)} disponibles"
        
        if not results:
            if hasattr(results_list, "_fade_top_mask") and getattr(results_list._fade_top_mask, "page", None):
                results_list._fade_top_mask.opacity = 0.0
                results_list._fade_bottom_mask.opacity = 0.0
                results_list._fade_top_mask.update()
                results_list._fade_bottom_mask.update()
            results_list.controls.append(
                ft.Container(
                    content=ft.Column([
                        ft.Icon(ft.Icons.SEARCH_OFF_ROUNDED, size=32, color=theme.TEXT_MUTED),
                        ft.Text("No se encontraron alimentos.", color=theme.TEXT_SECONDARY, size=12),
                        ft.ElevatedButton(
                            "Crear Alimento Personalizado", 
                            icon=ft.Icons.ADD_ROUNDED, 
                            on_click=open_custom_food_dialog, 
                            style=theme.get_button_style()
                        )
                    ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=6),
                    padding=16,
                    alignment=ft.Alignment(0, 0)
                )
            )
            if do_update:
                page.update()
            return
            
        for f in results:
            fav_icon = ft.Icons.STAR_ROUNDED if f['is_favorite'] else ft.Icons.STAR_BORDER_ROUNDED
            fav_color = theme.COLOR_CARBS if f['is_favorite'] else theme.TEXT_MUTED
            is_regional = f.get('is_regional', 0) == 1
            is_recipe = f.get('is_recipe', 0) == 1
            
            # Badges distintivos
            badges_row = []
            if is_regional:
                badges_row.append(theme.regional_badge())
            elif is_recipe:
                badges_row.append(theme.recipe_badge())
                
            # Tarjeta de 2 niveles: evita colisión entre macros y botón "Agregar"
            results_list.controls.append(
                ft.Container(
                    content=ft.Column([
                        # Nivel 1: Nombre + Badges a la izquierda, Favorito y Agregar a la derecha
                        ft.Row([
                            ft.Row([
                                ft.Text(f['name'], size=13.5, weight=ft.FontWeight.W_700, color=theme.TEXT_PRIMARY),
                            ] + badges_row, spacing=6, wrap=True, expand=True),
                            ft.Row([
                                ft.IconButton(
                                    fav_icon, 
                                    icon_color=fav_color, 
                                    icon_size=20,
                                    tooltip="Favorito",
                                    on_click=lambda ev, fid=f['id'], fav=f['is_favorite']: toggle_fav(fid, fav)
                                ),
                                ft.Container(
                                    content=ft.Row([
                                        ft.Icon(ft.Icons.ADD_ROUNDED, size=14, color="#FFFFFF"),
                                        ft.Text("Agregar", size=11, weight=ft.FontWeight.W_700, color="#FFFFFF")
                                    ], spacing=3, alignment=ft.MainAxisAlignment.CENTER),
                                    bgcolor=theme.PRIMARY,
                                    border_radius=8,
                                    padding=ft.Padding(left=8, top=6, right=10, bottom=6),
                                    on_click=lambda ev, f_data=f: open_add_dialog(f_data),
                                )
                            ], spacing=2)
                        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                        
                        # Nivel 2: Calorías y Macronutrientes con ancho completo garantizado
                        ft.Row([
                            ft.Container(
                                content=ft.Text(
                                    f"{theme.fmt_int(f['calories_per_100g'])} kcal / {'porción' if is_recipe else '100g'}",
                                    size=11,
                                    weight=ft.FontWeight.W_700,
                                    color=theme.PRIMARY_LIGHT,
                                ),
                                bgcolor=theme.PRIMARY_BG,
                                padding=ft.Padding(left=6, top=2, right=6, bottom=2),
                                border_radius=6,
                            ),
                            ft.Text("•", size=10, color=theme.TEXT_MUTED),
                            ft.Text(f"P: {theme.fmt_int(f['protein_per_100g'])}g", size=11, color=theme.COLOR_PROTEIN_LIGHT, weight=ft.FontWeight.W_600),
                            ft.Text(f"C: {theme.fmt_int(f['carbs_per_100g'])}g", size=11, color=theme.COLOR_CARBS_LIGHT, weight=ft.FontWeight.W_600),
                            ft.Text(f"G: {theme.fmt_int(f['fat_per_100g'])}g", size=11, color=theme.COLOR_FAT_LIGHT, weight=ft.FontWeight.W_600),
                        ], spacing=6, vertical_alignment=ft.CrossAxisAlignment.CENTER)
                    ], spacing=6),
                    padding=ft.Padding(left=12, top=10, right=10, bottom=10),
                    bgcolor=theme.SURFACE_VARIANT,
                    border_radius=12,
                    border=ft.border.all(1, theme.SURFACE_BORDER_ACTIVE if is_regional else theme.SURFACE_BORDER),
                )
            )
        results_list.controls.append(ft.Container(height=24))
        if hasattr(results_list, "_fade_top_mask") and getattr(results_list._fade_top_mask, "page", None):
            results_list._fade_top_mask.opacity = 0.0
            results_list._fade_bottom_mask.opacity = 1.0 if len(results) > 2 else 0.0
            results_list._fade_top_mask.update()
            results_list._fade_bottom_mask.update()
        if do_update:
            page.update()

    def toggle_fav(food_id, is_favorite):
        db.toggle_favorite(food_id, 0 if is_favorite else 1)
        search_click(None)

    def set_filter(f_name):
        nonlocal current_filter
        current_filter = f_name
        update_filter_chips()
        search_click(None)

    # Botones tipo chips para filtrado rápido
    btn_all = ft.Container(
        content=ft.Text("Todos", size=11, weight=ft.FontWeight.W_600, color=theme.TEXT_PRIMARY),
        bgcolor=theme.PRIMARY_BG,
        padding=ft.Padding(left=12, top=6, right=12, bottom=6),
        border_radius=20,
        border=ft.border.all(1, theme.PRIMARY),
        on_click=lambda _: set_filter("ALL"),
        animate=theme.STANDARD_ANIMATION,
    )
    
    btn_regional = ft.Container(
        content=ft.Row([
            ft.Icon(ft.Icons.LOCATION_ON_ROUNDED, size=12, color=theme.PRIMARY_LIGHT),
            ft.Text("Regionales", size=11, weight=ft.FontWeight.W_600, color=theme.TEXT_PRIMARY)
        ], spacing=4),
        bgcolor=theme.SURFACE_VARIANT,
        padding=ft.Padding(left=12, top=6, right=12, bottom=6),
        border_radius=20,
        border=ft.border.all(1, theme.SURFACE_BORDER),
        on_click=lambda _: set_filter("REGIONAL"),
        animate=theme.STANDARD_ANIMATION,
    )

    btn_basic = ft.Container(
        content=ft.Row([
            ft.Icon(ft.Icons.RESTAURANT_ROUNDED, size=12, color=theme.COLOR_PROTEIN_LIGHT),
            ft.Text("Básicos", size=11, weight=ft.FontWeight.W_600, color=theme.TEXT_PRIMARY)
        ], spacing=4),
        bgcolor=theme.SURFACE_VARIANT,
        padding=ft.Padding(left=12, top=6, right=12, bottom=6),
        border_radius=20,
        border=ft.border.all(1, theme.SURFACE_BORDER),
        on_click=lambda _: set_filter("BASIC"),
        animate=theme.STANDARD_ANIMATION,
    )

    btn_fav = ft.Container(
        content=ft.Row([
            ft.Icon(ft.Icons.STAR_ROUNDED, size=12, color=theme.COLOR_CARBS_LIGHT),
            ft.Text("Favoritos", size=11, weight=ft.FontWeight.W_600, color=theme.TEXT_PRIMARY)
        ], spacing=4),
        bgcolor=theme.SURFACE_VARIANT,
        padding=ft.Padding(left=12, top=6, right=12, bottom=6),
        border_radius=20,
        border=ft.border.all(1, theme.SURFACE_BORDER),
        on_click=lambda _: set_filter("FAVORITES"),
        animate=theme.STANDARD_ANIMATION,
    )

    btn_rec = ft.Container(
        content=ft.Row([
            ft.Icon(ft.Icons.MENU_BOOK_ROUNDED, size=12, color="#F472B6"),
            ft.Text("Recetas", size=11, weight=ft.FontWeight.W_600, color=theme.TEXT_PRIMARY)
        ], spacing=4),
        bgcolor=theme.SURFACE_VARIANT,
        padding=ft.Padding(left=12, top=6, right=12, bottom=6),
        border_radius=20,
        border=ft.border.all(1, theme.SURFACE_BORDER),
        on_click=lambda _: set_filter("RECIPES"),
        animate=theme.STANDARD_ANIMATION,
    )

    def update_filter_chips():
        for b, name in [(btn_all, "ALL"), (btn_regional, "REGIONAL"), (btn_basic, "BASIC"), (btn_fav, "FAVORITES"), (btn_rec, "RECIPES")]:
            if current_filter == name:
                b.bgcolor = theme.PRIMARY_BG
                b.border = ft.border.all(1, theme.PRIMARY)
            else:
                b.bgcolor = theme.SURFACE_VARIANT
                b.border = ft.border.all(1, theme.SURFACE_BORDER)
        page.update()

    filter_chips_row = ft.Row([btn_all, btn_regional, btn_basic, btn_fav, btn_rec], spacing=8, scroll=ft.ScrollMode.HIDDEN)
    filter_chips_container = theme.fade_scroll_horizontal(filter_chips_row, bg_color=theme.SURFACE_CARD, mask_width=30)

    # -------------------------------------------------------------
    # 3. DIÁLOGO CREAR ALIMENTO MANUAL
    # -------------------------------------------------------------
    def open_custom_food_dialog(e):
        name_input = ft.TextField(**theme.get_input_style("Nombre del Alimento", ft.Icons.FASTFOOD_ROUNDED))
        cal_input = ft.TextField(**theme.get_input_style("Kcal (por 100g)", ft.Icons.LOCAL_FIRE_DEPARTMENT_ROUNDED), keyboard_type=ft.KeyboardType.NUMBER)
        prot_input = ft.TextField(**theme.get_input_style("Proteínas (g)", ft.Icons.FITNESS_CENTER_ROUNDED), keyboard_type=ft.KeyboardType.NUMBER)
        carb_input = ft.TextField(**theme.get_input_style("Carbohidratos (g)", ft.Icons.GRAIN_ROUNDED), keyboard_type=ft.KeyboardType.NUMBER)
        fat_input = ft.TextField(**theme.get_input_style("Grasas (g)", ft.Icons.OPACITY_ROUNDED), keyboard_type=ft.KeyboardType.NUMBER)
        
        def close_dlg(ev=None):
            if hasattr(page, "close"):
                page.close(dlg)
            else:
                dlg.open = False
                if dlg in page.overlay:
                    page.overlay.remove(dlg)
                page.update()

        def save_custom(ev):
            food_name = (name_input.value or "").strip()
            if not food_name:
                name_input.error_text = "Ingresa el nombre del alimento"
                page.update()
                return
            name_input.error_text = None
            try:
                cal_v = theme.parse_float(cal_input.value)
                prot_v = theme.parse_float(prot_input.value)
                carb_v = theme.parse_float(carb_input.value)
                fat_v = theme.parse_float(fat_input.value)
                if min(cal_v, prot_v, carb_v, fat_v) < 0:
                    raise ValueError("Negativo")
                db.add_custom_food(food_name, cal_v, prot_v, carb_v, fat_v)
                close_dlg()
                search_input.value = food_name
                search_click(None)
                page.snack_bar = theme.create_snackbar(
                    content=ft.Text(f"Alimento '{food_name}' creado correctamente."),
                    bgcolor=theme.SURFACE_CARD
                )
                page.snack_bar.open = True
                page.update()
            except ValueError:
                cal_input.error_text = "Ingresa números válidos (>= 0)"
                page.update()

        dlg = ft.AlertDialog(
            title=ft.Row([
                ft.Icon(ft.Icons.ADD_CIRCLE_OUTLINE_ROUNDED, color=theme.PRIMARY),
                ft.Text("Nuevo Alimento", size=17, weight=ft.FontWeight.W_700, color=theme.TEXT_PRIMARY, expand=True)
            ], spacing=8),
            content=ft.Column([
                name_input, cal_input, prot_input, carb_input, fat_input
            ], tight=True, spacing=10),
            actions=[
                ft.TextButton("Cancelar", on_click=close_dlg),
                ft.ElevatedButton("Guardar Alimento", on_click=save_custom, style=theme.get_button_style()),
            ],
            bgcolor=theme.SURFACE_CARD,
        )
        if hasattr(page, "open"):
            page.open(dlg)
        else:
            if dlg not in page.overlay:
                page.overlay.append(dlg)
            dlg.open = True
            page.update()

    # -------------------------------------------------------------
    # 4. DIÁLOGO AGREGAR / EDITAR ALIMENTO CON PREVISUALIZACIÓN VIVA
    # -------------------------------------------------------------
    def open_add_dialog(f_data, edit_entry=None):
        is_recipe = f_data.get('is_recipe', 0) == 1
        is_liquid = any(word in f_data['name'].lower() for word in ['aceite', 'leche', 'yogur', 'salsa', 'jugo', 'agua', 'miel', 'crema']) and not is_recipe
        unit = "ml" if is_liquid else "g"
        
        if is_recipe:
            base_measure = "Porciones"
            options = [ft.dropdown.Option("Porciones")]
            icon = ft.Icons.PIE_CHART_ROUNDED
            default_val = theme.fmt_dec(edit_entry['amount_g'] / 100.0, 2, strip_zeros=True) if edit_entry else "1"
        else:
            base_measure = "Mililitros" if is_liquid else "Gramos"
            options = [
                ft.dropdown.Option(base_measure),
                ft.dropdown.Option(f"Porción (~100{unit})"),
                ft.dropdown.Option(f"Cucharada (~15{unit})"),
                ft.dropdown.Option(f"Taza (~200{unit})")
            ]
            icon = ft.Icons.WATER_DROP_ROUNDED if is_liquid else ft.Icons.SCALE_ROUNDED
            default_val = theme.fmt_dec(edit_entry['amount_g'], 1, strip_zeros=True) if edit_entry else "100"
            
        amount_input = ft.TextField(
            **theme.get_input_style("Cantidad", icon), 
            keyboard_type=ft.KeyboardType.NUMBER, 
            value=default_val
        )
        
        measure_dropdown = ft.Dropdown(
            options=options,
            value=base_measure,
            **theme.get_dropdown_style("Medida")
        )
        
        meal_dropdown = ft.Dropdown(
            options=[
                ft.dropdown.Option("Desayuno"),
                ft.dropdown.Option("Almuerzo"),
                ft.dropdown.Option("Cena"),
                ft.dropdown.Option("Snack")
            ],
            value=edit_entry.get('meal_type', 'Almuerzo') if edit_entry else 'Almuerzo',
            **theme.get_dropdown_style("Momento de Consumo")
        )

        preview_cals = ft.Text("0 kcal", size=12, weight=ft.FontWeight.W_700, color=theme.PRIMARY_LIGHT)
        preview_macros = ft.Text("P: 0g • C: 0g • G: 0g", size=11, color=theme.TEXT_SECONDARY)

        def recalculate_preview(ev=None):
            try:
                val = theme.parse_float(amount_input.value)
                m = measure_dropdown.value
                if is_recipe:
                    g = val * 100
                else:
                    g = val
                    if m.startswith("Porción"): g = val * 100
                    if m.startswith("Cucharada"): g = val * 15
                    if m.startswith("Taza"): g = val * 200
                factor = g / 100.0
                c = theme.fmt_int(f_data['calories_per_100g'] * factor)
                p = theme.fmt_int(f_data['protein_per_100g'] * factor)
                cb = theme.fmt_int(f_data['carbs_per_100g'] * factor)
                ft_val = theme.fmt_int(f_data['fat_per_100g'] * factor)
                preview_cals.value = f"{c} kcal"
                preview_macros.value = f"P: {p}g • C: {cb}g • G: {ft_val}g"
            except Exception:
                preview_cals.value = "—"
                preview_macros.value = ""
            page.update()

        amount_input.on_change = recalculate_preview
        measure_dropdown.on_change = recalculate_preview
        recalculate_preview()
        
        def confirm_add(e):
            try:
                val = theme.parse_float(amount_input.value)
                if val <= 0:
                    amount_input.error_text = "Ingresa una cantidad mayor a 0"
                    page.update()
                    return
                m = measure_dropdown.value
                
                if is_recipe:
                    g = val * 100
                else:
                    g = val
                    if m.startswith("Porción"): g = val * 100
                    if m.startswith("Cucharada"): g = val * 15
                    if m.startswith("Taza"): g = val * 200
                
                factor = g / 100.0
                cal = f_data['calories_per_100g'] * factor
                prot = f_data['protein_per_100g'] * factor
                carb = f_data['carbs_per_100g'] * factor
                fat = f_data['fat_per_100g'] * factor
                
                if edit_entry:
                    db.update_diary_entry(edit_entry['id'], g, cal, prot, carb, fat, meal_dropdown.value)
                    msg = f"Registro de {f_data['name']} actualizado."
                else:
                    db.add_diary_entry(f_data['id'], f_data['name'], g, cal, prot, carb, fat, meal_dropdown.value)
                    msg = f"¡{f_data['name']} agregado al diario!"
                    
                close_dlg()
                render_diary()
                page.snack_bar = theme.create_snackbar(
                    content=ft.Row([
                        ft.Icon(ft.Icons.CHECK_CIRCLE_ROUNDED, color=theme.PRIMARY_LIGHT, size=18),
                        ft.Text(msg, size=13, color=theme.TEXT_PRIMARY)
                    ], spacing=8),
                    bgcolor=theme.SURFACE_CARD,
                    duration=2500
                )
                page.snack_bar.open = True
                page.update()
            except ValueError:
                amount_input.error_text = "Ingresa un número válido"
                page.update()

        def close_dlg(ev=None):
            if hasattr(page, "close"):
                page.close(dlg)
            else:
                dlg.open = False
                if dlg in page.overlay:
                    page.overlay.remove(dlg)
                page.update()
            
        dlg = ft.AlertDialog(
            title=ft.Row([
                ft.Icon(ft.Icons.RESTAURANT_ROUNDED, color=theme.PRIMARY_LIGHT, size=20),
                ft.Text(
                    f"{'Modificar' if edit_entry else 'Registrar'} {f_data['name']}", 
                    size=15, 
                    weight=ft.FontWeight.W_700, 
                    color=theme.TEXT_PRIMARY,
                    expand=True,
                    max_lines=2,
                    overflow=ft.TextOverflow.ELLIPSIS
                )
            ], spacing=8),
            content=ft.Container(
                content=ft.Column([
                    amount_input,
                    measure_dropdown,
                    meal_dropdown,
                    ft.Container(
                        content=ft.Row([
                            ft.Row([
                                ft.Icon(ft.Icons.LOCAL_FIRE_DEPARTMENT_ROUNDED, size=15, color=theme.PRIMARY_LIGHT),
                                preview_cals
                            ], spacing=4),
                            preview_macros
                        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                        bgcolor=theme.SURFACE_VARIANT,
                        padding=ft.Padding(left=12, top=10, right=12, bottom=10),
                        border_radius=10,
                        border=ft.border.all(1, theme.SURFACE_BORDER),
                        height=44
                    )
                ], tight=True, spacing=12),
                width=320
            ),
            actions=[
                ft.TextButton("Cancelar", on_click=close_dlg),
                ft.ElevatedButton("Confirmar", on_click=confirm_add, style=theme.get_button_style()),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
            bgcolor=theme.SURFACE_CARD,
        )
        if hasattr(page, "open"):
            page.open(dlg)
        else:
            if dlg not in page.overlay:
                page.overlay.append(dlg)
            dlg.open = True
            page.update()

    def open_edit_dialog(entry):
        food_match = db.get_food_by_id(entry.get('food_id'))
        if not food_match:
            results = db.search_foods(entry['food_name'], limit=20)
            exact = [r for r in results if r['name'] == entry['food_name']]
            food_match = exact[0] if exact else (results[0] if results else None)
        if food_match:
            open_add_dialog(food_match, edit_entry=entry)
        else:
            page.snack_bar = theme.create_snackbar(ft.Text("Alimento original no encontrado."), bgcolor=theme.DANGER_BG)
            page.snack_bar.open = True
            page.update()

    search_input.on_change = search_click
    search_input.on_submit = search_click
    
    # Carga inicial inmediata de los alimentos más relevantes sin render redundante
    search_click(None, do_update=False)
    render_diary(do_update=False)

    # -------------------------------------------------------------
    # 5. WIDGET DE HIDRATACIÓN (REGISTRO EN DIARIO)
    # -------------------------------------------------------------
    def get_effective_water_target():
        curr_prof = db.get_profile() or {}
        extra_kcal = sum(a.get('calories_burned', 0) for a in db.get_activities_today() if a.get('category') != 'preset')
        return int(round(curr_prof.get('water_goal', 2000) + extra_kcal))

    water_target = get_effective_water_target()
    water_ml = db.get_water_today()
    water_progress = min(water_ml / water_target, 1.0) if water_target > 0 else 0
    water_pct = int(water_progress * 100)

    water_ml_text = ft.Text(theme.fmt_int(water_ml), size=16, weight=ft.FontWeight.W_800, color=theme.TEXT_PRIMARY)
    water_target_text = ft.Text(f"/ {theme.fmt_int(water_target)} ml", size=12, color=theme.TEXT_SECONDARY)
    water_badge_text = ft.Text(f"{water_pct}%", size=11, weight=ft.FontWeight.W_700, color=theme.COLOR_WATER_LIGHT)
    water_progress_bar = ft.ProgressBar(
        value=water_progress, 
        color=theme.COLOR_WATER, 
        bgcolor=theme.SURFACE_VARIANT, 
        height=8, 
        border_radius=5
    )

    water_input = ft.TextField(
        hint_text="Cantidad en ml (ej: 250)",
        keyboard_type=ft.KeyboardType.NUMBER,
        border_radius=12,
        filled=True,
        fill_color=theme.SURFACE_VARIANT,
        border_color=theme.SURFACE_BORDER,
        focused_border_color=theme.COLOR_WATER,
        color=theme.TEXT_PRIMARY,
        content_padding=ft.Padding(left=12, top=10, right=12, bottom=10),
        dense=True,
        expand=True,
    )

    def update_water_ui():
        nonlocal water_ml, water_target, water_progress, water_pct
        water_ml = db.get_water_today()
        water_target = get_effective_water_target()
        water_progress = min(water_ml / water_target, 1.0) if water_target > 0 else 0
        water_pct = int(water_progress * 100)
        water_ml_text.value = theme.fmt_int(water_ml)
        water_target_text.value = f"/ {theme.fmt_int(water_target)} ml"
        water_badge_text.value = f"{water_pct}%"
        water_progress_bar.value = water_progress
        if getattr(water_card, "page", None):
            water_card.update()

    def submit_water(e=None):
        try:
            val = theme.parse_int(water_input.value)
            if val > 0:
                db.add_water(val)
                water_input.value = ""
                update_water_ui()
                page.snack_bar = theme.create_snackbar(
                    content=ft.Row([
                        ft.Icon(ft.Icons.CHECK_CIRCLE_ROUNDED, color=theme.COLOR_WATER_LIGHT, size=16),
                        ft.Text(f"+{theme.fmt_int(val)} ml de agua registrados.", size=12, color=theme.TEXT_PRIMARY)
                    ], spacing=6),
                    bgcolor=theme.SURFACE_CARD,
                    duration=2000
                )
                page.snack_bar.open = True
                page.update()
        except Exception:
            pass

    def subtract_water(e=None):
        try:
            raw = water_input.value.strip()
            removed_val = 0
            if raw:
                val = theme.parse_int(raw)
                if val > 0:
                    removed_val = db.subtract_water(val)
                    water_input.value = ""
            else:
                deleted = db.delete_last_water_entry()
                if deleted > 0:
                    removed_val = deleted

            update_water_ui()
            if removed_val > 0:
                page.snack_bar = theme.create_snackbar(
                    content=ft.Row([
                        ft.Icon(ft.Icons.REMOVE_CIRCLE_OUTLINE_ROUNDED, color=theme.DANGER_LIGHT, size=16),
                        ft.Text(f"Se restaron {theme.fmt_int(removed_val)} ml de agua.", size=12, color=theme.TEXT_PRIMARY)
                    ], spacing=6),
                    bgcolor=theme.SURFACE_CARD,
                    duration=2000
                )
                page.snack_bar.open = True
                page.update()
        except Exception:
            pass

    water_input.on_submit = submit_water

    water_card = ft.Container(
        key="water_card",
        content=ft.Column([
            ft.Row([
                ft.Row([
                    ft.Container(
                        content=ft.Icon(ft.Icons.WATER_DROP_ROUNDED, color=theme.COLOR_WATER_LIGHT, size=20),
                        bgcolor=theme.COLOR_WATER_BG,
                        border_radius=10,
                        padding=8,
                        border=ft.border.all(1, theme.with_opacity(0.3, theme.COLOR_WATER_LIGHT))
                    ),
                    ft.Column([
                        ft.Row([
                            theme.subheader_text("Hidratación"),
                            ft.Container(
                                content=water_badge_text,
                                bgcolor=theme.COLOR_WATER_BG,
                                padding=ft.Padding(left=6, top=2, right=6, bottom=2),
                                border_radius=6,
                            )
                        ], spacing=6),
                        ft.Row([
                            water_ml_text,
                            water_target_text
                        ], spacing=4)
                    ], spacing=2)
                ], spacing=10),
            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            ft.Container(height=4),
            water_progress_bar,
            ft.Container(height=8),
            ft.Row([
                water_input,
                ft.ElevatedButton(
                    "Registrar",
                    icon=ft.Icons.ADD_ROUNDED,
                    on_click=submit_water,
                    style=ft.ButtonStyle(
                        color="white",
                        bgcolor=theme.COLOR_WATER,
                        shape=ft.RoundedRectangleBorder(radius=12),
                        padding=ft.Padding(left=12, top=10, right=12, bottom=10)
                    )
                ),
                ft.IconButton(
                    ft.Icons.REMOVE_ROUNDED,
                    icon_color=theme.DANGER_LIGHT,
                    bgcolor=theme.SURFACE_VARIANT,
                    tooltip="Restar último registro o cantidad escrita",
                    on_click=subtract_water,
                )
            ], spacing=6)
        ]),
        **theme.get_card_style(padding=14)
    )

    # -------------------------------------------------------------
    # 5. DIÁLOGO MODAL INTERACTIVO DE ACTIVIDAD Y MINUTOS EXACTOS
    # -------------------------------------------------------------
    def open_activity_dialog(e=None):
        prof = db.get_profile()
        w_kg = float(prof.get('weight', 70.0)) if prof else 70.0
        
        current_act = {"type": "caminata"}
        
        ACT_METS = {
            "caminata": {"name": "Caminata", "met": analytics.MET_WALKING, "category": "walk", "icon": ft.Icons.DIRECTIONS_WALK_ROUNDED, "key": "walk_custom"},
            "bici": {"name": "Bici", "met": analytics.MET_BIKE_MODERATE, "category": "cardio", "icon": ft.Icons.DIRECTIONS_BIKE_ROUNDED, "key": "bike_custom"},
            "pesas": {"name": "Pesas", "met": analytics.MET_STRENGTH_TRAINING, "category": "strength", "icon": ft.Icons.FITNESS_CENTER_ROUNDED, "key": "weights_custom"}
        }

        preview_cals_text = ft.Text("+79 kcal", size=13, weight=ft.FontWeight.W_800, color=theme.PRIMARY_LIGHT)

        minutes_input = ft.TextField(
            value="15",
            keyboard_type=ft.KeyboardType.NUMBER,
            border=ft.InputBorder.NONE,
            dense=True,
            color=theme.TEXT_PRIMARY,
            text_size=12.5,
            content_padding=ft.Padding(left=4, top=0, right=4, bottom=0),
            text_align=ft.TextAlign.CENTER,
            suffix_text="min",
            suffix_style=ft.TextStyle(size=11, color=theme.TEXT_MUTED)
        )

        minutes_box = ft.Container(
            content=minutes_input,
            width=86,
            height=32,
            bgcolor="#1E293B",
            border=ft.border.all(1, "#334155"),
            border_radius=8,
            alignment=ft.Alignment(0, 0),
            padding=0
        )

        def on_input_focus(e):
            minutes_box.border = ft.border.all(1, theme.PRIMARY)
            if getattr(minutes_box, "page", None):
                minutes_box.update()

        def on_input_blur(e):
            minutes_box.border = ft.border.all(1, "#334155")
            if getattr(minutes_box, "page", None):
                minutes_box.update()

        minutes_input.on_focus = on_input_focus
        minutes_input.on_blur = on_input_blur

        type_buttons_row = ft.Row(spacing=6)

        def recalculate_preview(ev=None):
            try:
                raw = minutes_input.value.strip() if minutes_input.value else ""
                mins = theme.parse_float(raw) if raw else 0
                if mins > 0:
                    info = ACT_METS[current_act["type"]]
                    cals = analytics.calculate_met_calories(info["met"], w_kg, int(round(mins)))
                    preview_cals_text.value = f"+{theme.fmt_int(cals)} kcal"
                else:
                    preview_cals_text.value = "—"
            except Exception:
                preview_cals_text.value = "—"
            page.update()

        minutes_input.on_change = recalculate_preview

        def select_type(act_type):
            current_act["type"] = act_type
            render_type_buttons()
            recalculate_preview()

        def render_type_buttons():
            type_buttons_row.controls.clear()
            for k, info in ACT_METS.items():
                is_sel = (current_act["type"] == k)
                type_buttons_row.controls.append(
                    ft.Container(
                        content=ft.Row([
                            ft.Icon(info["icon"], size=14, color=theme.PRIMARY_LIGHT if is_sel else theme.TEXT_MUTED),
                            ft.Text(
                                info["name"], 
                                size=11, 
                                weight=ft.FontWeight.W_600 if is_sel else ft.FontWeight.W_500, 
                                color=theme.TEXT_PRIMARY if is_sel else theme.TEXT_MUTED,
                                no_wrap=True
                            )
                        ], spacing=4, alignment=ft.MainAxisAlignment.CENTER, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                        padding=ft.Padding(left=0, top=7, right=0, bottom=7),
                        border_radius=8,
                        bgcolor=theme.PRIMARY_BG if is_sel else "#1E293B",
                        border=ft.border.all(1, theme.PRIMARY if is_sel else "#334155"),
                        on_click=lambda e, key=k: select_type(key),
                        expand=True,
                        alignment=ft.Alignment(0, 0)
                    )
                )

        duration_label = ft.Container(
            content=ft.Text("Duración en minutos:", size=11.5, color=theme.TEXT_SECONDARY, weight=ft.FontWeight.W_600),
            height=32,
            alignment=ft.Alignment(-1, 0)
        )

        duration_row = ft.Row([
            duration_label,
            minutes_box
        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN, vertical_alignment=ft.CrossAxisAlignment.CENTER)

        preview_card = ft.Container(
            content=ft.Row([
                ft.Icon(ft.Icons.BOLT_ROUNDED, size=15, color=theme.PRIMARY_LIGHT),
                ft.Text("Gasto estimado:", size=11.5, color=theme.TEXT_SECONDARY),
                preview_cals_text
            ], alignment=ft.MainAxisAlignment.CENTER, spacing=6),
            padding=ft.Padding(left=10, top=7, right=10, bottom=7),
            bgcolor="#1E293B",
            border_radius=8,
            border=ft.border.all(1, "#334155")
        )

        dialog_activity_items = ft.Column(spacing=4)
        dialog_activity_container = ft.Container()
        dialog_burned_badge = theme.badge("0 kcal", icon=ft.Icons.BOLT_ROUNDED, bg_color=theme.PRIMARY_BG, text_color=theme.PRIMARY_LIGHT, font_size=10.5)

        def update_dialog_activities():
            dialog_activity_items.controls.clear()
            acts = db.get_activities_today()
            total_burned = sum(a['calories_burned'] for a in acts)
            dialog_burned_badge.content.controls[1].value = f"+{theme.fmt_int(total_burned)} kcal hoy"
            
            if not acts:
                dialog_activity_items.controls.append(
                    ft.Container(
                        content=ft.Text("No hay actividades registradas hoy.", size=10.5, color=theme.TEXT_MUTED),
                        padding=ft.Padding(4, 4, 4, 4)
                    )
                )
            else:
                for a in acts:
                    act_id = a['id']
                    cat_a = a.get('category', '')
                    atype_a = (a.get('activity_type') or '').lower()
                    if cat_a == 'walk' or 'walk' in atype_a:
                        icon_c = ft.Icons.DIRECTIONS_WALK_ROUNDED
                    elif cat_a == 'cardio' or 'bike' in atype_a:
                        icon_c = ft.Icons.DIRECTIONS_BIKE_ROUNDED
                    else:
                        icon_c = ft.Icons.FITNESS_CENTER_ROUNDED
                    
                    def make_del_h(target_id):
                        def on_del(ev):
                            db.delete_activity(target_id)
                            update_dialog_activities()
                            update_water_ui()
                            page.snack_bar = theme.create_snackbar(
                                content=ft.Row([
                                    ft.Icon(ft.Icons.DELETE_SWEEP_ROUNDED, color=theme.DANGER_LIGHT, size=16),
                                    ft.Text("Actividad eliminada.", size=12, color=theme.TEXT_PRIMARY)
                                ], spacing=6),
                                bgcolor=theme.SURFACE_CARD,
                                duration=1500
                            )
                            page.snack_bar.open = True
                            page.update()
                        return on_del
                        
                    dialog_activity_items.controls.append(
                        ft.Container(
                            content=ft.Row([
                                ft.Row([
                                    ft.Icon(icon_c, size=15, color=theme.PRIMARY_LIGHT),
                                    ft.Column([
                                        ft.Text(a['activity_name'], size=11, weight=ft.FontWeight.W_600, color=theme.TEXT_PRIMARY, no_wrap=True, overflow=ft.TextOverflow.ELLIPSIS),
                                        ft.Text(f"{theme.fmt_int(a['duration_min'])} min  •  +{theme.fmt_int(a['calories_burned'])} kcal", size=9.5, color=theme.TEXT_MUTED)
                                    ], spacing=1, expand=True)
                                ], spacing=8, expand=True),
                                ft.IconButton(
                                    ft.Icons.DELETE_OUTLINE_ROUNDED,
                                    icon_size=15,
                                    icon_color=theme.DANGER_LIGHT,
                                    tooltip="Eliminar",
                                    width=26,
                                    height=26,
                                    padding=0,
                                    on_click=make_del_h(act_id)
                                )
                            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                            padding=ft.Padding(left=10, top=5, right=6, bottom=5),
                            bgcolor="#1E293B",
                            border_radius=8,
                            border=ft.border.all(1, "#334155")
                        )
                    )
            
            if len(acts) > 3:
                dialog_activity_container.height = 135
                dialog_activity_container.content = ft.Column([dialog_activity_items], scroll=ft.ScrollMode.ADAPTIVE)
            else:
                dialog_activity_container.height = None
                dialog_activity_container.content = dialog_activity_items

            page.update()

        def save_activity(ev=None):
            try:
                raw = minutes_input.value.strip() if minutes_input.value else ""
                val_m = theme.parse_int(raw)
                if val_m <= 0:
                    minutes_input.error_text = "Inválido"
                    page.update()
                    return
                minutes_input.error_text = None
                info = ACT_METS[current_act["type"]]
                cals = analytics.calculate_met_calories(info["met"], w_kg, val_m)
                pid = db.get_active_profile_id()
                act_name = f"{info['name']} ({theme.fmt_int(val_m)} min)"
                
                db.add_activity(pid, info["key"], act_name, val_m, cals, category=info["category"])
                update_dialog_activities()
                update_water_ui()
                page.snack_bar = theme.create_snackbar(
                    content=ft.Row([
                        ft.Icon(ft.Icons.CHECK_CIRCLE_ROUNDED, color=theme.PRIMARY_LIGHT, size=16),
                        ft.Text(f"+{theme.fmt_int(cals)} kcal ({act_name}) guardadas.", size=12, color=theme.TEXT_PRIMARY)
                    ], spacing=6),
                    bgcolor=theme.SURFACE_CARD,
                    duration=2000
                )
                page.snack_bar.open = True
                page.update()
            except Exception:
                minutes_input.error_text = "Inválido"
                page.update()

        render_type_buttons()
        recalculate_preview()

        def close_dialog(ev=None):
            if hasattr(page, "close"):
                page.close(dlg)
            else:
                dlg.open = False
                page.update()

        btn_save = ft.ElevatedButton(
            "Guardar Actividad",
            icon=ft.Icons.CHECK_ROUNDED,
            on_click=save_activity,
            style=ft.ButtonStyle(
                color="#FFFFFF",
                bgcolor={
                    ft.ControlState.DEFAULT: theme.PRIMARY,
                    ft.ControlState.HOVERED: theme.PRIMARY_DARK,
                },
                shape=ft.RoundedRectangleBorder(radius=10),
                padding=ft.Padding(left=16, top=8, right=16, bottom=8)
            ),
            height=38,
            width=float('inf')
        )

        dlg = ft.AlertDialog(
            modal=False,
            title=ft.Row([
                ft.Icon(ft.Icons.DIRECTIONS_RUN_ROUNDED, color=theme.PRIMARY_LIGHT, size=18),
                ft.Text("Registrar Actividad", size=15, weight=ft.FontWeight.W_700, color=theme.TEXT_PRIMARY, expand=True)
            ], spacing=6),
            content=ft.Container(
                content=ft.Column([
                    ft.Text("Tipo de actividad:", size=10.5, weight=ft.FontWeight.W_600, color=theme.TEXT_SECONDARY),
                    type_buttons_row,
                    duration_row,
                    preview_card,
                    btn_save,
                    ft.Divider(color="#334155", height=12),
                    ft.Row([
                        ft.Text("Actividades registradas hoy:", size=10.5, weight=ft.FontWeight.W_600, color=theme.TEXT_SECONDARY),
                        dialog_burned_badge
                    ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                    dialog_activity_container
                ], spacing=6, tight=True),
                width=335
            ),
            actions=[
                ft.TextButton("Listo / Cerrar", on_click=close_dialog, style=ft.ButtonStyle(color=theme.TEXT_SECONDARY))
            ],
            actions_alignment=ft.MainAxisAlignment.END,
            bgcolor=theme.SURFACE_CARD,
            shape=ft.RoundedRectangleBorder(radius=14)
        )

        if hasattr(page, "open"):
            page.open(dlg)
        else:
            if dlg not in page.overlay:
                page.overlay.append(dlg)
            dlg.open = True
            page.update()

        update_dialog_activities()

    # -------------------------------------------------------------
    # 6. CONTENEDOR PRINCIPAL
    # -------------------------------------------------------------
    header_bar = ft.Row([
        ft.IconButton(ft.Icons.ARROW_BACK_ROUNDED, on_click=lambda _: navigate_back(), icon_color=theme.PRIMARY),
        theme.header_text("Diario Nutricional")
    ], spacing=4)

    search_card = ft.Container(
        content=ft.Column([
            ft.Row([
                theme.subheader_text("Catálogo y Búsqueda"),
                catalog_count_badge,
            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            ft.Row([
                search_input, 
                ft.IconButton(
                    ft.Icons.SEARCH_ROUNDED, 
                    on_click=search_click, 
                    icon_color="#FFFFFF",
                    bgcolor=theme.PRIMARY,
                    style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=12))
                )
            ], spacing=6),
            filter_chips_container,
            catalog_list_container
        ], spacing=8),
        **theme.get_card_style(padding=14)
    )

    btn_add_activity = ft.Container(
        content=ft.Text(
            "+ Actividad",
            size=12,
            weight=ft.FontWeight.W_600,
            color="#94A3B8"
        ),
        bgcolor="#1E293B",
        border=ft.border.all(1, "#334155"),
        border_radius=8,
        padding=ft.Padding(left=10, top=5, right=10, bottom=5),
        on_click=open_activity_dialog,
        animate=theme.STANDARD_ANIMATION,
    )

    diary_card = ft.Container(
        content=ft.Column([
            ft.Row([
                theme.subheader_text("Registros de Hoy"),
                btn_add_activity
            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN, vertical_alignment=ft.CrossAxisAlignment.CENTER),
            ft.Container(content=diary_list, height=220)
        ], spacing=8),
        **theme.get_card_style(padding=14)
    )

    main_column = ft.Column([
        header_bar,
        search_card,
        water_card,
        diary_card,
    ], expand=True, spacing=6, scroll=ft.ScrollMode.HIDDEN)

    if scroll_target == "hydration":
        import threading, time
        def do_scroll():
            time.sleep(0.01)
            try:
                main_column.scroll_to(key="water_card", duration=0)
            except Exception:
                pass
            time.sleep(0.04)
            try:
                main_column.scroll_to(key="water_card", duration=0)
            except Exception:
                pass
        threading.Thread(target=do_scroll, daemon=True).start()
    elif scroll_target == "activities":
        open_activity_dialog()

    return main_column
