import flet as ft
import database as db
from ui import theme

def get_recipes_view(page: ft.Page):
    recipe_name_input = ft.TextField(
        **theme.get_input_style("Nombre de la Receta", ft.Icons.RESTAURANT_MENU_ROUNDED),
        hint_text="ej. Guiso de Arroz, Reviro con Huevo"
    )
    def on_name_change(e):
        if recipe_name_input.error_text:
            recipe_name_input.error_text = None
            recipe_name_input.update()
    recipe_name_input.on_change = on_name_change
    portions_input = ft.TextField(
        **theme.get_input_style("Porciones", ft.Icons.PIE_CHART_ROUNDED), 
        value="1", 
        keyboard_type=ft.KeyboardType.NUMBER,
        width=110
    )
    
    portions_row = ft.Row([
        portions_input,
        ft.Column([
            ft.Text("Rendimiento total de porciones", size=12, weight=ft.FontWeight.W_600, color=theme.TEXT_PRIMARY),
            ft.Text("Calcula automáticamente el aporte por cada plato individual", size=11, color=theme.TEXT_SECONDARY)
        ], spacing=1, expand=True)
    ], spacing=12, vertical_alignment=ft.CrossAxisAlignment.CENTER)
    
    search_input = ft.TextField(
        **theme.get_input_style("Buscar ingrediente para la receta", ft.Icons.SEARCH_ROUNDED), 
        expand=True
    )
    results_list = ft.ListView(expand=True, spacing=6)
    results_list_container = theme.fade_scroll_vertical(
        results_list, 
        bg_color=theme.SURFACE_CARD, 
        mask_height=28, 
        height=210
    )
    ingredients_list = ft.ListView(expand=True, spacing=8)
    ingredients_list_container = theme.fade_scroll_vertical(
        ingredients_list, 
        bg_color=theme.SURFACE_CARD, 
        mask_height=24, 
        height=160
    )
    my_recipes_list = ft.ListView(expand=True, spacing=8)
    my_recipes_list_container = theme.fade_scroll_vertical(
        my_recipes_list, 
        bg_color=theme.SURFACE_CARD, 
        mask_height=24, 
        height=220
    )
    
    # Estado de la receta en construcción
    current_ingredients = []

    # -------------------------------------------------------------
    # 1. RESUMEN EN 2 COLUMNAS (TOTAL VS PORCIÓN CON MERMA)
    # -------------------------------------------------------------
    total_cal_val = ft.Text("0 kcal", size=15, weight=ft.FontWeight.W_800, color=theme.TEXT_PRIMARY)
    total_macros_val = ft.Text("P: 0g • C: 0g • G: 0g", size=10.5, color=theme.TEXT_SECONDARY)
    
    portion_cal_val = ft.Text("0 kcal", size=17, weight=ft.FontWeight.W_800, color=theme.PRIMARY_LIGHT)
    portion_macros_val = ft.Text("P: 0g • C: 0g • G: 0g", size=10.5, color=theme.PRIMARY_LIGHT)

    def update_totals(e=None, do_update=True):
        total_cal = 0
        total_prot = 0
        total_carb = 0
        total_fat = 0
        
        for ing in current_ingredients:
            raw_factor = ing['amount_g'] / 100.0
            total_cal += ing['food']['calories_per_100g'] * raw_factor
            total_prot += ing['food']['protein_per_100g'] * raw_factor
            total_carb += ing['food']['carbs_per_100g'] * raw_factor
            total_fat += ing['food']['fat_per_100g'] * raw_factor
            
        try:
            p = theme.parse_float(portions_input.value)
            if p <= 0: p = 1
        except Exception:
            p = 1
            
        total_cal_val.value = f"{theme.fmt_int(total_cal)} kcal"
        total_macros_val.value = f"P: {theme.fmt_int(total_prot)}g • C: {theme.fmt_int(total_carb)}g • G: {theme.fmt_int(total_fat)}g"
        
        portion_cal_val.value = f"{theme.fmt_int(total_cal / p)} kcal"
        portion_macros_val.value = f"P: {theme.fmt_int(total_prot / p)}g • C: {theme.fmt_int(total_carb / p)}g • G: {theme.fmt_int(total_fat / p)}g"
        if do_update:
            page.update()

    portions_input.on_change = update_totals

    summary_two_columns = ft.Container(
        content=ft.Row([
            # Columna 1: Total Receta
            ft.Container(
                content=ft.Column([
                    ft.Row([
                        ft.Icon(ft.Icons.ALL_INBOX_ROUNDED, size=14, color=theme.TEXT_SECONDARY),
                        ft.Text("Total Preparación", size=12, weight=ft.FontWeight.W_600, color=theme.TEXT_SECONDARY)
                    ], spacing=4),
                    total_cal_val,
                    total_macros_val,
                ], spacing=2),
                bgcolor=theme.SURFACE_VARIANT,
                padding=12,
                border_radius=14,
                border=ft.border.all(1, theme.SURFACE_BORDER),
                expand=True
            ),
            # Columna 2: Por Porción
            ft.Container(
                content=ft.Column([
                    ft.Row([
                        ft.Icon(ft.Icons.ROOM_SERVICE_ROUNDED, size=14, color=theme.PRIMARY_LIGHT),
                        ft.Text("Por Porción", size=12, weight=ft.FontWeight.W_700, color=theme.PRIMARY_LIGHT)
                    ], spacing=4),
                    portion_cal_val,
                    portion_macros_val,
                ], spacing=2),
                bgcolor=theme.PRIMARY_BG,
                padding=12,
                border_radius=14,
                border=ft.border.all(1, theme.with_opacity(0.4, theme.PRIMARY)),
                expand=True
            )
        ], spacing=10),
        margin=ft.Margin(top=6, left=0, right=0, bottom=6)
    )

    # -------------------------------------------------------------
    # 2. LISTA DE INGREDIENTES CON DETALLE DE MERMA
    # -------------------------------------------------------------
    def render_ingredients(do_update=True):
        ingredients_list.controls.clear()
        if not current_ingredients:
            if hasattr(ingredients_list, "_fade_top_mask"):
                ingredients_list._fade_top_mask.opacity = 0.0
                ingredients_list._fade_bottom_mask.opacity = 0.0
                if getattr(ingredients_list._fade_top_mask, "page", None):
                    ingredients_list._fade_top_mask.update()
                    ingredients_list._fade_bottom_mask.update()
            ingredients_list.controls.append(
                ft.Container(
                    content=ft.Column([
                        ft.Icon(ft.Icons.SOUP_KITCHEN_ROUNDED, size=36, color=theme.TEXT_MUTED),
                        ft.Text("No hay ingredientes agregados.", color=theme.TEXT_SECONDARY, size=13, weight=ft.FontWeight.W_600, text_align=ft.TextAlign.CENTER),
                        ft.Text("Busca un alimento arriba y presiona (+) para sumarlo a la preparación.", color=theme.TEXT_MUTED, size=11, text_align=ft.TextAlign.CENTER),
                    ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, alignment=ft.MainAxisAlignment.CENTER, spacing=4),
                    padding=20,
                    alignment=ft.Alignment(0, 0)
                )
            )
        else:
            for i, ing in enumerate(current_ingredients):
                food_name = ing['food']['name']
                is_liquid = any(word in food_name.lower() for word in ['aceite', 'leche', 'yogur', 'salsa', 'jugo', 'agua', 'miel', 'crema'])
                unit = "ml" if is_liquid else "g"
                has_merma = ing.get('apply_cooking_factor', False)
                raw_g = ing['amount_g']
                cooked_g = raw_g * 0.75 if has_merma else raw_g
                
                c_factor = raw_g / 100.0
                ing_cal = int(ing['food']['calories_per_100g'] * c_factor)
                
                # Badge de merma desahogado
                merma_pill = theme.badge("Merma -25%", icon=ft.Icons.TUNE_ROUNDED, bg_color=theme.COLOR_FAT_BG, text_color=theme.COLOR_FAT_LIGHT, font_size=10) if has_merma else ft.Container()
                
                ingredients_list.controls.append(
                    ft.Container(
                        content=ft.Column([
                            ft.Row([
                                ft.Row([
                                    ft.Text(food_name, size=13, weight=ft.FontWeight.W_600, color=theme.TEXT_PRIMARY),
                                    merma_pill
                                ], spacing=6, wrap=True, expand=True),
                                ft.IconButton(
                                    ft.Icons.DELETE_OUTLINE_ROUNDED, 
                                    icon_color=theme.DANGER_LIGHT, 
                                    icon_size=18,
                                    tooltip="Quitar ingrediente",
                                    on_click=lambda ev, idx=i: remove_ingredient(idx)
                                )
                            ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                            ft.Row([
                                ft.Text(f"{theme.fmt_dec(raw_g, 1, strip_zeros=True)}{unit} crudo", size=11, color=theme.TEXT_SECONDARY),
                                ft.Text(f"→ {theme.fmt_dec(cooked_g, 1, strip_zeros=True)}{unit} cocido" if has_merma else "", size=11, color=theme.COLOR_FAT_LIGHT if has_merma else theme.TEXT_MUTED),
                                ft.Text("•", size=10, color=theme.TEXT_MUTED),
                                ft.Text(f"{theme.fmt_int(ing_cal)} kcal", size=11, weight=ft.FontWeight.W_700, color=theme.PRIMARY_LIGHT),
                            ], spacing=4)
                        ], spacing=2),
                        padding=ft.Padding(left=12, top=8, right=6, bottom=8),
                        bgcolor=theme.SURFACE_VARIANT,
                        border_radius=12,
                        border=ft.border.all(1, theme.SURFACE_BORDER)
                    )
                )
            ingredients_list.controls.append(ft.Container(height=16))
            if hasattr(ingredients_list, "_fade_top_mask"):
                ingredients_list._fade_top_mask.opacity = 0.0
                ingredients_list._fade_bottom_mask.opacity = 1.0 if len(current_ingredients) > 2 else 0.0
                if getattr(ingredients_list._fade_top_mask, "page", None):
                    ingredients_list._fade_top_mask.update()
                    ingredients_list._fade_bottom_mask.update()
        update_totals(do_update=False)
        if do_update:
            try:
                page.update()
            except Exception:
                pass

    def remove_ingredient(idx):
        current_ingredients.pop(idx)
        render_ingredients()

    # -------------------------------------------------------------
    # 3. BÚSQUEDA DE INGREDIENTES OPTIMIZADA
    # -------------------------------------------------------------
    def search_click(e=None, do_update=True):
        query = (search_input.value or "").strip()
        results = db.search_foods(query=query, limit=100, filter_type="INGREDIENTS")
        results_list.controls.clear()
        
        if not results:
            if hasattr(results_list, "_fade_top_mask") and getattr(results_list._fade_top_mask, "page", None):
                results_list._fade_top_mask.opacity = 0.0
                results_list._fade_bottom_mask.opacity = 0.0
                results_list._fade_top_mask.update()
                results_list._fade_bottom_mask.update()
            results_list.controls.append(
                ft.Container(
                    content=ft.Text("No se encontraron ingredientes.", color=theme.TEXT_MUTED, size=12),
                    alignment=ft.Alignment(0, 0),
                    padding=10
                )
            )
            if do_update:
                page.update()
            return
            
        for f in results:
            is_reg = f.get('is_regional', 0) == 1
            results_list.controls.append(
                ft.Container(
                    content=ft.Row([
                        ft.Column([
                            ft.Row([
                                ft.Text(f['name'], size=13, weight=ft.FontWeight.W_600, color=theme.TEXT_PRIMARY),
                                theme.regional_badge() if is_reg else ft.Container()
                            ], spacing=6, wrap=True),
                            ft.Text(f"{theme.fmt_dec(f['calories_per_100g'], 1, strip_zeros=True)} kcal / 100g", size=11, color=theme.TEXT_MUTED),
                        ], expand=True, spacing=1),
                        ft.IconButton(
                            ft.Icons.ADD_CIRCLE_OUTLINE_ROUNDED, 
                            icon_color=theme.PRIMARY_LIGHT, 
                            icon_size=22,
                            tooltip="Añadir a la receta",
                            on_click=lambda ev, f_data=f: open_add_dialog(f_data)
                        )
                    ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                    on_click=lambda ev, f_data=f: open_add_dialog(f_data),
                    padding=ft.Padding(left=10, top=6, right=6, bottom=6),
                    border_radius=10,
                    bgcolor=theme.SURFACE_VARIANT,
                    border=ft.border.all(1, theme.SURFACE_BORDER),
                )
            )
        results_list.controls.append(ft.Container(height=16))
        if hasattr(results_list, "_fade_top_mask") and getattr(results_list._fade_top_mask, "page", None):
            results_list._fade_top_mask.opacity = 0.0
            results_list._fade_bottom_mask.opacity = 1.0 if len(results) > 2 else 0.0
            results_list._fade_top_mask.update()
            results_list._fade_bottom_mask.update()
        if do_update:
            page.update()

    search_input.on_submit = search_click

    def open_add_dialog(f_data):
        is_liquid = any(word in f_data['name'].lower() for word in ['aceite', 'leche', 'yogur', 'salsa', 'jugo', 'agua', 'miel', 'crema'])
        unit = "ml" if is_liquid else "g"
        icon = ft.Icons.WATER_DROP_ROUNDED if is_liquid else ft.Icons.SCALE_ROUNDED
        
        amount_input = ft.TextField(
            **theme.get_input_style(f"Cantidad en Crudo ({unit})", icon), 
            keyboard_type=ft.KeyboardType.NUMBER,
            value="100"
        )
        cooking_factor_cb = ft.Checkbox(
            value=False, 
            fill_color=theme.PRIMARY,
        )

        def on_cb_change(e=None):
            is_active = bool(cooking_factor_cb.value)
            merma_card.border = ft.border.all(1.5, theme.PRIMARY if is_active else theme.SURFACE_BORDER)
            merma_card.bgcolor = theme.with_opacity(0.12, theme.PRIMARY) if is_active else theme.SURFACE_VARIANT
            merma_card.update()

        cooking_factor_cb.on_change = on_cb_change

        def toggle_merma(e=None):
            cooking_factor_cb.value = not cooking_factor_cb.value
            cooking_factor_cb.update()
            on_cb_change()

        merma_card = ft.Container(
            content=ft.Row([
                cooking_factor_cb,
                ft.Container(
                    content=ft.Column([
                        ft.Text("Merma por cocción", size=13, weight=ft.FontWeight.W_700, color=theme.TEXT_PRIMARY),
                        ft.Text(
                            "Reduce 25% de peso al evaporar agua (carnes y vegetales).",
                            size=11, 
                            color=theme.TEXT_SECONDARY
                        ),
                    ], spacing=2),
                    expand=True,
                    on_click=toggle_merma
                )
            ], vertical_alignment=ft.CrossAxisAlignment.CENTER, spacing=4),
            bgcolor=theme.SURFACE_VARIANT,
            padding=ft.Padding(left=4, top=10, right=10, bottom=10),
            border_radius=12,
            border=ft.border.all(1, theme.SURFACE_BORDER),
            animate=theme.STANDARD_ANIMATION,
        )
        
        def close_dlg(ev=None):
            if hasattr(page, "close"):
                page.close(dlg)
            else:
                dlg.open = False
                if dlg in page.overlay:
                    page.overlay.remove(dlg)
                page.update()

        def confirm_add(e=None):
            try:
                g = theme.parse_float(amount_input.value)
                if g <= 0:
                    amount_input.error_text = "Ingresa una cantidad mayor a 0"
                    amount_input.update()
                    return
                current_ingredients.append({
                    'food': f_data, 
                    'amount_g': g, 
                    'apply_cooking_factor': cooking_factor_cb.value
                })
                close_dlg()
                render_ingredients()
                search_input.value = ""
                search_click(None)
                page.snack_bar = theme.create_snackbar(
                    content=ft.Row([
                        ft.Icon(ft.Icons.CHECK_CIRCLE_ROUNDED, color=theme.PRIMARY_LIGHT, size=18),
                        ft.Text(f"¡{f_data['name']} añadido a la preparación!", size=13, color=theme.TEXT_PRIMARY)
                    ], spacing=8),
                    bgcolor=theme.SURFACE_CARD,
                    duration=2000
                )
                page.snack_bar.open = True
                page.update()
            except ValueError:
                amount_input.error_text = "Ingresa un número válido"
                amount_input.update()

        amount_input.on_submit = confirm_add
            
        dlg = ft.AlertDialog(
            title=ft.Row([
                ft.Icon(ft.Icons.ADD_ROUNDED, color=theme.PRIMARY_LIGHT, size=20),
                ft.Text(f"Añadir {f_data['name']}", size=15, weight=ft.FontWeight.W_700, color=theme.TEXT_PRIMARY, expand=True, max_lines=2, overflow=ft.TextOverflow.ELLIPSIS)
            ], spacing=8),
            content=ft.Container(
                content=ft.Column([
                    amount_input, 
                    merma_card
                ], tight=True, spacing=12),
                width=320
            ),
            inset_padding=ft.Padding(16, 24, 16, 24),
            content_padding=ft.Padding(18, 16, 18, 16),
            actions=[
                ft.TextButton("Cancelar", on_click=close_dlg),
                ft.ElevatedButton("Agregar a Receta", on_click=confirm_add, style=theme.get_button_style()),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
            bgcolor=theme.SURFACE_CARD
        )
        if hasattr(page, "open"):
            page.open(dlg)
        else:
            if dlg not in page.overlay:
                page.overlay.append(dlg)
            dlg.open = True
            page.update()

    def save_recipe_click(e):
        name = (recipe_name_input.value or "").strip()
        if not name:
            recipe_name_input.error_text = "Ingresa un nombre para tu receta"
            page.snack_bar = theme.create_snackbar(
                content=ft.Row([
                    ft.Icon(ft.Icons.WARNING_ROUNDED, color=theme.DANGER_LIGHT, size=18),
                    ft.Text("Por favor, ingresa un nombre para la receta.", size=13, color=theme.TEXT_PRIMARY)
                ], spacing=8),
                bgcolor=theme.DANGER_BG
            )
            page.snack_bar.open = True
            recipe_name_input.update()
            page.update()
            return
        else:
            recipe_name_input.error_text = None
            
        if not current_ingredients:
            page.snack_bar = theme.create_snackbar(
                content=ft.Row([
                    ft.Icon(ft.Icons.WARNING_ROUNDED, color=theme.DANGER_LIGHT, size=18),
                    ft.Text("Agrega al menos un ingrediente a la receta antes de guardar.", size=13, color=theme.TEXT_PRIMARY)
                ], spacing=8),
                bgcolor=theme.DANGER_BG
            )
            page.snack_bar.open = True
            page.update()
            return

        total_cal, total_prot, total_carb, total_fat = 0.0, 0.0, 0.0, 0.0
        for ing in current_ingredients:
            factor = ing['amount_g'] / 100.0
            total_cal += ing['food']['calories_per_100g'] * factor
            total_prot += ing['food']['protein_per_100g'] * factor
            total_carb += ing['food']['carbs_per_100g'] * factor
            total_fat += ing['food']['fat_per_100g'] * factor
            
        p = theme.parse_float(portions_input.value, 1.0)
        if p is None or p <= 0:
            p = 1.0
            
        name_suffix = f" (1 de {theme.fmt_dec(p, 1, strip_zeros=True)} porciones)" if p > 1 else " (1 porción)"
        full_recipe_name = f"{name}{name_suffix}"
        db.save_recipe(
            full_recipe_name, 
            round(total_cal / p, 1), 
            round(total_prot / p, 1), 
            round(total_carb / p, 1), 
            round(total_fat / p, 1)
        )
        
        page.snack_bar = theme.create_snackbar(
            content=ft.Row([
                ft.Icon(ft.Icons.CHECK_CIRCLE_ROUNDED, color=theme.PRIMARY_LIGHT, size=18),
                ft.Text(f"¡Receta '{name}' guardada con éxito!", size=13, color=theme.TEXT_PRIMARY)
            ], spacing=8),
            bgcolor=theme.SURFACE_CARD,
            duration=3000
        )
        page.snack_bar.open = True
        
        # Resetear formulario
        recipe_name_input.value = ""
        recipe_name_input.error_text = None
        portions_input.value = "1"
        current_ingredients.clear()
        search_input.value = ""
        render_ingredients()
        render_my_recipes()
        search_click(None)
        page.update()

    # -------------------------------------------------------------
    # 4. MIS RECETAS CREADAS
    # -------------------------------------------------------------
    def render_my_recipes(do_update=True):
        my_recipes_list.controls.clear()
        recipes = db.get_recipes()
        if not recipes:
            if hasattr(my_recipes_list, "_fade_top_mask") and getattr(my_recipes_list._fade_top_mask, "page", None):
                my_recipes_list._fade_top_mask.opacity = 0.0
                my_recipes_list._fade_bottom_mask.opacity = 0.0
                my_recipes_list._fade_top_mask.update()
                my_recipes_list._fade_bottom_mask.update()
            my_recipes_list.controls.append(
                ft.Container(
                    content=ft.Column([
                        ft.Icon(ft.Icons.BOOK_ONLINE_ROUNDED, size=36, color=theme.TEXT_MUTED),
                        ft.Text("Aún no has creado recetas.", color=theme.TEXT_SECONDARY, size=13),
                        ft.Text("Crea una con ingredientes arriba y calcula sus porciones automáticamente.", color=theme.TEXT_MUTED, size=11),
                    ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=4),
                    padding=20,
                    alignment=ft.Alignment(0, 0)
                )
            )
            if do_update:
                page.update()
            return
            
        for r in recipes:
            my_recipes_list.controls.append(
                ft.Container(
                    content=ft.Column([
                        ft.Row([
                            ft.Row([
                                ft.Text(r['name'], size=13.5, weight=ft.FontWeight.W_700, color=theme.TEXT_PRIMARY),
                                theme.recipe_badge()
                            ], spacing=6, wrap=True, expand=True),
                            ft.IconButton(
                                ft.Icons.DELETE_OUTLINE_ROUNDED, 
                                icon_color=theme.DANGER_LIGHT, 
                                icon_size=18,
                                tooltip="Eliminar receta",
                                on_click=lambda ev, rid=r['id']: delete_recipe_click(rid)
                            )
                        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                        ft.Row([
                            ft.Container(
                                content=ft.Text(f"{theme.fmt_int(r['calories_per_100g'])} kcal / porción", size=11, weight=ft.FontWeight.W_700, color=theme.PRIMARY_LIGHT),
                                bgcolor=theme.PRIMARY_BG,
                                padding=ft.Padding(left=6, top=2, right=6, bottom=2),
                                border_radius=6,
                            ),
                            ft.Text("•", size=10, color=theme.TEXT_MUTED),
                            ft.Text(f"P: {theme.fmt_int(r['protein_per_100g'])}g", size=11, color=theme.COLOR_PROTEIN_LIGHT, weight=ft.FontWeight.W_600),
                            ft.Text(f"C: {theme.fmt_int(r['carbs_per_100g'])}g", size=11, color=theme.COLOR_CARBS_LIGHT, weight=ft.FontWeight.W_600),
                            ft.Text(f"G: {theme.fmt_int(r['fat_per_100g'])}g", size=11, color=theme.COLOR_FAT_LIGHT, weight=ft.FontWeight.W_600),
                        ], spacing=6, vertical_alignment=ft.CrossAxisAlignment.CENTER)
                    ], spacing=4),
                    padding=ft.Padding(left=12, top=10, right=8, bottom=10),
                    bgcolor=theme.SURFACE_VARIANT,
                    border_radius=12,
                    border=ft.border.all(1, theme.SURFACE_BORDER)
                )
            )
        my_recipes_list.controls.append(ft.Container(height=24))
        if hasattr(my_recipes_list, "_fade_top_mask") and getattr(my_recipes_list._fade_top_mask, "page", None):
            my_recipes_list._fade_top_mask.opacity = 0.0
            my_recipes_list._fade_bottom_mask.opacity = 1.0 if len(recipes) > 2 else 0.0
            my_recipes_list._fade_top_mask.update()
            my_recipes_list._fade_bottom_mask.update()
        if do_update:
            page.update()
        
    def delete_recipe_click(recipe_id):
        db.delete_recipe(recipe_id)
        render_my_recipes()
        search_click(None)
        page.snack_bar = theme.create_snackbar(ft.Text("Receta eliminada del catálogo."), bgcolor=theme.SURFACE_CARD)
        page.snack_bar.open = True
        page.update()

    render_ingredients(do_update=False)
    render_my_recipes(do_update=False)
    search_input.on_change = search_click
    search_input.on_submit = search_click
    search_click(None, do_update=False)

    # Banner informativo de merma
    merma_info_card = ft.Container(
        content=ft.Row([
            ft.Icon(ft.Icons.INFO_OUTLINE_ROUNDED, color=theme.SECONDARY, size=16),
            ft.Text("Cálculo de Merma: Al cocinarse, carnes y vegetales pierden peso por evaporación concentrando sus nutrientes por cada 100g.", size=11, color=theme.TEXT_SECONDARY, expand=True)
        ], spacing=8),
        bgcolor=theme.SURFACE_VARIANT,
        padding=10,
        border_radius=12,
        border=ft.border.all(1, theme.SURFACE_BORDER),
        margin=ft.Margin(0, 2, 0, 4)
    )

    recipes_content = ft.Column([
        ft.Container(
            content=ft.Column([
                theme.subheader_text("Información de la Receta"),
                recipe_name_input,
                portions_row,
                merma_info_card,
                ft.Container(height=2),
                theme.subheader_text("Buscar Ingredientes"),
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
                results_list_container,
                theme.subheader_text("Ingredientes Agregados"),
                ingredients_list_container,
                summary_two_columns,
                ft.Row([
                    ft.ElevatedButton(
                        "Guardar Receta en Catálogo", 
                        icon=ft.Icons.SAVE_ROUNDED, 
                        on_click=save_recipe_click, 
                        style=theme.get_button_style(), 
                        height=48,
                        expand=True
                    )
                ])
            ], spacing=10),
            **theme.get_card_style(padding=16)
        ),
        ft.Container(height=6),
        ft.Container(
            content=ft.Column([
                theme.subheader_text("Mis Recetas Creadas"),
                my_recipes_list_container
            ], spacing=8),
            **theme.get_card_style(padding=16)
        ),
    ], expand=True, scroll=ft.ScrollMode.HIDDEN)

    # -------------------------------------------------------------
    # 5. PESTAÑA: MIS ALIMENTOS MANUALES (CRUD)
    # -------------------------------------------------------------
    custom_foods_list = ft.ListView(expand=True, spacing=8)
    custom_foods_container = theme.fade_scroll_vertical(
        custom_foods_list,
        bg_color=theme.SURFACE_CARD,
        mask_height=28,
        height=None,
        expand=True
    )

    def render_custom_foods(do_update=True):
        custom_foods_list.controls.clear()
        foods = db.get_custom_foods()
        if not foods:
            if hasattr(custom_foods_list, "_fade_top_mask") and getattr(custom_foods_list._fade_top_mask, "page", None):
                custom_foods_list._fade_top_mask.opacity = 0.0
                custom_foods_list._fade_bottom_mask.opacity = 0.0
                custom_foods_list._fade_top_mask.update()
                custom_foods_list._fade_bottom_mask.update()
            custom_foods_list.controls.append(
                ft.Container(
                    content=ft.Column([
                        ft.Icon(ft.Icons.EGG_OUTLINED, size=36, color=theme.TEXT_MUTED),
                        ft.Text("No has creado alimentos manuales.", color=theme.TEXT_SECONDARY, size=13),
                        ft.Text("Registra marcas o preparaciones caseras específicas.", color=theme.TEXT_MUTED, size=11),
                    ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=4),
                    padding=20,
                    alignment=ft.Alignment(0, 0)
                )
            )
            if do_update:
                page.update()
            return
            
        for f in foods:
            custom_foods_list.controls.append(
                ft.Container(
                    content=ft.Column([
                        ft.Row([
                            ft.Text(f['name'], size=13.5, weight=ft.FontWeight.W_700, color=theme.TEXT_PRIMARY, expand=True),
                            ft.Row([
                                ft.IconButton(
                                    ft.Icons.EDIT_ROUNDED, 
                                    icon_color=theme.PRIMARY_LIGHT, 
                                    icon_size=18, 
                                    tooltip="Editar",
                                    on_click=lambda ev, f_data=f: open_edit_food_dialog(f_data)
                                ),
                                ft.IconButton(
                                    ft.Icons.DELETE_OUTLINE_ROUNDED, 
                                    icon_color=theme.DANGER_LIGHT, 
                                    icon_size=18, 
                                    tooltip="Eliminar",
                                    on_click=lambda ev, fid=f['id']: delete_food_click(fid)
                                )
                            ], spacing=0)
                        ], alignment=ft.MainAxisAlignment.SPACE_BETWEEN, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                        ft.Row([
                            ft.Container(
                                content=ft.Text(f"{theme.fmt_dec(f['calories_per_100g'], 1, strip_zeros=True)} kcal", size=11, weight=ft.FontWeight.W_700, color=theme.PRIMARY_LIGHT),
                                bgcolor=theme.PRIMARY_BG,
                                padding=ft.Padding(left=6, top=2, right=6, bottom=2),
                                border_radius=6,
                            ),
                            ft.Text("•", size=10, color=theme.TEXT_MUTED),
                            ft.Text(f"P: {theme.fmt_int(f['protein_per_100g'])}g", size=11, color=theme.COLOR_PROTEIN_LIGHT, weight=ft.FontWeight.W_600),
                            ft.Text(f"C: {theme.fmt_int(f['carbs_per_100g'])}g", size=11, color=theme.COLOR_CARBS_LIGHT, weight=ft.FontWeight.W_600),
                            ft.Text(f"G: {theme.fmt_int(f['fat_per_100g'])}g", size=11, color=theme.COLOR_FAT_LIGHT, weight=ft.FontWeight.W_600),
                        ], spacing=6, vertical_alignment=ft.CrossAxisAlignment.CENTER)
                    ], spacing=4),
                    padding=ft.Padding(left=12, top=10, right=8, bottom=10),
                    bgcolor=theme.SURFACE_VARIANT,
                    border_radius=12,
                    border=ft.border.all(1, theme.SURFACE_BORDER)
                )
            )
        custom_foods_list.controls.append(ft.Container(height=32))
        if hasattr(custom_foods_list, "_fade_top_mask") and getattr(custom_foods_list._fade_top_mask, "page", None):
            custom_foods_list._fade_top_mask.opacity = 0.0
            custom_foods_list._fade_bottom_mask.opacity = 1.0 if len(foods) > 2 else 0.0
            custom_foods_list._fade_top_mask.update()
            custom_foods_list._fade_bottom_mask.update()
        if do_update:
            page.update()

    def delete_food_click(food_id):
        db.delete_custom_food(food_id)
        render_custom_foods(do_update=False)
        search_click(None, do_update=False)
        page.snack_bar = theme.create_snackbar(ft.Text("Alimento eliminado."), bgcolor=theme.SURFACE_CARD)
        page.snack_bar.open = True
        page.update()

    def open_edit_food_dialog(f_data=None):
        name_input = ft.TextField(**theme.get_input_style("Nombre", ft.Icons.FASTFOOD_ROUNDED), value=f_data['name'] if f_data else "")
        cal_input = ft.TextField(**theme.get_input_style("Kcal (por 100g)", ft.Icons.LOCAL_FIRE_DEPARTMENT_ROUNDED), keyboard_type=ft.KeyboardType.NUMBER, value=theme.fmt_dec(f_data['calories_per_100g'], 1, strip_zeros=True) if f_data else "")
        prot_input = ft.TextField(**theme.get_input_style("Proteínas (g)", ft.Icons.FITNESS_CENTER_ROUNDED), keyboard_type=ft.KeyboardType.NUMBER, value=theme.fmt_dec(f_data['protein_per_100g'], 1, strip_zeros=True) if f_data else "")
        carb_input = ft.TextField(**theme.get_input_style("Carbohidratos (g)", ft.Icons.GRAIN_ROUNDED), keyboard_type=ft.KeyboardType.NUMBER, value=theme.fmt_dec(f_data['carbs_per_100g'], 1, strip_zeros=True) if f_data else "")
        fat_input = ft.TextField(**theme.get_input_style("Grasas (g)", ft.Icons.OPACITY_ROUNDED), keyboard_type=ft.KeyboardType.NUMBER, value=theme.fmt_dec(f_data['fat_per_100g'], 1, strip_zeros=True) if f_data else "")
        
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
                name_input.error_text = "Ingresa un nombre para el alimento"
                page.update()
                return
            name_input.error_text = None
            try:
                cal_val = theme.parse_float(cal_input.value)
                prot_val = theme.parse_float(prot_input.value)
                carb_val = theme.parse_float(carb_input.value)
                fat_val = theme.parse_float(fat_input.value)
                if min(cal_val, prot_val, carb_val, fat_val) < 0:
                    raise ValueError("Valores negativos")
                if f_data:
                    db.update_custom_food(f_data['id'], food_name, cal_val, prot_val, carb_val, fat_val)
                    msg = "Alimento actualizado con éxito."
                else:
                    db.add_custom_food(food_name, cal_val, prot_val, carb_val, fat_val)
                    msg = "Alimento creado con éxito."
                close_dlg()
                render_custom_foods(do_update=False)
                search_click(None, do_update=False)
                page.snack_bar = theme.create_snackbar(ft.Text(msg), bgcolor=theme.SURFACE_CARD)
                page.snack_bar.open = True
                page.update()
            except ValueError:
                cal_input.error_text = "Ingresa números válidos (>= 0)"
                page.update()
            
        dlg = ft.AlertDialog(
            title=ft.Row([
                ft.Icon(ft.Icons.EDIT_NOTE_ROUNDED, color=theme.PRIMARY_LIGHT),
                ft.Text("Editar Alimento" if f_data else "Crear Alimento", size=16, weight=ft.FontWeight.W_700, color=theme.TEXT_PRIMARY, expand=True)
            ], spacing=8),
            content=ft.Column([name_input, cal_input, prot_input, carb_input, fat_input], tight=True, spacing=10),
            actions=[
                ft.TextButton("Cancelar", on_click=close_dlg),
                ft.ElevatedButton("Guardar", on_click=save_custom, style=theme.get_button_style()),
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

    foods_content = ft.Column([
        ft.ElevatedButton(
            "Crear Alimento Nuevo", 
            icon=ft.Icons.ADD_ROUNDED, 
            on_click=lambda _: open_edit_food_dialog(), 
            style=theme.get_button_style(), 
            width=float('inf')
        ),
        ft.Container(height=6),
        ft.Container(
            content=custom_foods_container,
            **theme.get_card_style(padding=16),
            expand=True
        ),
    ], expand=True)

    render_custom_foods(do_update=False)

    # -------------------------------------------------------------
    # 6. SELECTOR SEGMENTADO DE PESTAÑAS (TABS)
    # -------------------------------------------------------------
    content_container = ft.Container(content=recipes_content, expand=True)

    def change_tab(target):
        if target == "Recetas":
            content_container.content = recipes_content
            tab_recetas.bgcolor = theme.PRIMARY
            tab_recetas_text.color = "#FFFFFF"
            tab_alimentos.bgcolor = "transparent"
            tab_alimentos_text.color = theme.TEXT_SECONDARY
            if not results_list.controls:
                search_click(None)
        else:
            content_container.content = foods_content
            tab_alimentos.bgcolor = theme.PRIMARY
            tab_alimentos_text.color = "#FFFFFF"
            tab_recetas.bgcolor = "transparent"
            tab_recetas_text.color = theme.TEXT_SECONDARY
        page.update()

    tab_recetas_text = ft.Text("Gestor de Recetas", size=12, weight=ft.FontWeight.W_700, color="#FFFFFF")
    tab_alimentos_text = ft.Text("Mis Alimentos", size=12, weight=ft.FontWeight.W_600, color=theme.TEXT_SECONDARY)

    tab_recetas = ft.Container(
        content=ft.Row([
            ft.Icon(ft.Icons.RESTAURANT_MENU_ROUNDED, size=15, color="#FFFFFF"),
            tab_recetas_text
        ], alignment=ft.MainAxisAlignment.CENTER, spacing=6),
        bgcolor=theme.PRIMARY,
        padding=ft.Padding(left=14, top=10, right=14, bottom=10),
        border_radius=12,
        expand=True,
        on_click=lambda _: change_tab("Recetas"),
        animate=theme.STANDARD_ANIMATION,
    )

    tab_alimentos = ft.Container(
        content=ft.Row([
            ft.Icon(ft.Icons.EGG_ROUNDED, size=15, color=theme.TEXT_SECONDARY),
            tab_alimentos_text
        ], alignment=ft.MainAxisAlignment.CENTER, spacing=6),
        bgcolor="transparent",
        padding=ft.Padding(left=14, top=10, right=14, bottom=10),
        border_radius=12,
        expand=True,
        on_click=lambda _: change_tab("Alimentos"),
        animate=theme.STANDARD_ANIMATION,
    )

    tab_bar = ft.Container(
        content=ft.Row([tab_recetas, tab_alimentos], spacing=4),
        bgcolor=theme.SURFACE_CARD,
        padding=4,
        border_radius=16,
        border=ft.border.all(1, theme.SURFACE_BORDER)
    )

    view = ft.Column([
        tab_bar,
        ft.Container(height=4),
        content_container
    ], expand=True, spacing=4)

    def refresh_catalog():
        search_click(None, do_update=False)
        render_my_recipes(do_update=False)
        render_custom_foods(do_update=False)

    view._refresh_catalog = refresh_catalog
    return view
