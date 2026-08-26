@echo off
REM ============================================================
REM  Genera el ejecutable ParcoPSur.exe con PyInstaller.
REM  Requiere tener Python 3.10+ instalado.
REM ============================================================

echo Instalando dependencias...
python -m pip install --upgrade pip
python -m pip install -r requirements.txt pyinstaller
if errorlevel 1 goto error

echo.
echo Compilando ParcoPSur.exe ...
REM  Si existe assets\app.ico se usa como icono del .exe y se incrusta
REM  para mostrarlo tambien en la ventana / barra de tareas.
if exist assets\app.ico (
    pyinstaller --noconfirm --onefile --windowed --name ParcoPSur --icon "assets\app.ico" --add-data "assets\app.ico;assets" main.py
) else (
    echo  ^(No se encontro assets\app.ico: se compila SIN icono personalizado.^)
    pyinstaller --noconfirm --onefile --windowed --name ParcoPSur main.py
)
if errorlevel 1 goto error

echo.
echo ============================================================
echo  LISTO. El ejecutable esta en:  dist\ParcoPSur.exe
echo.
echo  IMPORTANTE: junto al .exe (en dist\) deben quedar el archivo
echo  config.ini y la carpeta queries\ . Edita ahi credenciales y SQL.
echo ============================================================
copy /Y config.ini dist\config.ini >nul
if not exist dist\queries mkdir dist\queries
copy /Y queries\*.sql dist\queries\ >nul
echo  (Ya se copiaron config.ini y queries\ a dist\ por conveniencia.)
goto end

:error
echo.
echo  Ocurrio un error. Revisa los mensajes de arriba.

:end
pause
