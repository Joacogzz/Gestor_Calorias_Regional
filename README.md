# Gestor de Calorías Regional

Aplicación móvil desarrollada para el control nutricional preciso, balance de macronutrientes y seguimiento de hábitos, con foco en comidas tradicionales y gastronomía autóctona de Argentina (región NEA) y funcionamiento **100% offline**.

---

## Características Principales

* **Catálogo maestro regional y ampliable:** Incorpora platos tradicionales de la cocina autóctona (Chipa de almidón, Chipa guasú, Mbeyú, Reviro, Bori bori, Mandioca hervida/frita, Sopa paraguaya, entre otros) junto con alimentos básicos cotidianos y soporte CRUD para alimentos personalizados y favoritos.
* **Multiperfil local con asistente inicial:** Gestión de múltiples perfiles en el dispositivo con validación de rangos biológicos y configuración guiada en lenguaje claro.
* **Cálculo metabólico y Tipos de Día:**
  * **Tasa Metabólica Basal (BMR):** Ecuación de Mifflin-St Jeor en base a sexo biológico, peso, altura y edad.
  * **Actividad diaria cotidiana + Tipos de Día:** Permite definir distintos Tipos de Día por perfil (con minutos de pesas, caminata y bicicleta fija) y alternar las metas diarias desde el panel de Inicio.
  * **Gasto calórico por actividad física (METs):** Registro manual y preconfigurado de sesiones de caminata, bicicleta fija y entrenamiento de fuerza.
* **Gestor de recetas con merma por cocción:** Combinación de ingredientes crudos, opción de reducción del 25% de peso por evaporación en cocción y prorrateo automático por porción.
* **Diario nutricional e hidratación:** Registro por comida (Desayuno, Almuerzo, Merienda, Cena, Snack), filtros rápidos (`Todos`, `Regionales`, `Básicos`, `Favoritos`, `Recetas`), control de agua diaria con suma rápida o resta controlada, y alertas visuales al superar el límite calórico.
* **Historial, métricas y exportación CSV:** Gráficos semanales de calorías (`LineChart`) e hidratación (`BarChart`), consulta por fecha en calendario y exportación de historial a formato `.csv`.
* **Tendencia semanal y detección de estancamiento:** Registro de pesaje en ayunas, cálculo de promedios móviles semanales (7 días) y evaluación automática de estancamiento a 14 días con sugerencias de ajuste.
* **Arquitectura Offline-First y diseño oscuro:** Persistencia íntegra en SQLite3 (8 tablas relacionales) e interfaz *Deep Obsidian & Emerald Vitality* (`380 × 720`) en Flet.

---

## Tecnologías Utilizadas

* **Lenguaje:** Python 3.12
* **Framework UI:** Flet 0.26.0 (motor Flutter para dispositivos móviles)
* **Base de datos:** SQLite3 (embebida, archivo local `calorias.db`)

---

## Instalación y Ejecución

### 1. Clonar el repositorio
```bash
git clone https://github.com/Joacogzz/Gestor_Calorias_Regional.git
cd Gestor_Calorias_Regional
```

### 2. Instalar dependencias
```bash
pip install -r requirements.txt
```

### 3. Ejecutar la aplicación
```bash
python main.py
```

---

## Estructura del Proyecto

```text
Gestor_Calorias_Regional/
├── main.py            # Punto de entrada, onboarding y navegación inferior
├── database.py        # Esquema SQLite (8 tablas), catálogo inicial y consultas
├── analytics.py       # Cálculos bioenergéticos (BMR, METs, agua, tendencias y estancamiento)
├── requirements.txt   # Dependencias del proyecto (flet==0.26.0)
├── assets/            # Recursos gráficos e ícono oficial
└── ui/                # Módulos de la interfaz de usuario
    ├── theme.py       # Paleta Deep Obsidian & Emerald Vitality y estilos compartidos
    ├── setup.py       # Asistente inicial de creación de perfil
    ├── dashboard.py   # Panel Inicio: balance calórico, macros, hidratación y Tipo de Día
    ├── diary.py       # Diario nutricional, búsqueda, filtros y registro de actividades MET
    ├── recipes.py     # Gestor de recetas (con merma -25%) y catálogo Mis Alimentos
    ├── history.py     # Historial gráfico semanal, detalle por fecha y exportación CSV
    └── profile.py     # Multiperfil, Tipos de Día, pesaje en ayunas y tendencia semanal
```

---

## Autor

Proyecto desarrollado para **Práctica Profesional - 2° Año** de la carrera **Analista en Sistemas** (I.P.E.T 1308).
* **Autor:** Axel Joaquín Gómez
