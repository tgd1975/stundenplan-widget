@echo off
rem Uebersetzt alle windows\tests\*.cs mit dem eingebauten C#-Compiler und fuehrt sie aus.
rem Voraussetzung: der Mock-Server laeuft auf Port 8765. Die Tests laufen gegen einen eigenen Test-Build
rem (tests\StundenplanWidget.exe, mit /define:MOCK: nur dort darf der Client http://127.0.0.1 sprechen, SI-5);
rem das ausgelieferte windows\StundenplanWidget.exe (build.cmd) enthaelt diese Ausnahme nicht.
rem Die CI ruft diese Datei auf; Bitmaps, die die Tests zeichnen, gehoeren nach %STUNDENPLAN_BILDER%
rem (windows\tests\bilder, die CI laedt den Ordner als Artefakt hoch; ist er leer, ist das kein Fehler).
rem Rueckgabewert: 0 = alle Tests gruen.
setlocal
cd /d "%~dp0.."
set "CSC=%WINDIR%\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
if not exist "%CSC%" set "CSC=%WINDIR%\Microsoft.NET\Framework\v4.0.30319\csc.exe"
if not exist "%CSC%" (
  echo .NET Framework 4.x wurde nicht gefunden.
  exit /b 1
)
set "RSP=tests\decor-resources.rsp"
type nul > "%RSP%"
for %%f in (..\assets\decor\*.png) do echo /resource:..\assets\decor\%%~nxf,decor.%%~nxf>> "%RSP%"
"%CSC%" /nologo /target:winexe /define:MOCK /codepage:65001 /out:tests\StundenplanWidget.exe ^
  /r:System.dll /r:System.Drawing.dll /r:System.Windows.Forms.dll /r:System.Web.Extensions.dll /r:System.Security.dll ^
  @%RSP% src\*.cs
set "RC=%ERRORLEVEL%"
del "%RSP%" >nul 2>&1
if not "%RC%"=="0" (
  echo Test-Build liess sich nicht kompilieren.
  exit /b 1
)
rem Der Kern (alles ausser Oberflaeche und Programmstart) muss ohne System.Drawing und System.Windows.Forms uebersetzen.
set "CORERSP=tests\core-sources.rsp"
type nul > "%CORERSP%"
for %%f in (src\*.cs) do call :core "%%f"
"%CSC%" /nologo /target:library /codepage:65001 /out:tests\core.dll /r:System.dll /r:System.Web.Extensions.dll /r:System.Security.dll @%CORERSP%
set "RC=%ERRORLEVEL%"
del "%CORERSP%" >nul 2>&1
if not "%RC%"=="0" (
  echo Der Kern liess sich ohne System.Drawing und System.Windows.Forms nicht uebersetzen.
  exit /b 1
)
"%CSC%" /nologo /codepage:65001 /out:tests\test.exe /r:tests\StundenplanWidget.exe /r:System.Web.Extensions.dll /r:System.Drawing.dll /r:System.Windows.Forms.dll tests\*.cs
if errorlevel 1 (
  echo Tests liessen sich nicht kompilieren.
  exit /b 1
)
if not exist tests\bilder mkdir tests\bilder
set "STUNDENPLAN_BILDER=%CD%\tests\bilder"
tests\test.exe
exit /b %ERRORLEVEL%

:core
for %%u in (App.cs About.cs Painter.cs SettingsForm.cs WidgetForm.cs Program.cs) do if /i "%~nx1"=="%%u" exit /b 0
echo %~1>> "%CORERSP%"
exit /b 0
