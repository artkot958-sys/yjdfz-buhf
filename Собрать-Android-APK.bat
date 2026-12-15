@echo off
setlocal EnableExtensions
chcp 65001 >nul
cd /d "%~dp0"
title Сборка APK — Меню и бюджет

echo ==============================================
echo   Сборка Android APK — Меню и бюджет
echo ==============================================
echo.

where java >nul 2>nul
if errorlevel 1 (
  echo ОШИБКА: Java не найдена.
  echo Установите Android Studio и JDK 17, затем откройте проект в Android Studio.
  echo Этот BAT-файл не является Windows-приложением и сам по себе APK не собирает.
  pause
  exit /b 1
)

set "GRADLE_CMD="
where gradle >nul 2>nul
if not errorlevel 1 set "GRADLE_CMD=gradle"

if not defined GRADLE_CMD (
  for %%G in ("%USERPROFILE%\.gradle\wrapper\dists\gradle-*\*\*\bin\gradle.bat") do (
    if exist "%%~fG" set "GRADLE_CMD=%%~fG"
  )
)

if not defined GRADLE_CMD (
  echo Gradle не найден. Откройте проект в Android Studio и дождитесь Gradle Sync,
  echo либо установите Gradle и добавьте его в PATH.
  pause
  exit /b 1
)

echo Используется Gradle: %GRADLE_CMD%
echo Собираем debug APK...
call "%GRADLE_CMD%" assembleDebug
if errorlevel 1 (
  echo.
  echo Сборка завершилась с ошибкой. Проверьте Android SDK 35 и JDK 17.
  pause
  exit /b 1
)

echo.
echo ГОТОВО: %~dp0app\build\outputs\apk\debug\app-debug.apk
start "" "%~dp0app\build\outputs\apk\debug"
pause
