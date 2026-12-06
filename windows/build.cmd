@echo off
rem Kompiliert StundenplanWidget.exe mit dem in Windows enthaltenen C#-Compiler (.NET Framework 4.x).
rem Keine weitere Installation noetig.
rem   build.cmd       Doppelklick: wartet am Ende auf eine Taste
rem   build.cmd /ci   ohne Pause, Rueckgabewert 1 bei Fehlern (fuer automatische Builds)
setlocal
cd /d "%~dp0"
set "CI="
if /i "%~1"=="/ci" set "CI=1"
set "CSC=%WINDIR%\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
if not exist "%CSC%" set "CSC=%WINDIR%\Microsoft.NET\Framework\v4.0.30319\csc.exe"
if not exist "%CSC%" (
  echo .NET Framework 4.x wurde nicht gefunden.
  goto fail
)

rem Schmuckbilder fuer das Design "Jahreszeiten und Feste" einbetten:
rem im Release-ZIP liegen sie in decor\, im Repository in ..\assets\decor\
set "DECOR="
if exist "decor\*.png" (
  set "DECOR=decor"
) else if exist "..\assets\decor\*.png" (
  set "DECOR=..\assets\decor"
)
set "RSP=decor-resources.rsp"
type nul > "%RSP%"
if defined DECOR (
  for %%f in ("%DECOR%\*.png") do echo /resource:%DECOR%\%%~nxf,decor.%%~nxf>> "%RSP%"
) else (
  echo Hinweis: Schmuckbilder nicht gefunden - das Design "Jahreszeiten und Feste" zeigt dann keine Bilder.
)

"%CSC%" /nologo /target:winexe /optimize+ /codepage:65001 /win32icon:app.ico /out:StundenplanWidget.exe ^
  /r:System.dll /r:System.Drawing.dll /r:System.Windows.Forms.dll /r:System.Web.Extensions.dll /r:System.Security.dll ^
  @%RSP% src\*.cs
set "RC=%ERRORLEVEL%"
del "%RSP%" >nul 2>&1
if not "%RC%"=="0" (
  echo.
  echo Kompilieren fehlgeschlagen.
  goto fail
)
echo.
echo Fertig: StundenplanWidget.exe
if not defined CI pause
exit /b 0

:fail
if not defined CI pause
exit /b 1
