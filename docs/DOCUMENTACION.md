# Documentación técnica — ParcoPSur

**Aplicación de escritorio para consulta de boletos pagados y reporte de acciones de barreras**

| Campo | Valor |
|---|---|
| Nombre del proyecto | ParcoPSur — Consulta de Boletos Pagados |
| Repositorio | `BraulioHdzPare/app_escritorio_zeag` |
| Autor | Braulio Emmanuel Hernández Martín |
| Fecha de este documento | 21 de agosto de 2026 |

---

## Índice

1. [Definiciones y especificación de requerimientos](#1-definiciones-y-especificación-de-requerimientos)
2. [Arquitectura del sistema](#2-arquitectura-del-sistema)
3. [Diseño del modelo de datos](#3-diseño-del-modelo-de-datos)
4. [Descripción de procesos y servicios](#4-descripción-de-procesos-y-servicios-ofrecidos-por-el-sistema)
5. [Documentación técnica — resumen por módulo](#5-documentación-técnica--resumen-por-módulo)
6. [Conclusiones](#6-conclusiones)

---

## 1. Definiciones y especificación de requerimientos

### 1.1 Definición general del proyecto de software

#### Idea general (¿qué?)

ParcoPSur es una **aplicación de escritorio para Windows** que consulta información del
sistema de control de estacionamiento almacenada en **SQL Server**. Consta de **dos
ventanas**:

**A. Consulta de boletos pagados** (ventana principal, base `Opms`)

- muestra en una tabla el listado de pagos recientes,
- permite **buscar un boleto** por su número,
- permite **refrescar** los datos con un botón,
- permite **exportar** lo visible a **Excel (.xlsx)** o **CSV**.

**B. Acciones de barreras** (ventana de reporte, base `janus`)

- filtra por un rango de **fecha y hora** de inicio y fin,
- se consulta bajo demanda con el botón **Consultar** (o Enter),
- permite **exportar** a **Excel (.xlsx)** ó **PDF**.

El principio de diseño central es que **el operador nunca toca el código**: toda la
parametrización (servidor, credenciales, consultas SQL, formato del PDF) vive en archivos
de texto externos (`config.ini` y la carpeta `queries/`) que se editan con el Bloc de notas.
La tabla de la interfaz **se adapta automáticamente** a las columnas que devuelva la
consulta, de modo que cambiar el SQL no obliga a recompilar la aplicación.

#### Objetivos (¿para qué?)

- **Dar visibilidad operativa inmediata** sobre los pagos de estacionamiento y sobre las
  maniobras de barrera, sin obligar al personal a entrar a SQL Server Management Studio ni
  a pedir un reporte a Sistemas.
- **Evitar el acceso directo a la base de datos productiva**: la app se conecta con un
  usuario de **solo lectura** y ejecuta únicamente las consultas `SELECT` predefinidas.
- **Resolver aclaraciones al cliente en ventanilla**: buscar el boleto de un usuario que
  reclama un cobro, un descuento no aplicado o un pago no reconocido.
- **Auditar la operación de las barreras**: saber quién abrió o cerró qué equipo, cuándo y
  con qué motivo, dentro de una ventana de tiempo precisa (al segundo).
- **Facilitar el mantenimiento**: cuando cambie una consulta (nuevos cajeros, nuevos tipos
  de descuento), basta editar un archivo `.sql`, sin tocar Python ni regenerar el `.exe`.

#### Usuarios (¿quién?)

| Perfil | Uso que hace del sistema | Nivel técnico asumido |
|---|---|---|
| **Personal de operación / caja / administración** | Abre la app, busca un boleto, genera el reporte de barreras y exporta. | Usuario final de Windows. No necesita conocimientos técnicos. |
| **Personal de soporte / TI** | Instala el `.exe`, instala el driver ODBC y llena `config.ini` con las credenciales. | Conoce Windows, red y datos básicos de conexión a SQL Server. |
| **Desarrollador / mantenedor** | Modifica las consultas `.sql`, ajusta el código, genera el ejecutable. | Python 3.10+, SQL Server y conceptos de interfaces gráficas. |

**Este documento está dirigido principalmente al tercer perfil (desarrollador/mantenedor)**,
aunque las secciones 1.3 y 4 sirven también como guía de instalación y uso para soporte.

### 1.2 Especificación de requerimientos

#### Requisitos generales

- La aplicación debe ejecutarse en **Windows 10/11** como programa de escritorio, sin
  necesidad de instalar Python en el equipo destino.
- La distribución debe ser **portable**: copiar el `.exe`, el `config.ini` y la carpeta
  `queries/` a una PC debe bastar para que funcione.
- **Ningún dato sensible debe versionarse**: `config.ini` (que contiene la contraseña en
  texto plano) está excluido en `.gitignore`; lo que se versiona es `config.ini.example`.
- El acceso a la base de datos debe ser **estrictamente de solo lectura**.
- La interfaz debe estar **en español** y no requerir capacitación.
- La exportación a PDF **no debe agregar dependencias externas** al empaquetado.

#### Requisitos funcionales

**Ventana de boletos pagados**

| ID | Requisito | Dónde se implementa |
|---|---|---|
| RF-01 | Al abrir, la app carga automáticamente el listado de boletos pagados. | `MainWindow.__init__` → `refresh()` |
| RF-02 | El usuario puede buscar por número de boleto (botón **Buscar** o tecla Enter). | `MainWindow.search()` |
| RF-03 | La búsqueda admite modo **exacto** o **parcial** (`LIKE`), configurable. | `search_mode` en `config.ini` |
| RF-04 | Buscar con el campo vacío equivale a refrescar el listado completo. | `MainWindow.search()` |
| RF-05 | El botón **Refrescar** vuelve a ejecutar la consulta de listado. | `MainWindow.refresh()` |
| RF-06 | Los resultados se muestran en una tabla ordenable por cualquier columna. | `ResultsTable` (`QSortFilterProxyModel`) |
| RF-07 | Las columnas se generan dinámicamente a partir del resultado del `SELECT`. | `ResultsTable.populate()` |
| RF-08 | Los resultados se exportan a `.xlsx` o `.csv`, respetando el orden visible. | `MainWindow.export()` |
| RF-13 | La barra de estado indica cuántos registros se obtuvieron y a qué hora. | `MainWindow._on_results()` |

**Ventana de acciones de barreras**

| ID | Requisito | Dónde se implementa |
|---|---|---|
| RF-14 | Se abre desde el menú **Reportes → Acciones de barreras…** o con `Ctrl+B`. | `MainWindow._build_menu()` |
| RF-15 | El usuario define un rango con **fecha y hora** de inicio y fin (precisión de segundos). | `QDateTimeEdit` en `BarriersWindow` |
| RF-16 | Por defecto el rango son los últimos 7 días, de `00:00:00` a `23:59:59`. | `DIAS_POR_DEFECTO` |
| RF-17 | La consulta se dispara con el botón **Consultar** o con Enter. | `btn_query.setDefault(True)` |
| RF-18 | Si el inicio es posterior al fin (aunque sea solo por la hora), se avisa y no se consulta. | `BarriersWindow.consultar()` |
| RF-19 | Los botones de exportar están deshabilitados hasta que haya resultados. | `_enable_exports()` |
| RF-20 | Permite exportar a **Excel/CSV** y a **PDF** listo para imprimir. | `exportar()` / `exportar_pdf()` |
| RF-21 | El PDF repite el encabezado en cada página y ajusta la letra al ancho de hoja. | `results_view._export_pdf()` |
| RF-22 | El nombre del archivo y el título del PDF incluyen el rango de fecha **y hora**. | `_nombre_archivo()` / `_titulo_reporte()` |
| RF-23 | Al no haber resultados se informa y se deshabilita la exportación. | `BarriersWindow._on_results()` |

**Transversales**

| ID | Requisito | Dónde se implementa |
|---|---|---|
| RF-09 | Toda consulta se ejecuta en segundo plano; la ventana no se congela. | `QueryRunner` + `QueryWorker` |
| RF-10 | Los errores de conexión o de SQL se muestran en un cuadro de diálogo legible. | `_on_error()` de cada ventana |
| RF-11 | Si falta `config.ini`, la app lo crea con una plantilla comentada y avisa. | `config.ensure_config_exists()` |
| RF-12 | Si falta el driver ODBC, la app lo indica y lista los disponibles en la PC. | `database._check_driver()` |
| RF-24 | Los valores del usuario viajan siempre como parámetros (`?`), nunca concatenados. | `database.run_query()` |

#### Información de autoría y legacy

- **Desarrollo original**: el repositorio arranca con un único commit. No hay retro-compatibilidad que preservar.
- **No son originales las bases de datos**: el sistema **consume** el esquema de productos
  de terceros —base `Opms` (tablas `Payments`, `Transactions`, `Rebates`) y base `janus`
  (tabla `action_performed`)—. ParcoPSur **no crea, no modifica y no es dueño** de esos
  esquemas; solo lee. Cualquier cambio de versión de esos sistemas puede romper las
  consultas de `queries/`, y ese es el punto de mantenimiento más probable.

#### Alcances y limitaciones

**Dentro del alcance:**

- Consulta y búsqueda de boletos pagados, en modo **solo lectura**.
- Reporte de acciones de barreras filtrado por rango de fecha y hora.
- Exportación local a Excel, CSV y (en el reporte de barreras) PDF.
- Configuración externa de conexión, de las tres consultas SQL y del formato del PDF.

**Fuera del alcance (limitaciones conocidas):**

- **No modifica datos**: no registra pagos, no cancela boletos, no aplica descuentos, no
  acciona barreras.
- **No hay control de acceso propio**: quien abre la aplicación ve todo lo que devuelvan las
  consultas. La seguridad depende de los permisos del usuario de SQL y del acceso físico
  a la PC.
- **La contraseña de SQL se guarda en texto plano** en `config.ini`. Por eso se exige un
  usuario de solo lectura y que el archivo no se versione (ver §6).
- **Filtros solo en la ventana de barreras**: la ventana de boletos no tiene filtro por
  fecha desde la interfaz; ese recorte vive dentro de `queries/listado.sql`.
- **Ventana temporal fija en el SQL de boletos**: `queries/listado.sql` acota el periodo
  desde el `.sql`, y los descuentos se buscan solo en los últimos 2 días. No es una
  herramienta de consulta histórica tal como está configurada hoy.
- **Sin paginación**: todos los renglones del resultado se cargan en memoria. Una consulta
  amplia (meses de historia) puede tardar y consumir memoria.
- **Solo Windows**: el empaquetado (`build_exe.bat`, PyInstaller, driver ODBC de Microsoft)
  está pensado para Windows, aunque el código Python en sí es portable.
- **Una consulta a la vez por ventana**: cada ventana tiene su propio ejecutor; si ya hay
  una consulta en curso en esa ventana, las nuevas peticiones se ignoran hasta que termine.
- **Densidad del PDF**: con muchas columnas el contenido no cabe a tamaño legible sin que
  el texto se parta en varios renglones (ver §6).

### 1.3 Procedimientos

#### 1.3.1 Procedimientos de desarrollo

**Herramientas utilizadas**

| Herramienta | Uso |
|---|---|
| Python 3.10+ | Lenguaje base (mínimo declarado en el README y en `build_exe.bat`). |
| PySide6 (Qt 6) | Interfaz gráfica, modelo de tabla, hilos, señales **y generación de PDF**. |
| pyodbc | Conector ODBC hacia SQL Server. |
| openpyxl | Escritura del archivo `.xlsx` en la exportación. |
| Microsoft ODBC Driver 17/18 for SQL Server | Driver de sistema, se instala en cada PC. |
| PyInstaller | Empaquetado a un único `ParcoPSur.exe`. |
| Git / GitHub | Control de versiones. |
| SQL Server Management Studio (o similar) | Desarrollo y prueba de las consultas de `queries/`. |
| Entorno virtual (`.venv`) | Aislamiento de dependencias — **no se instala nada globalmente**. |

**Planificación — metodología seguida**

El proyecto se resolvió en pasos incrementales, priorizando desde el inicio que la parte
volátil (el SQL) quedara fuera del código compilado:

*Versión 1.0.0*

1. **Levantamiento**: identificar qué necesita ver el personal de operación y en qué
   tablas del sistema de estacionamiento vive esa información.
2. **Prototipo de la consulta**: escribir y validar el `SELECT` contra la base `Opms`
   (join de `Payments` con `Transactions`, y los descuentos de `Rebates` vía `OUTER APPLY`).
3. **Capa de datos**: aislar la conexión y la ejecución de consultas en `app/database.py`,
   con consultas parametrizadas desde el primer momento.
4. **Interfaz mínima**: ventana con tabla, búsqueda y refresco.
5. **Externalización de la configuración**: mover credenciales y SQL a `config.ini` y a
   `queries/*.sql`, con generación automática de plantilla.
6. **Asincronía**: mover la consulta a un hilo aparte para que la ventana no se congele.
7. **Exportación**: Excel y CSV a partir de lo visible en la tabla.
8. **Empaquetado y distribución**: `build_exe.bat` con PyInstaller e icono propio.
9. **Blindaje de errores**: mensajes claros para driver ausente, `config.ini` faltante,
   archivo `.sql` inexistente y errores de la base.


10. **Refactorización previa**: antes de duplicar código para la segunda ventana, se
    extrajeron la tabla + exportación (`results_view.py`) y el manejo del hilo
    (`query_runner.py`) a módulos reutilizables. La ventana principal se adaptó a ellos
    sin cambiar su comportamiento.
11. **Segunda ventana**: `barriers_window.py`, con su propia consulta parametrizada y su
    ejecutor independiente.
12. **Parametrización del SQL de barreras**: la consulta original traía las fechas fijas en
    los `DECLARE`; se sustituyeron por marcadores `?`.
13. **Exportación a PDF**: con `QPdfWriter` de PySide6, sin dependencias nuevas.
14. **Ajuste automático de la tipografía del PDF** y externalización del formato a la
    sección `[pdf]` de `config.ini`.
15. **Filtro por fecha y hora**: los campos de fecha pasaron de `QDateEdit` a
    `QDateTimeEdit`, con precisión de segundos.

#### 1.3.2 Procedimientos de instalación y prueba

**Requisitos no funcionales / restricciones del entorno**

- **Sistema operativo**: Windows 10 u 11 (64 bits).
- **Driver ODBC**: *Microsoft ODBC Driver 18 for SQL Server* (o el 17, ajustando
  `driver` en `config.ini`). Sin él la aplicación no conecta.
- **Red**: la PC debe alcanzar el servidor SQL (puerto 1433 por defecto) — misma LAN o VPN.
- **Cuenta de base de datos**: usuario **de solo lectura** con permiso sobre **ambas** bases,
  `Opms` y `janus`. Sin acceso a `janus`, la ventana de boletos funciona pero el reporte de
  barreras falla con error de permisos.
- **Cifrado**: el Driver 18 exige conexión cifrada; si el servidor no tiene certificado
  válido, debe mantenerse `trust_server_certificate = yes`.
- **Tiempos**: 10 s de espera máxima para el login (constante `LOGIN_TIMEOUT`) y
  `query_timeout` segundos (60 por defecto) para la consulta.
- **Arranque**: el `.exe` en modo `--onefile` tarda algunos segundos en abrir la primera vez.

**Obtención e instalación (para soporte / usuario final)**

*Opción A — usar el ejecutable ya compilado (recomendada en producción):*

1. Copiar a la PC destino la carpeta con `ParcoPSur.exe`, `config.ini` y `queries/`.
2. Instalar el *Microsoft ODBC Driver 18 for SQL Server* (descarga gratuita de Microsoft).
3. Abrir `config.ini` con el Bloc de notas y completar servidor, base, usuario y contraseña.
4. Doble clic en `ParcoPSur.exe`. Si `config.ini` no existiera, la app lo crea con una
   plantilla comentada, avisa dónde quedó y se cierra: hay que llenarlo y volver a abrir.

*Opción B — ejecutar desde el código fuente (desarrollo):*

```powershell
git clone https://github.com/BraulioHdzPare/app_escritorio_zeag.git
cd app_escritorio_zeag
copy config.ini.example config.ini
notepad config.ini
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

> Las dependencias se instalan **en el entorno virtual** `.venv`, nunca de forma global.

*Generar el ejecutable:*

```powershell
build_exe.bat
```

Deja `dist\ParcoPSur.exe` junto con una copia de `config.ini` y de `queries\`. Si existe
`assets\app.ico`, se usa como icono del ejecutable y de la ventana.

---

## 2. Arquitectura del sistema

### 2.1 Descripción jerárquica

El software tiene una estructura **modular por paquetes**, no monolítica. Un script de
arranque en la raíz (`main.py`) y un paquete Python `app/` con **siete módulos**, cada uno
con una responsabilidad única. La configuración y las consultas viven **fuera** del
código, como archivos de datos.

```
app_escritorio_zeag/
├─ main.py                  # Punto de entrada: arranca Qt y la ventana
├─ requirements.txt         # Dependencias de Python
├─ build_exe.bat            # Script de empaquetado (PyInstaller)
├─ config.ini.example       # Plantilla de configuración (SÍ se versiona)
├─ config.ini               # Configuración real con credenciales (NO se versiona)
├─ .gitignore
├─ README.md
├─ docs/
│  └─ DOCUMENTACION.md      # Este documento
├─ app/                     # Paquete principal
│  ├─ __init__.py           # Metadatos del paquete (__version__)
│  ├─ config.py             # Capa de configuración
│  ├─ database.py           # Capa de acceso a datos
│  ├─ workers.py            # Worker de una consulta
│  ├─ query_runner.py       # Ciclo de vida del hilo  
│  ├─ results_view.py       # Tabla reutilizable + exportación  
│  ├─ main_window.py        # Presentación: boletos pagados
│  └─ barriers_window.py    # Presentación: acciones de barreras  
├─ queries/                 # SQL externo y editable
│  ├─ listado.sql           # sin parámetros
│  ├─ busqueda.sql          # un parámetro (?)
│  └─ barreras.sql          # dos parámetros (?, ?)  
└─ assets/
   ├─ app.ico
   └─ LEEME.txt
```

La organización responde a un esquema **de tres capas** clásico:

- **Presentación** → `main_window.py`, `barriers_window.py`, `results_view.py`
- **Lógica de coordinación / concurrencia** → `query_runner.py`, `workers.py`
- **Acceso a datos** → `database.py`

con `config.py` como servicio transversal que alimenta a las tres.

> **Nota**: las dos ventanas **no** heredan una de otra. Comparten
> comportamiento por **composición**: ambas instancian un `ResultsTable` y un
> `QueryRunner`. Se prefirió composición a herencia porque los flujos de las ventanas son
> distintos (una carga sola al abrir, la otra espera parámetros del usuario) y una clase
> base común habría tenido que acomodar ambos casos con condicionales.

### 2.2 Diagrama de módulos

```mermaid
graph TD
    subgraph app["Aplicación ParcoPSur"]
        MAIN["main.py<br/><i>arranque</i>"]
        MW["main_window.py<br/><i>boletos pagados</i>"]
        BW["barriers_window.py<br/><i>acciones de barreras</i>"]
        RV["results_view.py<br/><i>tabla + exportación</i>"]
        QR["query_runner.py<br/><i>hilo</i>"]
        WK["workers.py<br/><i>worker de consulta</i>"]
        DB["database.py<br/><i>acceso a datos</i>"]
        CFG["config.py<br/><i>configuración</i>"]
    end

    subgraph ext["Recursos externos"]
        INI[("config.ini")]
        SQLF[("queries/*.sql")]
        ICO[("assets/app.ico")]
        OUT[("Exportación<br/>.xlsx / .csv / .pdf")]
    end

    SRV[("SQL Server<br/>bases Opms y janus")]
    U([Usuario])

    U --> MW
    MW -->|Ctrl+B| BW
    MAIN --> CFG
    MAIN --> MW
    MW --> RV
    BW --> RV
    MW --> QR
    BW --> QR
    QR --> WK
    WK --> DB
    DB --> CFG
    CFG --> INI
    CFG --> SQLF
    MAIN --> ICO
    DB <--> SRV
    RV --> OUT
```

> Lectura del diagrama: ninguna ventana habla directamente con la base de datos; toda
> consulta pasa por el ejecutor, que corre el worker en otro hilo, y este delega en la capa
> de datos. Las dos ventanas comparten `results_view` y `query_runner`, lo que evita
> duplicar la tabla y el manejo de hilos. La configuración es la única que toca archivos.

### 2.3 Descripción individual de los módulos

#### `main.py` — Punto de entrada

- **Propósito**: arrancar la aplicación Qt, asegurar que exista configuración y abrir la
  ventana principal.
- **Responsabilidad y restricciones**: crea el `QApplication`, asigna nombre e icono,
  verifica/crea `config.ini`, carga la configuración y muestra la ventana. **No** contiene
  lógica de negocio ni de acceso a datos. Si la configuración se acaba de crear, informa
  al usuario y termina con código `0` para que llene el archivo. Cualquier excepción de
  arranque se muestra en un diálogo crítico y devuelve código `1`.
- **Dependencias**: `PySide6`, `app.config`, `app.main_window`.

#### `app/config.py` — Capa de configuración

- **Propósito**: leer `config.ini` y los archivos `.sql`, y entregar al resto del sistema
  objetos tipados con esos valores.
- **Responsabilidad y restricciones**: resolver la ruta base (distinta si la app corre
  compilada con PyInstaller o desde el código), generar la plantilla de `config.ini` si no
  existe, leer las **tres** consultas ya sea en línea o desde archivo, leer las opciones del
  PDF y validar de forma mínima que la configuración esté completa. **No** conecta a la base
  de datos ni valida el SQL: solo lo entrega como texto.
- **Dependencias**: solo biblioteca estándar (`configparser`, `pathlib`, `sys`,
  `dataclasses`). Es el módulo más independiente del sistema.

#### `app/database.py` — Capa de acceso a datos

- **Propósito**: conectarse a SQL Server y ejecutar consultas `SELECT` parametrizadas.
- **Responsabilidad y restricciones**: armar la cadena de conexión ODBC (autenticación
  SQL o de Windows), verificar que el driver esté instalado, ejecutar la consulta con sus
  parámetros y devolver columnas y filas como estructuras de Python. Abre y **cierra** la
  conexión en cada llamada (no mantiene *pool*). **No** conoce la interfaz gráfica ni
  hilos; **no** ejecuta escrituras: la restricción se apoya en el SQL definido y en los
  permisos del usuario de base de datos.
- **Dependencias**: `pyodbc`, driver ODBC del sistema, `app.config`.

#### `app/workers.py` — Worker de una consulta

- **Propósito**: ejecutar una consulta fuera del hilo de la interfaz.
- **Responsabilidad y restricciones**: recibe la configuración de base, el SQL y los
  parámetros; corre la consulta y comunica el resultado mediante **señales de Qt**
  (`finished` con columnas y filas, `failed` con el mensaje de error). Es deliberadamente
  delgado: no interpreta datos ni construye widgets. Captura toda excepción y la convierte
  en señal de error para que nunca tumbe la aplicación.
- **Dependencias**: `PySide6.QtCore`, `app.database`, `app.config`.

#### `app/query_runner.py` — Ciclo de vida del hilo 

- **Propósito**: encapsular la creación, arranque y limpieza del `QThread`, para que las
  ventanas solo se conecten a dos señales.
- **Responsabilidad y restricciones**: admite **una consulta a la vez** (si ya hay una en
  curso, `run()` devuelve `False` sin lanzar nada), reemite las señales del worker y expone
  `stop()` para el cierre ordenado de la ventana. Detalle importante: **limpia el hilo antes
  de reemitir la señal**, de modo que quien la reciba pueda lanzar otra consulta de
  inmediato sin toparse con `is_running`.
- **Dependencias**: `PySide6.QtCore`, `app.workers`, `app.config`.

#### `app/results_view.py` — Tabla reutilizable y exportación 

- **Propósito**: la tabla de resultados y todos los formatos de exportación, compartidos por
  ambas ventanas.
- **Responsabilidad y restricciones**: expone el widget `ResultsTable` (modelo, proxy de
  ordenamiento y vista ya configurados), el poblado dinámico por columnas, la normalización
  de valores para presentación, y los tres escritores de archivo (CSV, XLSX y PDF). El
  diálogo de exportación admite `allow_pdf=False` para que la ventana de boletos ofrezca
  solo Excel y CSV. **No** conoce la base de datos ni los hilos.
- **Dependencias**: `PySide6` (Widgets, Gui, Core), `openpyxl` (importado solo al exportar
  a `.xlsx`), `csv` y `html` de la biblioteca estándar.

#### `app/main_window.py` — Presentación: boletos pagados

- **Propósito**: la ventana principal — barra de búsqueda, tabla de resultados, botones de
  refrescar y exportar, barra de estado y el menú **Reportes**.
- **Responsabilidad y restricciones**: construir la interfaz, coordinar el ejecutor de
  consultas, abrir (y reutilizar) la ventana de barreras, y deshabilitar los controles
  mientras hay una consulta en curso. **No** arma SQL por concatenación (el valor buscado
  siempre viaja como parámetro) y **no** conoce el driver ni la cadena de conexión. Guarda
  una referencia a la ventana de barreras para que no la recolecte el *garbage collector* y
  para traerla al frente si ya estaba abierta.
- **Dependencias**: `PySide6`, `app.config`, `app.query_runner`, `app.results_view`,
  `app.barriers_window`.

#### `app/barriers_window.py` — Presentación: acciones de barreras
- **Propósito**: el reporte por rango de fecha y hora.
- **Responsabilidad y restricciones**: construir la barra de filtros (dos `QDateTimeEdit`
  con calendario emergente y precisión de segundos), validar el rango, lanzar la consulta
  con las dos fechas como parámetros, y habilitar los botones de exportar **solo** cuando
  hay resultados. Es un `QDialog` no modal con su **propio** `QueryRunner`, independiente
  del de la ventana principal: ambas ventanas pueden consultar a la vez.
- **Dependencias**: `PySide6`, `app.config`, `app.query_runner`, `app.results_view`.

#### Archivos de datos que forman parte de la arquitectura

| Archivo | Rol |
|---|---|
| `config.ini` | Credenciales, driver, tiempos, rutas a consultas y formato del PDF. **No versionado.** |
| `config.ini.example` | Plantilla equivalente sin credenciales. **Sí versionado.** |
| `queries/listado.sql` | Consulta de listado/refresco. Sin parámetros. |
| `queries/busqueda.sql` | Consulta de búsqueda. Debe contener **exactamente un `?`**. |
| `queries/barreras.sql` | Reporte de barreras. Debe contener **exactamente dos `?`** (inicio, fin). |
| `assets/app.ico` | Icono del ejecutable y de la ventana. Opcional. |

### 2.4 Dependencias externas

| Dependencia | Versión mínima | Para qué se usa |
|---|---|---|
| **PySide6** | 6.6 | Enlace oficial de Qt 6 para Python: ventana, tabla, hilos, señales **y `QPdfWriter`**. |
| **pyodbc** | 5.0 | Ejecutar consultas contra SQL Server vía ODBC, con parámetros `?`. |
| **openpyxl** | 3.1 | Generar el archivo `.xlsx` al exportar. |
| **Microsoft ODBC Driver 17/18 for SQL Server** | 17 / 18 | Driver de sistema (se instala en Windows, no con pip). |
| **PyInstaller** | — | Solo en tiempo de construcción, para generar el `.exe`. |


### 2.5 Tecnologías y decisiones de diseño

| Decisión | Por qué esa y no otra |
|---|---|
| **Python + PySide6** en lugar de C#/WinForms o WPF | El equipo ya trabaja Python para automatizaciones e integraciones de datos; PySide6 da una app nativa multiplataforma con licencia LGPL y no obliga a Visual Studio ni a .NET en el equipo destino. |
| **pyodbc** en lugar de un ORM | El sistema **no** es dueño del esquema: solo ejecuta `SELECT` sobre bases de terceros. Un ORM agregaría mapeos y peso sin beneficio, y estorbaría al usar SQL avanzado (`OUTER APPLY`, `CASE`, `DATEDIFF_BIG`). |
| **Aplicación de escritorio** en lugar de web | No requiere servidor, dominio ni despliegue: se copia un `.exe`. Evita exponer la base productiva por un servicio web. |
| **Configuración en `.ini`** en lugar de JSON/YAML | El `.ini` admite comentarios (la plantilla se documenta a sí misma) y lo abre cualquiera con el Bloc de notas sin romperlo por una coma o una indentación. |
| **SQL en archivos `.sql` externos** | El formato `.ini` no admite valores multilínea, y meter el SQL en el código obligaría a recompilar el `.exe` en cada cambio. |
| **Tabla dinámica** (columnas según el `SELECT`) | Permite cambiar la consulta sin tocar Python: el requisito de mantenimiento más importante del proyecto. |
| **Consultas parametrizadas (`?`)** | Elimina el riesgo de inyección SQL, incluso con un usuario de solo lectura. |
| **Hilo aparte con `QThread` + señales** | Evita que Windows marque la ventana como "no responde". Las señales de Qt son el mecanismo seguro para volver al hilo de la interfaz. |
| **Composición (`ResultsTable`, `QueryRunner`) en lugar de una clase base de ventana** | Los flujos de las dos ventanas son distintos; una clase base común habría necesitado condicionales para acomodar ambos. Extraer los dos componentes eliminó ~130 líneas duplicadas sin acoplar las ventanas. |
| **`QPdfWriter` + `QTextDocument`** en lugar de `reportlab` | Ya viene en PySide6: cero dependencias nuevas, el `.exe` no crece, y `QTextDocument` resuelve solo la paginación y la repetición del encabezado. |
| **Ajuste automático del tamaño de letra del PDF** en lugar de un tamaño fijo | El número de columnas cambia con el `.sql`; un valor fijo sería ilegible en un caso y desperdiciaría hoja en otro. Se mide el ancho natural de la tabla y se escala. |
| **Formato del PDF en `config.ini`** en lugar de fijo en el código | Con muchas columnas la legibilidad depende del criterio de quien imprime (más letra vs. menos hojas, A4 vs. A3). Es una decisión de operación, no de programación. |
| **Nombre de tabla en 3 partes (`[janus].[janus].[…]`) en lugar de `USE janus`** | Evita cambiar el contexto de la conexión, que está abierta contra `Opms`. La consulta cruza bases sin efectos colaterales. |
| **Un `QueryRunner` por ventana** | Permite que el reporte de barreras corra mientras la ventana de boletos hace lo suyo, sin colas ni estado compartido. |
| **PyInstaller `--onefile --windowed`** | Distribución de un solo archivo, sin instalar Python ni abrir consola. Se documenta `--onedir` como alternativa si molesta el arranque lento. |
| **`config.ini` en `.gitignore`** | Contiene contraseña en texto plano; el repositorio solo lleva la plantilla. |

---

## 3. Diseño del modelo de datos

El sistema no crea ni administra un esquema propio: **lee** el de dos sistemas de terceros.
Aun así conviene distinguir tres planos de datos.

### 3.1 Datos de entrada

**(a) Configuración** — archivo `config.ini`, leído al arrancar:

| Entidad | Atributos | Descripción |
|---|---|---|
| **DbConfig** | `driver`, `server`, `database`, `auth`, `username`, `password`, `encrypt`, `trust_server_certificate`, `query_timeout` | Todo lo necesario para armar la conexión ODBC. `auth` ∈ {`sql`, `windows`}; `query_timeout` entero (60 por defecto). |
| **QueryConfig** | `all`, `search`, `search_mode`, **`barriers`** | El texto SQL de las tres consultas (ya resuelto, venga de `.ini` o de archivo) y el modo de búsqueda ∈ {`exact`, `partial`}. |
| **PdfConfig** | `font_size`, `min_font_size`, `max_font_size`, `page_size`, `orientation` | Formato del PDF. `font_size = 0` significa **automático**. `page_size` ∈ {A3, A4, A5, Letter, Legal, Tabloid}. |
| **AppConfig** | `title` | Título de la ventana. |
| **Config** | `db`, `query`, `app`, `pdf` | Agregado de las anteriores; expone la validación mínima de completitud. |

**(b) Entrada del usuario**

| Ventana | Entrada | Cómo viaja al SQL |
|---|---|---|
| Boletos | **Número de boleto** (texto) | Un parámetro. Según `search_mode`, tal cual (`exact`) o envuelto en `%…%` (`partial`). |
| Barreras | **Fecha y hora de inicio** y **de fin** | Dos parámetros `datetime` de Python, con precisión de segundos. |

En ambos casos los valores son **parámetros** de la consulta, nunca texto concatenado.

**(c) Bases de datos de origen**

*Base `Opms` — boletos pagados:*

```mermaid
erDiagram
    PAYMENTS ||--|| TRANSACTIONS : "mismo TicketNumber"
    PAYMENTS ||--o{ REBATES : "descuentos del boleto"

    PAYMENTS {
        int TicketNumber "Número de boleto"
        date Date "Fecha del pago"
        time Time "Hora del pago"
        int Amount "Monto en centavos"
        int AmountPaid "Monto pagado en centavos"
        int PayMethod "Forma de pago"
        int Id_Location "Equipo donde se pagó"
        string PreviousStationAddress "Equipo previo"
    }

    TRANSACTIONS {
        int TicketNumber "Número de boleto"
        int TransactionType "20 = entrada"
        date TransactionDateStamp "Fecha de entrada"
        time TransactionTimeStamp "Hora de entrada"
    }

    REBATES {
        int TicketId "Boleto al que aplica"
        int RebateType "Catálogo de convenio"
        decimal RebateAmount "Importe del descuento"
        date Date "Fecha del descuento"
        time Time "Hora del descuento"
    }
```

Relaciones tal como las usa la consulta:

- `Payments` **INNER JOIN** `Transactions` por `TicketNumber`, filtrando
  `TransactionType = 20` (el movimiento de **entrada** del vehículo). Un pago sin registro
  de entrada **no aparece** en el resultado.
- `Payments` **OUTER APPLY** sobre `Rebates` para traer **a lo sumo un** descuento por
  boleto (el primero por fecha y hora, dentro de los últimos 2 días). Si no hay descuento,
  el monto se reporta como `0` gracias a `COALESCE`.

*Base `janus` — acciones de barreras:*

```mermaid
erDiagram
    ACTION_PERFORMED {
        bigint timestamp "Época Unix en MILISEGUNDOS"
        string name "Acción realizada"
        string reason "Motivo"
        string status "Estatus"
        int virtual_parking_id "Equipo (barrera)"
        string user_id "Usuario que la ejecutó"
    }
```

Es una **tabla única**, sin joins. Dos particularidades importantes:

- El campo `timestamp` guarda la **época Unix en milisegundos**, no una fecha de SQL Server.
  Por eso la consulta convierte en ambos sentidos: `DATEADD(SECOND, timestamp/1000,
  '1970-01-01')` para mostrar, y `DATEDIFF_BIG(MILLISECOND, '1970-01-01', @Fecha)` para
  filtrar. `DATEDIFF_BIG` requiere **SQL Server 2016 o superior**.
- Vive en una **base distinta** a la de la conexión, por lo que se referencia con nombre de
  tres partes: `[janus].[janus].[action_performed]`.

Catálogos **codificados dentro del SQL** como `CASE`, no en tablas:

| Catálogo | Traducción |
|---|---|
| `Id_Location` → **Equipo de pago** (`Opms`) | `1–12` → Entradas 1–12; `53` → Entrada 13; `13–22` → Salidas 1–10; `23` → TPV; `24–47` → Cajeros 1–24; caso especial `PayMethod = 103` con `Id_Location = 24` → "Parco"; cualquier otro → "Otro". ⚠️ El `6` está mapeado en `listado.sql` pero **no** en `busqueda.sql` (ver §6). |
| `RebateType` → **Descuento** (`Opms`) | 1 Guardería · 2 DEXFIT · 3 Empleado · 4 Administración · 5 Hotel Aloft · 6 Casino · 7 Kavak · 8 Mercadito · 9 Garage 290 · 10 Wework · 11 Planet · 12 Sin Costo. |
| `virtual_parking_id` → **Equipo** (`janus`) | `4–15` → E1–E12; `16–25` → S1–S10. **Sin `ELSE`**: cualquier otro id se muestra vacío. |

> **Nota de mantenimiento**: al alta de un cajero, un convenio o una barrera nueva hay que
> editar estos `CASE` en los `.sql` correspondientes, o el registro aparecerá como "Otro",
> con descuento vacío o con equipo en blanco.

### 3.2 Datos internos (en memoria)

El sistema es deliberadamente **agnóstico del esquema** a partir de la capa de datos: no
tiene una clase `Boleto` ni `AccionBarrera`. El resultado de cualquier consulta se maneja
como dos estructuras genéricas que viajan juntas:

| Estructura | Tipo | Contenido |
|---|---|---|
| `columns` | lista de cadenas | Nombres de columna, tomados de la descripción del cursor ODBC. |
| `rows` | lista de listas | Un elemento por registro; los valores conservan su tipo de SQL Server. |

| Tipo original | Se muestra como |
|---|---|
| `NULL` | cadena vacía |
| `Decimal` | número de punto flotante (para que ordene como número, no como texto) |
| `datetime` | `AAAA-MM-DD HH:MM:SS` |
| `date` | `AAAA-MM-DD` |
| `bytes` / `bytearray` | su representación hexadecimal |
| cualquier otro | sin cambios |


Columnas que ve el usuario con las consultas actuales:

- **Boletos**: `Equipo pago` · `Fecha y Hora Entrada` · `Fecha y Hora Pago` · `Boleto` ·
  `Monto` · `Monto Descuento` · `Monto Pagado` · `Descuento` · `Equipo Previo`
- **Barreras**: `Accion` · `Razón` · `Estatus` · `Equipo` · `Fecha` · `Usuario`

> Los importes se dividen entre 100 en el SQL porque la base los guarda en **centavos**.

### 3.3 Datos de salida

| Salida | Formato | Detalle |
|---|---|---|
| **Tabla en pantalla** | Interfaz | Columnas dinámicas, ordenable, de solo lectura, con filas alternadas. |
| **Exportación Excel** | `.xlsx` | Una hoja nombrada según el reporte; primer renglón = encabezados. |
| **Exportación CSV** | `.csv` | Codificación `utf-8-sig` para que Excel respete los acentos. |
| **Exportación PDF** *(solo barreras)* | `.pdf` | Título, fecha de generación y conteo; tabla con encabezado repetido en cada página; formato según `[pdf]`. |
| **Barra de estado** | Texto | Cantidad de registros y hora de la última actualización, o el estado de error. |
| **Diálogos** | Ventana modal | Avisos de configuración creada, exportación realizada, rango inválido y errores de base de datos. |
| **Código de salida del proceso** | Entero | `0` normal (incluye "se creó config.ini"), `1` si falló el arranque. |

La exportación toma los datos **del modelo visible**, respetando el ordenamiento que el
usuario haya aplicado en la tabla.

**Nombres de archivo sugeridos:**

| Reporte | Patrón |
|---|---|
| Boletos | `boletos` |
| Barreras | `acciones_barreras_AAAAMMDD_HHMMSS_a_AAAAMMDD_HHMMSS` |

---

## 4. Descripción de procesos y servicios ofrecidos por el sistema

Los servicios son seis: **arrancar y configurar**, **listar/refrescar**, **buscar**,
**reportar acciones de barreras**, **exportar** y **cerrar ordenadamente**.

### 4.1 Servicio: arranque y auto-configuración

**Entrada**: ninguna (opcionalmente el `config.ini` existente).
**Salida**: ventana abierta con datos cargados, o mensaje explicando qué falta.

```mermaid
flowchart TD
    A([Inicio]) --> B[Crear aplicación Qt<br/>y asignar icono]
    B --> C{¿Existe config.ini?}
    C -- No --> D[Crear config.ini<br/>con plantilla comentada]
    D --> E[Avisar la ruta al usuario]
    E --> F([Salir, código 0])
    C -- Sí --> G[Leer config.ini<br/>y los archivos .sql]
    G --> H{¿Configuración<br/>completa?}
    H -- No --> I[Abrir ventana<br/>con aviso en barra de estado]
    H -- Sí --> J[Abrir ventana<br/>y refrescar automáticamente]
    G -- Error --> K[Diálogo de error crítico]
    K --> L([Salir, código 1])
```

Se considera "configuración completa" que haya **servidor**, que haya **consulta de
listado** y, si la autenticación es de tipo `sql`, que haya **usuario**. La consulta de
barreras **no** entra en esa validación: si falta, la app abre igual y el aviso aparece al
intentar usar el reporte.

### 4.2 Servicio: listar / refrescar

**Entrada**: ninguna (usa `queries/listado.sql`).
**Salida**: tabla poblada y conteo de registros en la barra de estado.

```
refrescar():
    si hay una consulta en curso: no hacer nada
    deshabilitar botones y campo de búsqueda
    mostrar "Cargando boletos pagados…"
    lanzar consulta_en_segundo_plano(sql_listado, sin_parámetros)
```

### 4.3 Servicio: buscar boleto

**Entrada**: número de boleto tecleado por el usuario (texto).
**Salida**: tabla con las coincidencias; `0 registro(s)` si no hay ninguna.

```
buscar():
    texto ← contenido del campo, sin espacios sobrantes
    si texto está vacío:
        refrescar()   # buscar vacío = listar todo
        terminar
    si modo_de_búsqueda = "partial":
        valor ← "%" + texto + "%"
    si no:
        valor ← texto
    lanzar consulta_en_segundo_plano(sql_búsqueda, [valor])
```

> Para usar el modo `partial` hay que cambiar además `= ?` por `LIKE ?` dentro de
> `queries/busqueda.sql`.

### 4.4 Servicio: reporte de acciones de barreras  

**Entrada**: fecha y hora de inicio y de fin, elegidas por el usuario.
**Salida**: tabla con las acciones del periodo; exportable a Excel, CSV o PDF.

```mermaid
flowchart TD
    A([Reportes → Acciones de barreras<br/>o Ctrl+B]) --> B{¿La ventana<br/>ya existe?}
    B -- Sí --> C[Traerla al frente]
    B -- No --> D[Crearla con el rango<br/>por defecto: últimos 7 días]
    C --> E[Usuario ajusta fecha y hora]
    D --> E
    E --> F([Consultar / Enter])
    F --> G{¿Hay consulta<br/>de barreras configurada?}
    G -- No --> H[Aviso: revisar barriers_file]
    G -- Sí --> I{¿inicio ≤ fin?}
    I -- No --> J[Aviso: rango inválido]
    I -- Sí --> K[Deshabilitar exportar<br/>y bloquear controles]
    K --> L[Consulta en segundo plano<br/>con inicio y fin como parámetros]
    L --> M{¿Hubo filas?}
    M -- Sí --> N[Poblar tabla<br/>habilitar Excel y PDF]
    M -- No --> O[Mensaje: sin acciones<br/>exportar sigue deshabilitado]
    L -- Error --> P[Diálogo de error]
```

**Detalles del filtro de fecha y hora:**

- Ambos extremos se editan con un `QDateTimeEdit` con calendario emergente y formato
  `dd/MM/aaaa HH:mm:ss`. La hora se teclea directamente o se ajusta con las flechas.
- **El rango por defecto** son los últimos 7 días: desde las `00:00:00` del día inicial
  hasta las `23:59:59` del actual. A partir de ahí el usuario manda: la aplicación **no
  fuerza** las horas, se envían tal cual se ven.
- La validación compara los `datetime` completos, así que un rango invertido **solo por la
  hora** dentro del mismo día también se rechaza.
- Ambos valores llegan a SQL Server como parámetros `DATETIME` (los `DECLARE` de
  `queries/barreras.sql`), nunca como texto concatenado.

### 4.5 Proceso interno: ejecución asíncrona de una consulta

Mecanismo compartido por todas las consultas de ambas ventanas:

```mermaid
sequenceDiagram
    participant U as Usuario
    participant V as Ventana<br/>(hilo de la interfaz)
    participant QR as QueryRunner
    participant TH as QThread
    participant W as QueryWorker
    participant DB as database
    participant SQL as SQL Server

    U->>V: Buscar / Refrescar / Consultar
    V->>V: Bloquear controles y mostrar estado
    V->>QR: run(config, sql, parámetros)
    alt Ya hay una consulta en curso
        QR-->>V: False (se descarta la petición)
    else Libre
        QR->>TH: Crear e iniciar hilo
        TH->>W: run()
        W->>DB: run_query(db, sql, parámetros)
        DB->>DB: Verificar driver ODBC
        DB->>SQL: Conectar y ejecutar SELECT
        SQL-->>DB: Cursor con resultados
        DB-->>W: (columnas, filas)
        alt Consulta exitosa
            W-->>QR: finished(columnas, filas)
            QR->>QR: Cerrar y limpiar el hilo
            QR-->>V: finished(columnas, filas)
            V->>V: Poblar tabla y mostrar conteo
        else Error
            W-->>QR: failed(mensaje)
            QR->>QR: Cerrar y limpiar el hilo
            QR-->>V: failed(mensaje)
            V->>V: Diálogo de error
        end
        V->>V: Rehabilitar controles
    end
```

Puntos a tener presentes al dar mantenimiento:

- **Una consulta a la vez por ventana**: cada ventana tiene su propio `QueryRunner`, así que
  el reporte de barreras puede correr mientras la ventana de boletos hace lo suyo.
- **El hilo se limpia antes de reemitir la señal**: si se hiciera al revés, un manejador que
  intentara lanzar otra consulta de inmediato se toparía con `is_running == True`.
- **Conexión por consulta**: cada ejecución abre y cierra su propia conexión. Es más lento
  que un *pool*, pero elimina el riesgo de conexiones colgadas en la base productiva.
- **Los errores no tumban la app**: el worker atrapa toda excepción y la convierte en un
  mensaje para el usuario.

### 4.6 Servicio: exportar resultados

**Entrada**: lo cargado en la tabla, más la ruta y el formato que elige el usuario.
**Salida**: archivo `.xlsx`, `.csv` o `.pdf` en disco.

```mermaid
flowchart TD
    A([Botón Exportar]) --> B{¿Hay datos<br/>en la tabla?}
    B -- No --> C[Aviso: No hay datos para exportar]
    B -- Sí --> D[Diálogo Guardar como<br/>formatos según la ventana]
    D --> E{¿El usuario<br/>eligió ruta?}
    E -- No --> F([Cancelar])
    E -- Sí --> G[Completar la extensión<br/>según el filtro elegido]
    G --> H[Tomar encabezados y filas<br/>en el orden visible]
    H --> I{Extensión}
    I -- .csv --> J[Escribir CSV en utf-8-sig]
    I -- .xlsx --> K[Escribir XLSX con openpyxl]
    I -- .pdf --> L[Generar PDF con QPdfWriter]
    J --> M[Confirmar ruta al usuario]
    K --> M
    L --> M
    J -- Error --> N[Diálogo de error al exportar]
    K -- Error --> N
    L -- Error --> N
```

Formatos ofrecidos por ventana:

| Ventana | Excel | CSV | PDF |
|---|---|---|---|
| Boletos pagados | ✅ | ✅ | ❌ |
| Acciones de barreras | ✅ | ✅ | ✅ |

#### Generación del PDF

1. Se crea el `QPdfWriter` con el tamaño de hoja y la orientación de `[pdf]`, a **300 dpi**
   y con márgenes de 8 mm.
2. **Se elige el tamaño de letra.** Si `font_size` es un número, se usa tal cual. Si es
   `auto`, se mide el ancho **natural** que ocuparía la tabla (sin estirarla) a un tamaño de
   referencia de 10 pt, y se escala proporcionalmente al ancho de página, acotado entre
   `min_font_size` y `max_font_size`.
3. Se calculan los **anchos de columna** en porcentaje, proporcionales al largo real del
   texto de cada columna (encabezado incluido), acotados entre 6 y 26 caracteres para que
   una columna larga no se coma la página ni una corta quede ilegible.
4. Se arma un HTML con la tabla y se entrega a `QTextDocument`, que resuelve la paginación.
   El `<thead>` hace que **el encabezado se repita en cada página**.

> **Punto crítico** (§6): la medición se hace con el **mismo dispositivo de destino**
> (`documentLayout().setPaintDevice(writer)`). Un `QTextDocument` suelto convierte puntos a
> píxeles a 96 dpi mientras que el PDF se genera a 300 dpi; sin ese ajuste el factor de
> escala sale inflado unas 3 veces y el tamaño calculado es ficticio.

Todos los valores se **escapan como HTML** antes de insertarse, de modo que un dato con
`<`, `>` o `&` no rompa el documento.

### 4.7 Servicio: cierre ordenado

Al cerrar cualquiera de las dos ventanas, si hay un hilo de consulta activo se le pide
terminar y se espera hasta **3 segundos** antes de cerrar. Evita que el proceso quede vivo
en segundo plano.

### 4.8 Invocación del programa

La aplicación **no recibe parámetros de línea de comandos propios**: toda su
parametrización viene de `config.ini`. Sus formas de invocación son:

```
ParcoPSur.exe                          # producción (junto a config.ini y queries/)
.\.venv\Scripts\python.exe main.py     # desarrollo, desde la raíz del proyecto
build_exe.bat                          # generar el ejecutable
```

Códigos de salida: `0` = ejecución normal o "se acaba de crear config.ini";
`1` = error de arranque (configuración ilegible, archivo `.sql` inexistente, etc.).

**Atajos de teclado:**

| Atajo | Acción |
|---|---|
| `Enter` en el campo de búsqueda | Buscar boleto |
| `Ctrl+B` | Abrir el reporte de acciones de barreras |
| `Enter` en la ventana de barreras | Consultar |
| `Esc` en la ventana de barreras | Cerrarla |

---

## 5. Documentación técnica — resumen por módulo

Manual del programador, a nivel de módulo. Todo el código está en español y comentado; el
detalle firma por firma se consulta directamente en los *docstrings* de cada archivo.

### `main.py`

Arranque de la aplicación. Expone `main()`, que devuelve el código de salida del proceso.
Secuencia: crear `QApplication` → asignar icono → asegurar `config.ini` → cargar
configuración → abrir `MainWindow` → entrar al bucle de eventos de Qt. Toda excepción se
convierte en un diálogo crítico y en el código de salida `1`.

### `app/config.py`

Servicio de configuración. Agrupa cuatro responsabilidades:

- **Resolución de rutas**: distingue si la app corre compilada (PyInstaller) o desde el
  código fuente. `config.ini` y `queries/` se buscan **siempre junto al ejecutable**,
  mientras que los recursos embebidos (el icono) se resuelven en la carpeta temporal que
  crea PyInstaller. Esta distinción es la razón de que existan dos funciones de ruta
  separadas y conviene no mezclarlas al agregar archivos nuevos.
- **Plantilla automática**: si no hay `config.ini`, se escribe uno con comentarios que
  explican cada opción; la función informa si tuvo que crearlo.
- **Lectura de consultas**: si la sección `[query]` apunta a un archivo (`all_file`,
  `search_file`, `barriers_file`), se lee ese `.sql`; si no, se toma el valor en línea, que
  solo sirve para SQL de una sola línea. Si la ruta no existe, el error indica el archivo
  buscado y la clave a revisar.
- **Tipado**: entrega estructuras (`DbConfig`, `QueryConfig`, `PdfConfig`, `AppConfig`,
  `Config`) en lugar de un diccionario suelto, más una validación mínima de completitud.

*Detalles de implementación*: el lector de `.ini` se crea **sin interpolación**, para que el
carácter `%` de las búsquedas con `LIKE` no se interprete como sintaxis del formato. La
lectura de enteros es tolerante: un valor vacío o inválido cae al valor por defecto en lugar
de reventar el arranque. `font_size` acepta además la palabra `auto`.

### `app/database.py`

Capa de acceso a datos. Ofrece dos servicios: **armar la cadena de conexión** (soporta
autenticación de SQL Server o de Windows, más las opciones de cifrado) y **ejecutar una
consulta** devolviendo columnas y filas. Antes de conectar valida que el driver ODBC
declarado exista en la PC, y si no, produce un mensaje que enumera los drivers instalados.
La conexión se cierra siempre, incluso si la consulta falla. El tiempo de espera de login
es una constante del módulo (10 s); el de la consulta es configurable.

### `app/workers.py`

Puente entre la interfaz y la base de datos. Define `QueryWorker`, un objeto de Qt con dos
señales: una de éxito, que transporta columnas y filas, y una de error, que transporta el
mensaje. Se mueve a un hilo aparte y su método de ejecución es el que se dispara al
arrancar ese hilo. No hay estado compartido más allá de los datos que recibe al
construirse, y toda excepción se traduce a señal de error.

### `app/query_runner.py`

Envoltorio del ciclo de vida del `QThread`. Define `QueryRunner`, que expone `run()`,
`is_running`, `stop()` y reemite las señales del worker. Su regla no obvia: **primero
limpia el hilo y después reemite la señal**, para que un manejador pueda encadenar otra
consulta sin bloquearse a sí mismo. Cada ventana instancia el suyo.

### `app/results_view.py`

Tabla y exportación, compartidas. Contiene:

- `normalize_value()` — la regla de presentación por celda (§3.2).
- `ResultsTable` — widget con modelo, proxy de ordenamiento y vista ya configurados
  (solo lectura, selección por renglón, filas alternadas). Expone `populate()`, `columns()`,
  `visible_rows()`, `row_count()` y los diálogos de exportación.
- `_export_csv()`, `_export_xlsx()`, `_export_pdf()` — los tres escritores. `openpyxl` se
  importa dentro de su escritor para no penalizar el arranque; lo mismo con las clases de
  PDF de Qt.
- `_column_widths()`, `_fit_font_size()`, `_build_pdf_html()` — el cálculo de la maqueta del
  PDF (§4.6).

### `app/main_window.py`

Ventana de boletos pagados. Bloques delimitados por comentarios: construcción de la interfaz
y del menú **Reportes**; acciones (buscar, refrescar, exportar, abrir barreras); coordinación
de la consulta asíncrona; manejo del estado ocupado; y cierre ordenado. Guarda la referencia
a la ventana de barreras en un atributo para reutilizarla y para que no la recolecte el
*garbage collector*.

### `app/barriers_window.py`

Ventana del reporte de barreras (`QDialog` no modal). Bloques: construcción de la barra de
filtros con los dos `QDateTimeEdit`; acción de consultar con su validación de rango; los
dos exportadores; el manejo de resultados —que habilita o deshabilita los botones de
exportar según haya filas—; y el cierre ordenado. La constante `DIAS_POR_DEFECTO` define la
ventana inicial y `FORMATO_FECHA_HORA` el formato visible de los campos.

### Puntos de extensión más probables

| Necesidad | Dónde tocar |
|---|---|
| Cambiar qué columnas se ven o el periodo consultado | `queries/*.sql` — **no requiere tocar Python ni recompilar**. |
| Dar de alta un cajero, un convenio o una barrera nueva | Los bloques `CASE` en el `.sql` correspondiente. |
| Cambiar de servidor, base o credenciales | `config.ini` en la PC destino. |
| Que el PDF salga con más letra o en A3 | Sección `[pdf]` de `config.ini`. |
| Agregar otro reporte con su propia ventana | Copiar el patrón de `barriers_window.py`: un `QDialog` con su `QueryRunner` y su `ResultsTable`, una consulta nueva en `queries/` y su clave en `[query]`. |
| Agregar un filtro nuevo a un reporte existente | El widget en la ventana correspondiente, más un `?` extra en su `.sql`. |
| Habilitar PDF también en boletos | Quitar `allow_pdf=False` en `MainWindow.export()`. |
| Agregar otro formato de exportación | `app/results_view.py`, junto a los escritores existentes. |
| Cambiar el título de la ventana | `[app] title` en `config.ini`. |
| Publicar una versión nueva | `app/__init__.py` y volver a correr `build_exe.bat`. |

---

## 6. Conclusiones

### Complicaciones encontradas y políticas adoptadas

**El SQL cambia más seguido que el programa.** Los catálogos de cajeros, convenios y
barreras se mueven con la operación. Meter esas consultas dentro del código habría
convertido cada cambio menor en una recompilación y una redistribución del `.exe`.
*Política adoptada*: sacar el SQL a archivos `.sql` externos y hacer que la tabla se arme
dinámicamente con las columnas que devuelva la consulta. Es la decisión de diseño que más
costo de mantenimiento ahorra, y la que permitió que la segunda ventana reutilizara la tabla
sin tocarla.

**El formato `.ini` no admite valores multilínea.** Fue el detonante concreto de lo
anterior: al intentar pegar la consulta completa dentro de `config.ini`, el lector la
truncaba y —peor— interpretaba la línea `INNER JOIN … ON a = b` como una clave de
configuración, provocando un error de opción duplicada que impedía **arrancar la app**.
*Política adoptada*: se conservan las dos vías —valor en línea para SQL de una sola línea, y
`*_file` para lo demás, que es la opción recomendada y la que trae la plantilla.

**El comodín `%` de `LIKE` colisiona con la sintaxis del `.ini`.** El lector estándar
interpreta `%` como interpolación de variables. *Política adoptada*: crear el lector con la
interpolación desactivada.

**Un `?` dentro de un comentario SQL cuenta como parámetro.** Al documentar
`queries/barreras.sql` se escribieron dos `?` de ejemplo en el encabezado comentado; el
driver ODBC puede leerlos como marcadores y hacer fallar la consulta por número de
parámetros incorrecto. *Política adoptada*: **nunca escribir `?` en los comentarios de los
`.sql`**, y verificar el conteo de parámetros al modificar una consulta.

**Las rutas cambian al empaquetar con PyInstaller.** En modo `--onefile` los archivos
embebidos se extraen a una carpeta temporal, mientras que `config.ini` y `queries/` deben
quedar **junto al `.exe`** para que el usuario los edite. *Política adoptada*: dos
resoluciones de ruta separadas y explícitas —una para lo editable y otra para lo embebido—,
documentadas en el propio módulo de configuración.

**Consultas lentas congelaban la ventana, y una llegó a agotar el tiempo de espera.** El
listado ordenado por fecha sin filtro obligaba a SQL Server a ordenar la tabla completa
antes de quedarse con las primeras filas, y la consulta se cortaba con
`HYT00 Query Timeout expired`. *Política adoptada*: ejecutar toda consulta en un hilo aparte
comunicado por señales; hacer configurable `query_timeout`; y —lo que realmente resuelve—
acotar el periodo dentro del `.sql`. Subir el tiempo de espera se documenta explícitamente
como paliativo, no como solución.

**Duplicar la ventana habría duplicado el mantenimiento.** Al agregar el reporte de barreras,
copiar la tabla y el manejo de hilos habría significado ~130 líneas repetidas y dos lugares
donde arreglar cada error. *Política adoptada*: refactorizar **antes** de agregar la
funcionalidad, extrayendo `ResultsTable` y `QueryRunner`, y componer en lugar de heredar.

**Medir tamaños de letra contra el dispositivo equivocado.** El ajuste automático de la
tipografía del PDF daba resultados que no se aplicaban: se comparaba el ancho de página en
píxeles de **300 dpi** contra un ancho medido por un `QTextDocument` suelto, que convierte
puntos a píxeles a **96 dpi**. El factor salía inflado unas 3 veces y los tamaños calculados
eran ficticios. *Política adoptada*: asignar el dispositivo de destino al documento de
medición (`setPaintDevice`) y **verificar midiendo**, no a ojo: la instrumentación reveló
que el contenido de 12 columnas necesita 1.9 veces el ancho de una A4 horizontal, algo que
ningún ajuste de fuente puede resolver.

**Legibilidad contra densidad en el PDF.** De lo anterior se desprende que, con muchas
columnas, o la letra es pequeña o el texto se parte en varios renglones y el reporte ocupa
más hojas. No hay una respuesta técnicamente correcta: depende de quién imprime y para qué.
*Política adoptada*: exponer el tamaño de letra, la hoja y la orientación en la sección
`[pdf]` de `config.ini`, con `auto` como valor razonable por defecto, y documentar el
compromiso en lugar de esconderlo.

**Tipos de SQL Server que no se ordenan bien como texto.** Los importes llegan como
decimales y las fechas como objetos; mostrados tal cual, la tabla los ordenaba
alfabéticamente. *Política adoptada*: una normalización única por celda, que además
resuelve nulos y binarios (§3.2). En el mismo sentido, el CSV se escribe en `utf-8-sig`
porque Excel no interpretaba los acentos correctamente sin la marca de orden de bytes.

**Credenciales en un archivo de texto.** Es el compromiso conocido del proyecto. *Política
adoptada*: exigir usuario de **solo lectura**, ejecutar únicamente `SELECT`, excluir
`config.ini` del repositorio y versionar solo la plantilla.

### Restricciones respecto del problema original

El planteamiento inicial era "una app para consultar boletos". La versión 1.0.0 se acotó
deliberadamente a **consulta de boletos pagados, solo lectura y dos consultas fijas**. La
1.1.0 amplía el alcance con un **segundo reporte** y **filtros de fecha y hora desde la
interfaz** —algo que la versión anterior listaba explícitamente como limitación—. Siguen
fuera del alcance los reportes agregados, el control de usuarios y cualquier operación de
escritura.

### Casos particulares a tener presentes

- La condición `PayMethod = 103` con `Id_Location = 24` se traduce como **"Parco"** y tiene
  prioridad sobre la lectura normal de "Cajero 1": es una regla de negocio específica del
  sitio, no un error del `CASE`.
- ⚠️ **Los `CASE` de `listado.sql` y `busqueda.sql` están desalineados**: `Id_Location = 6`
  ("Entrada 6") se dio de alta solo en `listado.sql`. Un pago de ese equipo aparece como
  "Entrada 6" en el listado pero como **"Otro"** al buscar el boleto. Al tocar un catálogo
  hay que replicar el cambio en **ambos** archivos.
- El `INNER JOIN` con las transacciones de tipo 20 implica que **un pago sin registro de
  entrada no aparece** en el listado. Si un boleto "no sale" en la app pero sí existe en la
  base, ese join es lo primero que hay que revisar.
- El `OUTER APPLY` de descuentos solo mira los **últimos 2 días**: al buscar un boleto más
  antiguo, la columna de descuento puede salir vacía aunque el descuento haya existido.
- El reporte de barreras lee la base **`janus`**, distinta de la de la conexión. El usuario
  de SQL necesita permiso de lectura en **ambas**; si solo tiene `Opms`, la ventana de
  boletos funciona y el reporte falla con error de permisos.
- El campo `timestamp` de `action_performed` está en **milisegundos** desde 1970, no en un
  tipo de fecha de SQL Server. Al modificar esa consulta hay que conservar las dos
  conversiones. `DATEDIFF_BIG` exige **SQL Server 2016+**.
- El rango del reporte de barreras **no fuerza las horas**: si el usuario deja `Hasta` en
  `08:00:00`, las acciones posteriores de ese día no salen. El valor inicial sí llega a
  `23:59:59` para que el comportamiento por defecto incluya el día completo.
- El modo de búsqueda `partial` requiere **dos cambios coordinados**: `search_mode = partial`
  en `config.ini` **y** cambiar `= ?` por `LIKE ?` en `queries/busqueda.sql`. Cambiar solo
  uno de los dos hace que la búsqueda no devuelva nada.


---

## Anexo A — Referencia rápida de `config.ini`

| Sección | Clave | Valor | Por defecto |
|---|---|---|---|
| `[database]` | `driver` | Nombre exacto del driver ODBC instalado | `ODBC Driver 18-17 for SQL Server` |
| `[database]` | `server` | IP o nombre; admite `IP,puerto` e instancias `SRV\INSTANCIA` | — |
| `[database]` | `database` | Nombre de la base | — |
| `[database]` | `auth` | `sql` o `windows` | `sql` |
| `[database]` | `username` / `password` | Credenciales (solo si `auth = sql`) | — |
| `[database]` | `encrypt` | `yes` / `no` | `yes` |
| `[database]` | `trust_server_certificate` | `yes` si el servidor no tiene certificado válido | `yes` |
| `[database]` | `query_timeout` | Segundos máximos por consulta | `60` |
| `[query]` | `all_file` | Ruta al `.sql` de listado (relativa al `config.ini`) | `queries/listado.sql` |
| `[query]` | `search_file` | Ruta al `.sql` de búsqueda (**un `?`**) | `queries/busqueda.sql` |
| `[query]` | `barriers_file` | Ruta al `.sql` del reporte de barreras (**dos `?`**) | `queries/barreras.sql` |
| `[query]` | `all` / `search` / `barriers` | SQL en línea, **una sola línea** (alternativa a los anteriores) | — |
| `[query]` | `search_mode` | `exact` o `partial` | `exact` |
| `[pdf]` | `font_size` | `auto` o un número de puntos | `auto` |
| `[pdf]` | `min_font_size` / `max_font_size` | Límites cuando `font_size = auto` | `9` / `16` |
| `[pdf]` | `page_size` | `A3`, `A4`, `A5`, `Letter`, `Legal`, `Tabloid` | `A4` |
| `[pdf]` | `orientation` | `landscape` o `portrait` | `landscape` |
| `[app]` | `title` | Título de la ventana | `Consulta de Boletos Pagados` |

## Anexo B — Diagnóstico de fallas frecuentes

| Síntoma | Causa probable | Solución |
|---|---|---|
| "No se encontró el driver ODBC…" | Driver no instalado o nombre mal escrito | Instalar el ODBC Driver 18 o 17, o copiar en `driver` uno de los que enumera el propio mensaje. |
| Error de login / tiempo agotado al conectar | Servidor incorrecto, sin red, o credenciales inválidas | Verificar `server`, la conectividad al puerto 1433 y el usuario. |
| `HYT00 Query Timeout expired` | La consulta tarda más que `query_timeout` | Acotar el periodo dentro del `.sql` (es lo que de verdad resuelve); revisar índices con el plan de ejecución. Subir `query_timeout` es solo paliativo. |
| "No se encontró el archivo de consulta…" | Ruta mal escrita en `*_file`, o la carpeta `queries/` no se copió junto al `.exe` | Corregir la ruta o copiar `queries/` junto al ejecutable. |
| `DuplicateOptionError` al abrir la app | Se pegó SQL multilínea dentro de `config.ini` | Mover el SQL a un archivo `.sql` y apuntarlo con la clave `*_file`. |
| Error de número de parámetros en una consulta | Hay `?` de más —posiblemente dentro de un **comentario** del `.sql` | Quitar los `?` de los comentarios; deben quedar solo los marcadores reales. |
| La app abre pero no carga nada, con aviso en la barra de estado | Falta servidor, consulta o usuario en `config.ini` | Completar `config.ini` y reabrir. |
| El reporte de barreras falla con error de permisos | El usuario de SQL no tiene lectura sobre la base `janus` | Otorgar permiso de solo lectura en `janus`, además de `Opms`. |
| El reporte de barreras no trae nada de un día que sí tuvo movimiento | El campo **Hasta** quedó con una hora temprana | Ajustar la hora de fin (p. ej. `23:59:59`). |
| `Invalid object name 'action_performed'` | Se quitó el nombre de tres partes de la consulta | Restaurar `[janus].[janus].[action_performed]`. |
| La búsqueda parcial no devuelve nada | Se cambió `search_mode` pero no el `= ?` por `LIKE ?` en el `.sql` | Aplicar ambos cambios. |
| Los acentos se ven mal en el CSV | Se abrió con un editor que ignora la marca de orden de bytes | Abrir con Excel, o cambiar la codificación del editor a UTF-8. |
| Un boleto existe en la base pero no aparece | No tiene transacción de entrada (tipo 20) | Revisar `Transactions` para ese boleto. |
| El PDF sale con la letra muy pequeña | Demasiadas columnas para el ancho de hoja | Poner un `font_size` fijo mayor, subir `min_font_size`, o pasar a `page_size = A3`. Ver §4.6. |
| El PDF sale con demasiadas páginas | El tamaño de letra fuerza el corte de texto | Bajar `font_size`, o usar `page_size = A3` para ganar ancho. |
