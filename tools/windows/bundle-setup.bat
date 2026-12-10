@echo off
rem ==========================================================================================
rem  cvprism setup (Windows download). Double-click me.
rem  Copies cvprism to a folder you choose, adds "cvprism" to your Desktop and Start menu,
rem  then opens it. Nothing else to install: Python is included.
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

if not exist "%HERE%\python\python.exe" (
  echo.
  echo   Please unzip cvprism-windows.zip first: right-click it, choose "Extract All...",
  echo   then double-click setup.bat inside the new folder.
  echo.
  if defined ASK pause
  exit /b 1
)

echo.
echo   cvprism setup
echo   =============
echo   Your career memory and honest, checkable CVs. Python is included: nothing else to install.
echo.

rem ---- Step 1: where to install ----------------------------------------------------------
if not defined FOLDER set "FOLDER=%LOCALAPPDATA%\Programs\cvprism"
if not defined ASK goto folder_done
echo   Step 1 of 3: where should cvprism be installed?
echo   Suggested folder: %FOLDER%
echo.
choice /c YC /n /m "  Press Y to use this folder, or C to choose another one: "
if errorlevel 2 call :pick
:folder_done
echo   Installing in: %FOLDER%

rem ---- Step 2: copy ----------------------------------------------------------------------
echo.
echo   Step 2 of 3: copying cvprism (about a minute)...
if /i "%FOLDER%"=="%HERE%" (
  echo   It's already here.
  goto copied
)
if not exist "%FOLDER%" mkdir "%FOLDER%" || goto fail
robocopy "%HERE%" "%FOLDER%" /E /NFL /NDL /NJH /NJS /NP /R:1 /W:1 >nul
if errorlevel 8 goto fail
:copied
if not exist "%DATA%" mkdir "%DATA%"
> "%DATA%\install-folder.txt" echo %FOLDER%

rem ---- Step 3: shortcuts -----------------------------------------------------------------
echo.
echo   Step 3 of 3: adding cvprism to your Desktop and Start menu...
if defined SHORTCUTS (
  call :shortcut "Desktop"
  call :shortcut "Programs"
) else (
  echo   Skipped.
)

echo.
echo   Done. cvprism is installed in %FOLDER%
echo   Open it any time from the "cvprism" icon on your Desktop or in the Start menu.
echo   You can delete the downloaded zip and this unzipped folder now.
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
