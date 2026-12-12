[app]
title = Соты для пары
package.name = honeyplanner
package.domain = org.couple.planner
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json,ttf
version = 1.0.0
requirements = python3,kivy==2.3.0,plyer,pyjnius,android
orientation = portrait
fullscreen = 0
android.permissions = INTERNET,READ_EXTERNAL_STORAGE,WRITE_EXTERNAL_STORAGE,POST_NOTIFICATIONS,SCHEDULE_EXACT_ALARM
android.api = 34
android.minapi = 24
android.ndk = 25b
android.build_tools = 34.0.0
android.accept_sdk_license = True
android.archs = arm64-v8a
android.allow_backup = True
p4a.branch = v2024.01.21

[buildozer]
log_level = 1
warn_on_root = 0
