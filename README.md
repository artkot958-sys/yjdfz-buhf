# Меню & бюджет — Android (Kotlin + Jetpack Compose)

Нативное офлайн-приложение для подбора простого меню и списка покупок под бюджет. Встроенные примеры рецептов и средних цен находятся в `MainActivity.kt`; интернет-разрешения и сетевые API не используются. Параметры рецепта учитывают выбранное оборудование и отмеченные ограничения. Цены демонстрационные/ориентировочные.

## Структура

```text
.
├── settings.gradle.kts
├── build.gradle.kts
├── gradle.properties
└── app
    ├── build.gradle.kts
    └── src/main
        ├── AndroidManifest.xml
        └── java/ru/menubudget/MainActivity.kt
```

## Сборка APK

1. Откройте корневую папку проекта в Android Studio (актуальная версия с поддержкой AGP 8.7.3).
2. Установите Android SDK 35 и JDK 17, дождитесь Gradle Sync.
3. Для установки на телефон выберите **Build → Build Bundle(s) / APK(s) → Build APK(s)**.
4. APK появится в `app/build/outputs/apk/debug/app-debug.apk`. Для публикации используйте **Build → Generate Signed Bundle / APK** и подпишите release-сборку.

Также из корня проекта с установленным Android SDK: `gradle assembleDebug`.

Портретная ориентация закреплена в манифесте. Состояние списка покупок и сохранённый снимок плана хранятся локально через SharedPreferences.
