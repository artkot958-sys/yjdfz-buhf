@echo off
chcp 65001 >nul
cd /d "%~dp0"
where gradle >nul 2>nul
if errorlevel 1 (
  echo Gradle not found. Open this project in Android Studio, install JDK 17 and Android SDK 35, then sync Gradle.
  pause
  exit /b 1
)
gradle assembleDebug
if errorlevel 1 pause & exit /b 1
echo APK: %~dp0app\build\outputs\apk\debug\app-debug.apk
start "" "%~dp0app\build\outputs\apk\debug"
pause
