# ParcoPSur — Consulta de Boletos Pagados

Aplicación de escritorio para **Windows 10/11** que consulta boletos pagados de un
sistema de estacionamiento almacenados en **SQL Server**. Permite buscar por número
de boleto, refrescar la lista con un botón, generar el reporte de acciones de barreras
por rango de fechas y exportar los resultados a **Excel o CSV** (el reporte de barreras
además exporta a **PDF**).

> El PDF se genera con `QPdfWriter`, incluido en PySide6: **no requiere dependencias
> adicionales** (nada de reportlab ni wkhtmltopdf).

> Diseñada para que **solo edites `config.ini`** (credenciales + las 2 consultas).
> El código no necesita cambios: la tabla se adapta automáticamente a las columnas
> que devuelva tu consulta.

---

## 1. Configuración (lo único que tienes que tocar)

Si vienes de clonar el repositorio, primero crea tu `config.ini` a partir de la plantilla:

```powershell
copy config.ini.example config.ini
```

Luego ábrelo con el Bloc de notas y completa:

| Sección | Qué poner |
|---------|-----------|
| `[database] server` | IP o nombre del servidor SQL (ej. `192.168.1.10` o `SERVIDOR\SQLEXPRESS`) |
| `[database] database` | Nombre de la base de datos |
| `[database] auth` | `sql` (usuario/contraseña) o `windows` (sesión de Windows) |
| `[database] username` / `password` | Usuario de **solo lectura** (si `auth = sql`) |
| `[database] query_timeout` | Segundos máximos por consulta (por defecto `60`) |
| `[query] all_file` | Ruta al `.sql` que lista/refresca los boletos (por defecto `queries/listado.sql`) |
| `[query] search_file` | Ruta al `.sql` de búsqueda (por defecto `queries/busqueda.sql`) |
| `[query] search_mode` | `exact` o `partial` (parcial usa `LIKE`) |
| `[query] barriers_file` | Ruta al `.sql` del reporte de barreras (por defecto `queries/barreras.sql`) |

> ⚠️ **`config.ini` NO se versiona** (está en `.gitignore`) porque guarda la contraseña
> en texto plano. Lo que se versiona es `config.ini.example`. Si cambias la estructura
> de la configuración, actualiza también la plantilla.

### Las consultas van en archivos `.sql`

El SQL **no** se escribe dentro de `config.ini` (el formato `.ini` no admite SQL
de varias líneas). En su lugar vive en la carpeta `queries/`:

- `queries/listado.sql` — la consulta de **listado/refresco**. Sin parámetros.
- `queries/busqueda.sql` — la consulta de **búsqueda**; **exactamente un `?`**,
  donde irá el número de boleto.
- `queries/barreras.sql` — el reporte de **acciones de barreras**; **exactamente dos `?`**,
  en este orden: **fecha de inicio** y **fecha de fin**.

Edítalos con cualquier editor (idealmente uno con resaltado de SQL). La tabla de la
app se adapta automáticamente a las columnas que devuelvan.

Todo usa **consultas parametrizadas** (`?`), por lo que es seguro frente a
inyección SQL. Recomendado: usar un usuario de SQL con permiso **solo de lectura**.

> ⚠️ **No escribas `?` dentro de los comentarios del `.sql`**: el driver ODBC puede
> confundirlos con parámetros y la consulta fallará con un error de número de
> parámetros incorrecto.

> Para SQL de **una sola línea** puedes, si prefieres, usar `all = ...`, `search = ...`
> y `barriers = ...` directamente en `config.ini` en lugar de las opciones `*_file`.

---

## 2. Ventanas de la aplicación

### Consulta de boletos pagados (ventana principal)
Busca por número de boleto (Enter o botón **Buscar**), **Refrescar** para recargar el
listado y **Exportar…** para guardar a **Excel o CSV**.

### Acciones de barreras (menú **Reportes → Acciones de barreras…**, o `Ctrl+B`)
Reporte por rango de **fecha y hora** (precisión de segundos):
1. Elige **Desde** y **Hasta**. Cada campo lleva fecha *y* hora, con calendario emergente;
   la hora se teclea directamente o se ajusta con las flechas.
   Por defecto: últimos 7 días, de `00:00:00` a `23:59:59`.
2. Presiona **Consultar** (o Enter).
3. Al haber resultados se habilitan **Exportar a Excel…** y **Exportar a PDF…**
   (se deshabilitan si la consulta no devuelve filas).

> Las horas se envían **tal como se ven**: si dejas **Hasta** en `08:00:00`, las acciones
> posteriores de ese día no aparecen. Un rango invertido solo por la hora también se avisa.

> 🔑 Este reporte lee la base **`janus`**, distinta de la de boletos. El usuario de SQL
> configurado necesita permiso de lectura en **ambas** bases. La consulta usa el nombre
> completo `[janus].[janus].[action_performed]`, así que no requiere un `USE janus`.

#### Ajustar el PDF

La sección `[pdf]` de `config.ini` controla cómo se ve el PDF:

| Opción | Qué hace |
|--------|----------|
| `font_size` | `auto` (el mayor que quepa) o un número fijo, p. ej. `12` |
| `min_font_size` / `max_font_size` | Límites cuando `font_size = auto` |
| `page_size` | `A4`, `A3`, `A5`, `Letter`, `Legal`, `Tabloid` |
| `orientation` | `landscape` (horizontal) o `portrait` (vertical) |

Con muchas columnas el contenido no cabe a tamaño legible sin que el texto se parta:
subir la letra hace el reporte más legible pero ocupa más páginas. Si tienes impresora
A3, `page_size = A3` da bastante más espacio.

---

## 3. Requisito en cada PC: driver ODBC

Cada equipo donde corra la app necesita el **Microsoft ODBC Driver 18 for SQL Server**
(gratuito). Descárgalo del sitio de Microsoft e instálalo. Si tienes el 17, cambia
en `config.ini`:

```
driver = ODBC Driver 17 for SQL Server
```

(La app te avisa con un mensaje claro si el driver no está instalado y te lista los disponibles.)

---

## 4. Ejecutar en desarrollo

Las dependencias se instalan en un **entorno virtual** (`.venv`), no globalmente:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

(Requiere Python 3.10 o superior.)

---

## 5. Generar el .exe (instalación sencilla)

Doble clic en **`build_exe.bat`** (o ejecútalo en una terminal). Al terminar tendrás:

```
dist\ParcoPSur.exe
dist\config.ini      <- edítalo aquí, junto al .exe
dist\queries\*.sql   <- las consultas, editables
```

Para distribuir: copia el `.exe`, el `config.ini` y la carpeta `queries\` a la
PC destino. No requiere instalar Python.

> Nota: la primera apertura del `.exe` puede tardar unos segundos (modo `--onefile`).
> Si prefieres arranque más rápido, cambia `--onefile` por `--onedir` en `build_exe.bat`
> (genera una carpeta en vez de un solo archivo).

---

## 6. Estructura del proyecto

```
ParcoPSur/
├─ main.py                 # arranque
├─ config.ini             # credenciales y rutas a las consultas (NO se versiona)
├─ config.ini.example     # plantilla sin credenciales (sí se versiona)
├─ queries/
│  ├─ listado.sql         # consulta de listado/refresco (lo editas tú)
│  ├─ busqueda.sql        # consulta de búsqueda; lleva un ? (lo editas tú)
│  └─ barreras.sql        # reporte de barreras; lleva dos ? (lo editas tú)
├─ assets/
│  └─ app.ico             # icono de la app (opcional)
├─ requirements.txt
├─ build_exe.bat          # genera el .exe
├─ .gitignore
├─ README.md
└─ app/
   ├─ config.py           # lectura de config.ini y de los .sql
   ├─ database.py         # conexión SQL Server (solo SELECT, parametrizado)
   ├─ workers.py          # worker que ejecuta una consulta
   ├─ query_runner.py     # maneja el hilo en segundo plano (UI no se congela)
   ├─ results_view.py     # tabla reutilizable + exportación a Excel/CSV/PDF
   ├─ main_window.py      # ventana principal: búsqueda de boletos
   └─ barriers_window.py  # ventana de reporte: acciones de barreras
```
