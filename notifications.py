import os
from datetime import datetime, timedelta
from kivy.utils import platform

try:
    from plyer import notification
except Exception:
    notification = None


def send_instant_notification(title, message):
    """Отправляет локальное уведомление на Android или десктопе (без рекламы и сторонних SDK)."""
    if notification:
        try:
            notification.notify(
                title=title,
                message=message,
                app_name="Соты для пары",
                timeout=10
            )
            return True
        except Exception:
            pass
    print(f"[NOTIFICATION] {title}: {message}")
    return False


def schedule_android_reminder(title, message, trigger_dt: datetime):
    """
    Планирует точное отложенное уведомление через нативный Android AlarmManager
    или отправляет сразу, если время уже наступило.
    """
    now = datetime.now()
    if trigger_dt <= now:
        return send_instant_notification(title, message)

    if platform == "android":
        try:
            from jnius import autoclass
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            Context = autoclass("android.content.Context")
            Intent = autoclass("android.content.Intent")
            PendingIntent = autoclass("android.app.PendingIntent")
            AlarmManager = autoclass("android.app.AlarmManager")
            System = autoclass("java.lang.System")

            context = PythonActivity.mActivity
            alarm_manager = context.getSystemService(Context.ALARM_SERVICE)

            intent = Intent(context, PythonActivity)
            intent.putExtra("reminder_title", title)
            intent.putExtra("reminder_message", message)

            req_code = int(trigger_dt.timestamp()) % 100000
            flags = PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE
            pending_intent = PendingIntent.getActivity(context, req_code, intent, flags)

            delay_ms = int((trigger_dt - now).total_seconds() * 1000)
            trigger_at_millis = System.currentTimeMillis() + delay_ms

            alarm_manager.set(AlarmManager.RTC_WAKEUP, trigger_at_millis, pending_intent)
            return True
        except Exception as e:
            print(f"[Android Alarm Fallback] {e}")

    # Резервный вариант для тестирования на ПК
    print(f"[SCHEDULED FOR {trigger_dt.strftime('%Y-%m-%d %H:%M')}] {title}: {message}")
    return True


def check_upcoming_events(storage):
    """
    Проверяет при запуске приложения приближающиеся дни рождения, праздники
    и напоминания о бронировании, формируя сводное уведомление.
    """
    today = datetime.now().date()
    alerts = []

    # 1. Проверка памятных дат и праздников
    for date_str, events in storage.data.get("special_dates", {}).items():
        try:
            ev_date = datetime.strptime(date_str, "%Y-%m-%d").date()
            days_left = (ev_date - today).days
            for ev in events:
                remind_days = int(ev.get("remind_days", 2))
                if 0 <= days_left <= remind_days:
                    when_txt = "сегодня!" if days_left == 0 else f"через {days_left} дн."
                    alerts.append(f"🎉 {ev['title']} — {when_txt}")
        except Exception:
            continue

    # 2. Проверка напоминаний о бронировании в планах
    for date_str, items in storage.data.get("my_plans", {}).items():
        for item in items:
            rem = item.get("reminder")
            if rem:
                try:
                    rem_dt = datetime.strptime(rem, "%Y-%m-%d %H:%M")
                    if rem_dt.date() <= today:
                        alerts.append(f"📌 Пора забронировать: {item['title']} (на {date_str})")
                except Exception:
                    continue

    if alerts:
        send_instant_notification(
            "Напоминание планера",
            "
".join(alerts[:3])
        )
    return alerts


def share_file_android(filepath, title="Отправить план партнеру"):
    """Открывает системное окно Android 'Поделиться' для отправки JSON-файла в мессенджер."""
    if not os.path.exists(filepath):
        return False

    if platform == "android":
        try:
            from jnius import autoclass
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            Intent = autoclass("android.content.Intent")
            Uri = autoclass("android.net.Uri")
            File = autoclass("java.io.File")
            StrictMode = autoclass("android.os.StrictMode")

            # Разрешаем передачу file:// URI между приложениями на современных Android
            builder = autoclass("android.os.StrictMode$VmPolicy$Builder")()
            StrictMode.setVmPolicy(builder.build())

            activity = PythonActivity.mActivity
            file_obj = File(filepath)
            uri = Uri.fromFile(file_obj)

            intent = Intent(Intent.ACTION_SEND)
            intent.setType("application/json")
            intent.putExtra(Intent.EXTRA_STREAM, uri)
            chooser = Intent.createChooser(intent, title)
            activity.startActivity(chooser)
            return True
        except Exception as e:
            print(f"[Share Error] {e}")
            return False

    print(f"[DESKTOP SHARE] Файл готов к отправке: {filepath}")
    return True
