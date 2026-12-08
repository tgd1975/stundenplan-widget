@echo off
rem Uebersetzt alle windows\tests\*.cs mit dem eingebauten C#-Compiler und fuehrt sie aus.
rem Voraussetzung: windows\StundenplanWidget.exe ist gebaut (build.cmd) und der Mock-Server laeuft auf Port 8765.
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
if not exist StundenplanWidget.exe (
  echo StundenplanWidget.exe fehlt - erst build.cmd ausfuehren.
  exit /b 1
)
"%CSC%" /nologo /codepage:65001 /out:tests\test.exe /r:StundenplanWidget.exe /r:System.Web.Extensions.dll tests\*.cs
if errorlevel 1 (
  echo Tests liessen sich nicht kompilieren.
  exit /b 1
)
copy /y StundenplanWidget.exe tests\ >nul
if not exist tests\bilder mkdir tests\bilder
set "STUNDENPLAN_BILDER=%CD%\tests\bilder"
tests\test.exe
exit /b %ERRORLEVEL%
