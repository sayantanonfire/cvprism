@echo off
rem ==========================================================================================
rem  cvprism setup for Windows. Double-click me.
rem  Installs cvprism in a folder you choose, adds "cvprism" to your Desktop and Start menu,
rem  then opens it. Your career data is kept separately, so you can reinstall or update freely.
rem
rem  For scripts:  setup.bat /folder "D:\Apps\cvprism" /noshortcuts /noopen
rem ==========================================================================================
setlocal EnableExtensions
title cvprism setup

set "HERE=%~dp0"
if "%HERE:~-1%"=="\" set "HERE=%HERE:~0,-1%"
if defined CVPRISM_HOME (set "DATA=%CVPRISM_HOME%") else (set "DATA=%LOCALAPPDATA%\cvprism")
set "FOLDER="
set "SHORTCUTS=1"
set "OPEN=1"
set "ASK=1"

:args
if "%~1"=="" goto args_done
if /i "%~1"=="/folder" (set "FOLDER=%~2" & set "ASK=" & shift & shift & goto args)
if /i "%~1"=="/noshortcuts" (set "SHORTCUTS=" & shift & goto args)
if /i "%~1"=="/noopen" (set "OPEN=" & shift & goto args)
echo Unknown option: %~1
exit /b 2
:args_done

echo.
echo   cvprism setup
echo   =============
echo   Your career memory and honest, checkable CVs. This takes a few minutes.
echo.

rem ---- Step 1: Python --------------------------------------------------------------------
echo   Step 1 of 4: looking for Python 3.10 or newer...
set "PY="
for %%C in ("py -3" python python3) do (
  if not defined PY (
    %%~C -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1 && set "PY=%%~C"
  )
)
if not defined PY (
  echo.
  echo   Python is not installed yet. cvprism needs it once.
  echo   1. Open https://www.python.org/downloads/ and click "Download Python".
  echo   2. Run it and TICK "Add python.exe to PATH" at the bottom of the first screen.
  echo   3. Double-click setup.bat again.
  echo.
  echo   No Python wanted? Download cvprism-windows.zip from
  echo   https://github.com/sayantanonfire/cvprism/releases/latest instead: it includes everything.
  echo.
  if defined ASK pause
  exit /b 1
)
echo   Found it.

rem ---- Step 2: where to install ----------------------------------------------------------
if not defined FOLDER set "FOLDER=%LOCALAPPDATA%\Programs\cvprism"
if not defined ASK goto folder_done
echo.
echo   Step 2 of 4: where should cvprism be installed?
echo   Suggested folder: %FOLDER%
echo.
choice /c YC /n /m "  Press Y to use this folder, or C to choose another one: "
if errorlevel 2 call :pick
:folder_done
echo   Installing in: %FOLDER%

rem ---- Step 3: install -------------------------------------------------------------------
echo.
echo   Step 3 of 4: installing cvprism (the first time takes a few minutes)...
if not exist "%FOLDER%" mkdir "%FOLDER%" || goto fail
if not exist "%FOLDER%\env\Scripts\python.exe" (
  %PY% -m venv "%FOLDER%\env" || goto fail
)
set "VPY=%FOLDER%\env\Scripts\python.exe"
"%VPY%" -I "%HERE%\tools\needs_install.py" "%HERE%"
if errorlevel 1 (
  echo   cvprism is already installed there and up to date.
  goto installed
)
"%VPY%" -m pip install -q --disable-pip-version-check --upgrade pip >nul 2>&1
"%VPY%" -m pip install -q --disable-pip-version-check "%HERE%[all]"
if errorlevel 1 (
  echo   The full install didn't work; trying without the PDF and Word extras...
  "%VPY%" -m pip install -q --disable-pip-version-check "%HERE%" || goto fail
)
:installed

rem The launcher the shortcuts open.
> "%FOLDER%\Open cvprism.bat" (
  echo @echo off
  echo rem Opens cvprism. The first time, a short setup opens in your browser.
  echo "%%~dp0env\Scripts\cvprism.exe" status ^>nul 2^>^&1
  echo if errorlevel 1 "%%~dp0env\Scripts\cvprism.exe" init --web
  echo echo Opening cvprism in your browser. Keep this window open while you use it.
  echo "%%~dp0env\Scripts\cvprism.exe" app
)
if not exist "%DATA%" mkdir "%DATA%"
> "%DATA%\install-folder.txt" echo %FOLDER%

rem ---- Step 4: shortcuts -----------------------------------------------------------------
echo.
echo   Step 4 of 4: adding cvprism to your Desktop and Start menu...
if defined SHORTCUTS (
  call :shortcut "Desktop"
  call :shortcut "Programs"
) else (
  echo   Skipped.
)

echo.
echo   Done. cvprism is installed in %FOLDER%
echo   Open it any time from the "cvprism" icon on your Desktop or in the Start menu.
echo   New versions: open cvprism, then More, then Updates.
echo.
if defined OPEN call "%FOLDER%\Open cvprism.bat"
endlocal
exit /b 0

:pick
set "PICKED="
for /f "usebackq delims=" %%P in (`powershell -NoProfile -STA -Command "Add-Type -AssemblyName System.Windows.Forms; $d = New-Object System.Windows.Forms.FolderBrowserDialog; $d.Description = 'Choose where to install cvprism (a cvprism folder is made inside it)'; if ($d.ShowDialog() -eq 'OK') { $d.SelectedPath }"`) do set "PICKED=%%P"
if not defined PICKED (
  echo   No folder chosen; using the suggested one.
  exit /b 0
)
if "%PICKED:~-1%"=="\" set "PICKED=%PICKED:~0,-1%"
set "FOLDER=%PICKED%\cvprism"
exit /b 0

:shortcut
set "LNK_WHERE=%~1"
set "LNK_TARGET=%FOLDER%\Open cvprism.bat"
set "LNK_DIR=%FOLDER%"
powershell -NoProfile -Command "$s = (New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath($env:LNK_WHERE) + '\cvprism.lnk'); $s.TargetPath = $env:LNK_TARGET; $s.WorkingDirectory = $env:LNK_DIR; $s.Description = 'Open cvprism'; $s.Save()" >nul 2>&1
if errorlevel 1 (echo   Couldn't add the %~1 shortcut; open "%FOLDER%\Open cvprism.bat" instead.) else (echo   Added to %~1.)
exit /b 0

:fail
echo.
echo   Something went wrong (see the lines above). Nothing else on your computer was changed.
echo   Ask for help at https://github.com/sayantanonfire/cvprism/issues
if defined ASK pause
exit /b 1
