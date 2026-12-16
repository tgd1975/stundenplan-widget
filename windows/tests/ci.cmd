@echo off
rem Baut den Kern allein und fuehrt alle Tests der Windows-App aus (dotnet test). Voraussetzung: .NET-8-SDK
rem und der Mock-Server auf Port 8765 (python3 tools\mock_untis.py 8765).
rem Die Tests laufen gegen einen eigenen Build mit dem Schalter MOCK (tests\StundenplanWidget.Tests.csproj): nur dort darf der
rem Client http://127.0.0.1 sprechen (SI-5); das ausgelieferte Programm (StundenplanWidget.csproj) kennt ihn nicht.
rem Die CI ruft diese Datei auf; Bitmaps, die die Tests zeichnen, gehoeren nach %STUNDENPLAN_BILDER%
rem (windows\tests\bilder, die CI laedt den Ordner als Artefakt hoch; ist er leer, ist das kein Fehler).
rem Rueckgabewert: 0 = alle Tests gruen.
setlocal
cd /d "%~dp0.."
rem Der Kern (alles ausser Oberflaeche und Programmstart) muss ohne System.Drawing und System.Windows.Forms uebersetzen.
dotnet build kern\Kern.csproj -c Release --nologo -v q
if errorlevel 1 (
  echo Der Kern liess sich ohne System.Drawing und System.Windows.Forms nicht uebersetzen.
  exit /b 1
)
if not exist tests\bilder mkdir tests\bilder
set "STUNDENPLAN_BILDER=%CD%\tests\bilder"
set "STUNDENPLAN_REPO=%CD%\.."
rem Abdeckung (GU-3): ist STUNDENPLAN_ABDECKUNG gesetzt (ein Ordner), misst coverlet mit und legt dort die
rem Cobertura-Berichte ab (tests\abdeckung.runsettings); ohne die Variable laeuft alles wie bisher.
if defined STUNDENPLAN_ABDECKUNG goto messen
dotnet test tests\StundenplanWidget.Tests.csproj -c Release --nologo --logger "console;verbosity=normal"
exit /b %ERRORLEVEL%
:messen
dotnet test tests\StundenplanWidget.Tests.csproj -c Release --nologo --logger "console;verbosity=normal" --collect:"XPlat Code Coverage" --settings tests\abdeckung.runsettings --results-directory "%STUNDENPLAN_ABDECKUNG%"
exit /b %ERRORLEVEL%
