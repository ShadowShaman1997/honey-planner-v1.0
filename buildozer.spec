[app]
title = Соты для пары
package.name = honeyplanner
package.domain = org.couple.planner
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json,ttf
version = 1.0.0

# Без рекламы, трекеров и сторонних SDK
requirements = python3,kivy==2.3.0,plyer,pyjnius

orientation = portrait
fullscreen = 0

android.permissions = INTERNET,READ_EXTERNAL_STORAGE,WRITE_EXTERNAL_STORAGE,POST_NOTIFICATIONS,SCHEDULE_EXACT_ALARM
android.api = 33
android.minapi = 24
android.ndk = 25b
android.archs = arm64-v8a,armeabi-v7a
android.allow_backup = True

[buildozer]
log_level = 2
warn_on_root = 0
