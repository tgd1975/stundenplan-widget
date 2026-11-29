@echo off
rem Kompiliert StundenplanWidget.exe mit dem in Windows enthaltenen C#-Compiler (.NET Framework 4.x).
rem Keine weitere Installation noetig.
setlocal
cd /d "%~dp0"
set "CSC=%WINDIR%\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
if not exist "%CSC%" set "CSC=%WINDIR%\Microsoft.NET\Framework\v4.0.30319\csc.exe"
if not exist "%CSC%" (
  echo .NET Framework 4.x wurde nicht gefunden.
  pause
  exit /b 1
)
"%CSC%" /nologo /target:winexe /optimize+ /codepage:65001 /win32icon:app.ico /out:StundenplanWidget.exe ^
  /r:System.dll /r:System.Drawing.dll /r:System.Windows.Forms.dll /r:System.Web.Extensions.dll /r:System.Security.dll ^
  src\*.cs
if errorlevel 1 (
  echo.
  echo Kompilieren fehlgeschlagen.
  pause
  exit /b 1
)
echo.
echo Fertig: %~dp0StundenplanWidget.exe
pause
