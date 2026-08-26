# ParcoPSur — Consulta de Boletos Pagados

Aplicación de escritorio para **Windows 10/11** que consulta boletos pagados de un
sistema de estacionamiento almacenados en **SQL Server**. Permite buscar por número
de boleto, refrescar la lista con un botón y exportar los resultados a **Excel/CSV**.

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

> ⚠️ **`config.ini` NO se versiona** (está en `.gitignore`) porque guarda la contraseña
> en texto plano. Lo que se versiona es `config.ini.example`. Si cambias la estructura
> de la configuración, actualiza también la plantilla.

### Las consultas van en archivos `.sql`

El SQL **no** se escribe dentro de `config.ini` (el formato `.ini` no admite SQL
de varias líneas). En su lugar vive en la carpeta `queries/`:

- `queries/listado.sql` — la consulta de **listado/refresco**.
- `queries/busqueda.sql` — la consulta de **búsqueda**; **debe contener exactamente un `?`**
  donde irá el número de boleto.

Edítalos con cualquier editor (idealmente uno con resaltado de SQL). La tabla de la
app se adapta automáticamente a las columnas que devuelvan.

La búsqueda usa **consultas parametrizadas** (`?`), por lo que es segura frente a
inyección SQL. Recomendado: usar un usuario de SQL con permiso **solo de lectura**.

> Para SQL de **una sola línea** puedes, si prefieres, usar `all = ...` y `search = ...`
> directamente en `config.ini` en lugar de `all_file` / `search_file`.

---

## 2. Requisito en cada PC: driver ODBC

Cada equipo donde corra la app necesita el **Microsoft ODBC Driver 18 for SQL Server**
(gratuito). Descárgalo del sitio de Microsoft e instálalo. Si tienes el 17, cambia
en `config.ini`:

```
driver = ODBC Driver 17 for SQL Server
```

(La app te avisa con un mensaje claro si el driver no está instalado y te lista los disponibles.)

---

## 3. Ejecutar en desarrollo

```powershell
python -m pip install -r requirements.txt
python main.py
```

(Requiere Python 3.10 o superior.)

---

## 4. Generar el .exe (instalación sencilla)

Doble clic en **`build_exe.bat`** (o ejecútalo en una terminal). Al terminar tendrás:

```
dist\ParcoPSur.exe
dist\config.ini      <- edítalo aquí, junto al .exe
```

Para distribuir: copia esos **dos archivos** (`ParcoPSur.exe` y `config.ini`) a la
PC destino. No requiere instalar Python.

> Nota: la primera apertura del `.exe` puede tardar unos segundos (modo `--onefile`).
> Si prefieres arranque más rápido, cambia `--onefile` por `--onedir` en `build_exe.bat`
> (genera una carpeta en vez de un solo archivo).

---

## 5. Estructura del proyecto

```
ParcoPSur/
├─ main.py                 # arranque
├─ config.ini             # credenciales y rutas a las consultas (NO se versiona)
├─ config.ini.example     # plantilla sin credenciales (sí se versiona)
├─ queries/
│  ├─ listado.sql         # consulta de listado/refresco (lo editas tú)
│  └─ busqueda.sql        # consulta de búsqueda; lleva un ? (lo editas tú)
├─ assets/
│  └─ app.ico             # icono de la app (opcional)
├─ requirements.txt
├─ build_exe.bat          # genera el .exe
├─ .gitignore
├─ README.md
└─ app/
   ├─ config.py           # lectura de config.ini y de los .sql
   ├─ database.py         # conexión SQL Server (solo SELECT, parametrizado)
   ├─ workers.py          # hilo en segundo plano (UI no se congela)
   └─ main_window.py      # interfaz: búsqueda, tabla, refrescar, exportar
```
