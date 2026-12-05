import flet as ft
import analytics

fmt_int = analytics.fmt_int
fmt_dec = analytics.fmt_dec
parse_int = analytics.parse_int
parse_float = analytics.parse_float

# =====================================================================
# SISTEMA DE DISEÑO: PALETA "DEEP OBSIDIAN & EMERALD VITALITY"
# =====================================================================

# Superficies & Fondos (Obsidiana Profundo)
BG_OBSIDIAN = "#0D1117"
SURFACE = "#161B26"
SURFACE_CARD = "#161B26"
SURFACE_VARIANT = "#1F2636"
SURFACE_BORDER = "#262E3F"
SURFACE_BORDER_ACTIVE = "#3B475E"

# Acentos Principales: Esmeralda Vital / Menta Neón
PRIMARY = "#10B981"          # Emerald 500
PRIMARY_LIGHT = "#34D399"    # Mint 400
PRIMARY_DARK = "#059669"     # Emerald 600
PRIMARY_BG = "#064E3B"       # Subtle badge background

# Acento Secundario & Utilidades
SECONDARY = "#38BDF8"        # Sky Blue / Cyan

# Identidad Cromática Estricta de Macronutrientes
COLOR_PROTEIN = "#8B5CF6"       # Púrpura elegante (Violet 500)
COLOR_PROTEIN_LIGHT = "#A78BFA" # Púrpura suave (Violet 400)
COLOR_PROTEIN_BG = "#2E1B4E"    # Púrpura oscuro para fondo de badge

COLOR_CARBS = "#F59E0B"         # Ámbar / Dorado cálido (Amber 500)
COLOR_CARBS_LIGHT = "#FBBF24"   # Ámbar suave (Amber 400)
COLOR_CARBS_BG = "#3D2700"      # Ámbar oscuro para fondo de badge

COLOR_FAT = "#F97316"           # Coral / Naranja sutil (Orange 500)
COLOR_FAT_LIGHT = "#FB923C"     # Coral suave (Orange 400)
COLOR_FAT_BG = "#3D1B00"        # Coral oscuro para fondo de badge

COLOR_WATER = "#06B6D4"         # Cian / Aqua eléctrico (Cyan 500)
COLOR_WATER_LIGHT = "#38BDF8"   # Aqua brillante
COLOR_WATER_BG = "#083344"      # Aqua profundo

# Estados & Semántica
DANGER = "#EF4444"              # Rojo Coral
DANGER_LIGHT = "#F87171"
DANGER_BG = "#450A0A"

# Tipografía & Contraste
TEXT_PRIMARY = "#F8FAFC"        # Blanco suave / Slate 50
TEXT_SECONDARY = "#94A3B8"      # Slate 400
TEXT_MUTED = "#64748B"          # Slate 500

# Animación Estándar para Micro-interacciones
STANDARD_ANIMATION = ft.Animation(duration=150, curve=ft.AnimationCurve.EASE_OUT)

# =====================================================================
# ESTILOS DE COMPONENTES REUTILIZABLES
# =====================================================================

def get_card_style(padding=20, border_radius=18, animate=False):
    """Estilo base unificado para tarjetas premium con efecto de elevación y borde fino."""
    style = {
        "bgcolor": SURFACE_CARD,
        "border_radius": border_radius,
        "padding": padding,
        "margin": ft.Margin(left=0, top=0, right=0, bottom=14),
        "border": ft.border.all(1, SURFACE_BORDER),
        "shadow": ft.BoxShadow(
            blur_radius=16,
            color="#14000000",
            offset=ft.Offset(0, 4)
        ),
    }
    if animate:
        style["animate"] = STANDARD_ANIMATION
    return style

def get_input_style(label, icon=None):
    """Estilo moderno para cajas de texto en modo obsidiana."""
    return {
        "label": label,
        "border_color": SURFACE_BORDER,
        "focused_border_color": PRIMARY,
        "cursor_color": PRIMARY,
        "color": TEXT_PRIMARY,
        "label_style": ft.TextStyle(color=TEXT_SECONDARY, size=13),
        "border_radius": 14,
        "prefix_icon": icon,
        "filled": True,
        "fill_color": SURFACE_VARIANT,
        "border": ft.InputBorder.OUTLINE,
        "focused_border_width": 1.5,
        "content_padding": ft.Padding(left=16, top=14, right=16, bottom=14),
    }

def get_dropdown_style(label=None, dense=True):
    """Estilo moderno y consistente para selectores desplegables (Dropdown) idéntico al Dashboard."""
    style = {
        "border_color": "#334155",
        "focused_border_color": PRIMARY,
        "color": TEXT_PRIMARY,
        "bgcolor": "#1E293B",  # Fondo slate del menú desplegable emergente (igual al Dashboard)
        "fill_color": "#1E293B",
        "filled": True,
        "border_radius": 12,
        "select_icon": ft.Icons.EXPAND_MORE_ROUNDED,
        "select_icon_enabled_color": "#94A3B8",
        "select_icon_size": 20,
        "dense": dense,
        "content_padding": ft.Padding(left=12, top=10, right=10, bottom=10),
    }
    if label:
        style["label"] = label
        style["label_style"] = ft.TextStyle(color=TEXT_SECONDARY, size=12.5)
    return style

def get_button_style():
    """Botón principal de alta visibilidad en esmeralda vibrante."""
    return ft.ButtonStyle(
        color="#FFFFFF",
        bgcolor={
            ft.ControlState.DEFAULT: PRIMARY,
            ft.ControlState.HOVERED: PRIMARY_DARK,
            ft.ControlState.PRESSED: PRIMARY_DARK,
        },
        shape=ft.RoundedRectangleBorder(radius=14),
        padding=ft.Padding(left=20, top=16, right=20, bottom=16),
        elevation={"default": 2, "hovered": 5},
        animation_duration=200,
    )

# =====================================================================
# HELPERS DE TIPOGRAFÍA Y BADGES
# =====================================================================

def header_text(text):
    return ft.Text(text, size=24, weight=ft.FontWeight.W_700, color=TEXT_PRIMARY)

def subheader_text(text):
    return ft.Text(text, size=16, weight=ft.FontWeight.W_600, color=TEXT_PRIMARY)

def normal_text(text, color=TEXT_PRIMARY, size=13, weight=ft.FontWeight.NORMAL, expand=False):
    return ft.Text(text, size=size, color=color, weight=weight, expand=expand)

def with_opacity(opacity: float, hex_color: str) -> str:
    """Combines an opacity float (0.0 to 1.0) with a 6-digit hex string (#RRGGBB)."""
    if hex_color and hex_color.startswith("#"):
        c = hex_color[1:]
        if len(c) == 6:
            alpha = int(opacity * 255)
            return f"#{alpha:02x}{c}"
    return hex_color

def create_snackbar(content, bgcolor=SURFACE_CARD, duration=3000):
    """Genera un SnackBar flotante con bordes redondeados y estilo premium."""
    if not isinstance(content, ft.Control):
        content = ft.Text(str(content), size=13, color=TEXT_PRIMARY, weight=ft.FontWeight.W_500)
    return ft.SnackBar(
        content=content,
        bgcolor=bgcolor,
        behavior=ft.SnackBarBehavior.FLOATING,
        shape=ft.RoundedRectangleBorder(radius=14),
        duration=duration,
    )

def badge(text, icon=None, bg_color=PRIMARY_BG, text_color=PRIMARY_LIGHT, font_size=11):
    """Crea una micro-etiqueta redondeada (chip/pill badge) estilizada."""
    controls = []
    if icon:
        controls.append(ft.Icon(icon, size=13, color=text_color))
    controls.append(ft.Text(text, size=font_size, weight=ft.FontWeight.W_600, color=text_color))
    
    return ft.Container(
        content=ft.Row(controls, spacing=5, alignment=ft.MainAxisAlignment.CENTER),
        bgcolor=bg_color,
        border_radius=20,
        padding=ft.Padding(left=10, top=4, right=10, bottom=4),
        border=ft.border.all(1, with_opacity(0.3, text_color)),
    )

def regional_badge():
    """Badge distintivo para platos regionales autóctonos del Litoral/Misiones."""
    return badge("Regional", icon=ft.Icons.LOCATION_ON_ROUNDED, bg_color="#064E3B", text_color=PRIMARY_LIGHT)

def recipe_badge():
    """Badge para recetas creadas por el usuario."""
    return badge("Receta", icon=ft.Icons.MENU_BOOK_ROUNDED, bg_color="#3B122D", text_color="#F472B6")

# =====================================================================
# MÁSCARAS DE DIFUMINADO / DESVANECIDO PARA DESPLAZAMIENTO (VIGNETTE)
# =====================================================================

def fade_scroll_vertical(content, bg_color=SURFACE_CARD, mask_height=28, height=None, expand=True):
    """
    Envuelve un contenedor de desplazamiento vertical (ListView o Column) en un Stack
    con dos máscaras de gradiente dinámicas en los bordes superior e inferior.
    Reacciona a la posición de scroll (on_scroll) para ocultar/mostrar las máscaras suavemente:
    - Inicio (pixels <= 5): máscara superior invisible, máscara inferior visible.
    - Intermedio: ambas máscaras visibles.
    - Fin (pixels >= max_scroll_extent - 5): máscara superior visible, máscara inferior invisible.
    Ambas máscaras cuentan con ignore_interactions=True para no bloquear clics ni scroll.
    """
    transparent_bg = with_opacity(0.0, bg_color) if (bg_color and bg_color.startswith("#") and len(bg_color) == 7) else ft.Colors.TRANSPARENT

    top_mask = ft.Container(
        height=mask_height,
        left=0,
        right=0,
        top=0,
        gradient=ft.LinearGradient(
            begin=ft.alignment.top_center,
            end=ft.alignment.bottom_center,
            colors=[bg_color, transparent_bg]
        ),
        ignore_interactions=True,
        opacity=0.0,
        animate_opacity=ft.Animation(150, ft.AnimationCurve.EASE_OUT)
    )

    bottom_mask = ft.Container(
        height=mask_height,
        left=0,
        right=0,
        bottom=0,
        gradient=ft.LinearGradient(
            begin=ft.alignment.top_center,
            end=ft.alignment.bottom_center,
            colors=[transparent_bg, bg_color]
        ),
        ignore_interactions=True,
        opacity=1.0,
        animate_opacity=ft.Animation(150, ft.AnimationCurve.EASE_OUT)
    )

    def on_scroll(e: ft.OnScrollEvent):
        pixels = getattr(e, "pixels", 0.0) or 0.0
        max_extent = getattr(e, "max_scroll_extent", 0.0) or 0.0

        if max_extent <= 5:
            target_top = 0.0
            target_bottom = 0.0
        elif pixels <= 5:
            target_top = 0.0
            target_bottom = 1.0
        elif pixels >= max_extent - 5:
            target_top = 1.0
            target_bottom = 0.0
        else:
            target_top = 1.0
            target_bottom = 1.0

        if top_mask.opacity != target_top:
            top_mask.opacity = target_top
            if top_mask.page:
                top_mask.update()

        if bottom_mask.opacity != target_bottom:
            bottom_mask.opacity = target_bottom
            if bottom_mask.page:
                bottom_mask.update()

    if hasattr(content, "on_scroll"):
        content.on_scroll = on_scroll

    content._fade_top_mask = top_mask
    content._fade_bottom_mask = bottom_mask

    stack = ft.Stack(
        controls=[content, top_mask, bottom_mask],
        expand=expand if height is None else True
    )

    if height is not None:
        return ft.Container(content=stack, height=height)
    return stack

def fade_scroll_horizontal(content, bg_color=SURFACE_CARD, mask_width=30):
    """
    Envuelve un contenedor de desplazamiento horizontal (Row o ListView) en un Stack
    con dos indicadores de desborde dinámicos (Edge Fade Masks) en ambos márgenes.
    Las máscaras reaccionan fluidamente a la posición del scroll (on_scroll)
    mostrando u ocultando los degradados sin bloquear interacción y sin parpadeos:
    - Inicio (pixels <= 5): máscara izquierda invisible, máscara derecha visible.
    - Intermedio: ambas máscaras visibles.
    - Fin (pixels >= max_scroll_extent - 5): máscara izquierda visible, máscara derecha invisible.
    """
    transparent_bg = with_opacity(0.0, bg_color) if (bg_color and bg_color.startswith("#") and len(bg_color) == 7) else ft.Colors.TRANSPARENT

    left_mask = ft.Container(
        width=mask_width,
        left=0,
        top=0,
        bottom=0,
        gradient=ft.LinearGradient(
            begin=ft.alignment.center_left,
            end=ft.alignment.center_right,
            colors=[bg_color, transparent_bg]
        ),
        ignore_interactions=True,
        opacity=0.0,
        animate_opacity=ft.Animation(150, ft.AnimationCurve.EASE_OUT)
    )

    right_mask = ft.Container(
        width=mask_width,
        right=0,
        top=0,
        bottom=0,
        gradient=ft.LinearGradient(
            begin=ft.alignment.center_left,
            end=ft.alignment.center_right,
            colors=[transparent_bg, bg_color]
        ),
        ignore_interactions=True,
        opacity=1.0,
        animate_opacity=ft.Animation(150, ft.AnimationCurve.EASE_OUT)
    )

    def on_scroll(e: ft.OnScrollEvent):
        pixels = getattr(e, "pixels", 0.0) or 0.0
        max_extent = getattr(e, "max_scroll_extent", 0.0) or 0.0

        if max_extent <= 5:
            target_left = 0.0
            target_right = 0.0
        elif pixels <= 5:
            target_left = 0.0
            target_right = 1.0
        elif pixels >= max_extent - 5:
            target_left = 1.0
            target_right = 0.0
        else:
            target_left = 1.0
            target_right = 1.0

        if left_mask.opacity != target_left:
            left_mask.opacity = target_left
            if left_mask.page:
                left_mask.update()

        if right_mask.opacity != target_right:
            right_mask.opacity = target_right
            if right_mask.page:
                right_mask.update()

    if hasattr(content, "on_scroll"):
        content.on_scroll = on_scroll

    content._fade_left_mask = left_mask
    content._fade_right_mask = right_mask

    return ft.Stack(
        controls=[content, left_mask, right_mask]
    )
