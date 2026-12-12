import os
from datetime import datetime, timedelta
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.checkbox import CheckBox
from kivy.uix.popup import Popup
from kivy.uix.spinner import Spinner
from kivy.core.window import Window
from kivy.utils import get_color_from_hex, platform
from kivy.metrics import dp

from models import PlannerStorage, SEASON_LABELS
from widgets import HoneyCalendarGrid, DayFlowerSelector
from notifications import (
    check_upcoming_events,
    schedule_android_reminder,
    share_file_android
)

Window.clearcolor = (0.10, 0.11, 0.14, 1)

MONTH_NAMES_RU = [
    "", "Январь", "Февраль", "Март", "Апрель", "Май", "Июнь",
    "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь"
]

POPULAR_EMOJIS = ["🎾", "🎭", "☕", "🧭", "🎨", "🎬", "🍽️", "🏔️", "🚲", "🎲", "🧖", "🏖️", "🎸", "🚀", "🍷", "❄️"]
PRESET_COLORS = ["#FF7A00", "#8A2BE2", "#2ECC71", "#00B4D8", "#E74C3C", "#F1C40F", "#E84393", "#1ABC9C"]


def request_android_permissions():
    if platform == "android":
        try:
            from android.permissions import request_permissions, Permission
            perms = [
                Permission.READ_EXTERNAL_STORAGE,
                Permission.WRITE_EXTERNAL_STORAGE,
                "android.permission.POST_NOTIFICATIONS",
                "android.permission.SCHEDULE_EXACT_ALARM"
            ]
            request_permissions(perms)
        except Exception as e:
            print(f"[Permissions] {e}")


class StyledButton(Button):
    def __init__(self, bg_hex="#2A2E3B", **kwargs):
        super().__init__(**kwargs)
        self.background_normal = ""
        self.background_down = ""
        self.border = (0, 0, 0, 0)
        self.background_color = get_color_from_hex(bg_hex)
        self.color = (1, 1, 1, 1)
        self.bold = True



class CalendarScreen(Screen):
    def __init__(self, storage, **kwargs):
        super().__init__(**kwargs)
        self.storage = storage
        now = datetime.now()
        self.cur_year = now.year
        self.cur_month = now.month

        root = BoxLayout(orientation="vertical", padding=dp(8), spacing=dp(6))

        # Верхняя панель навигации по месяцам
        top_bar = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6))
        btn_prev = StyledButton(text="<", size_hint_x=None, width=dp(46), bg_hex="#252834")
        btn_prev.bind(on_press=lambda *a: self.change_month(-1))

        self.lbl_month = Label(text="", font_size=dp(18), bold=True)

        btn_next = StyledButton(text=">", size_hint_x=None, width=dp(46), bg_hex="#252834")
        btn_next.bind(on_press=lambda *a: self.change_month(1))

        top_bar.add_widget(btn_prev)
        top_bar.add_widget(self.lbl_month)
        top_bar.add_widget(btn_next)
        root.add_widget(top_bar)

        # Переключатель пространств: Мой / Партнер / Сравнение
        space_bar = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(4))
        self.btn_my = StyledButton(text="Мой план", bg_hex="#3A6EA5", font_size=dp(13))
        self.btn_partner = StyledButton(text="Партнер", bg_hex="#252834", font_size=dp(13))
        self.btn_compare = StyledButton(text="Сравнение", bg_hex="#252834", font_size=dp(13))

        self.btn_my.bind(on_press=lambda *a: self.set_space("my_plans"))
        self.btn_partner.bind(on_press=lambda *a: self.set_space("partner_plans"))
        self.btn_compare.bind(on_press=lambda *a: self.set_space("compare"))

        space_bar.add_widget(self.btn_my)
        space_bar.add_widget(self.btn_partner)
        space_bar.add_widget(self.btn_compare)
        root.add_widget(space_bar)

        # Гексагональная сетка месяца
        self.cal_grid = HoneyCalendarGrid(
            storage=self.storage,
            year=self.cur_year,
            month=self.cur_month,
            on_day_selected=self.open_day_view
        )
        root.add_widget(self.cal_grid)

        # Нижняя панель экспорта/импорта
        io_bar = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(6))
        self.btn_export_mode = StyledButton(text="Экспорт дней", bg_hex="#2A2E3B", font_size=dp(13))
        self.btn_export_mode.bind(on_press=self.toggle_export_mode)

        btn_import = StyledButton(text="Импорт партнера", bg_hex="#2A2E3B", font_size=dp(13))
        btn_import.bind(on_press=self.open_import_popup)

        io_bar.add_widget(self.btn_export_mode)
        io_bar.add_widget(btn_import)
        root.add_widget(io_bar)

        self.add_widget(root)
        self.update_header()

    def update_header(self):
        self.lbl_month.text = f"{MONTH_NAMES_RU[self.cur_month]} {self.cur_year}"

    def change_month(self, delta):
        m = self.cur_month + delta
        y = self.cur_year
        if m < 1:
            m = 12
            y -= 1
        elif m > 12:
            m = 1
            y += 1
        self.cur_month = m
        self.cur_year = y
        self.cal_grid.year = y
        self.cal_grid.month = m
        self.update_header()

    def set_space(self, space_name):
        self.cal_grid.view_space = space_name
        self.btn_my.background_color = get_color_from_hex("#3A6EA5" if space_name == "my_plans" else "#252834")
        self.btn_partner.background_color = get_color_from_hex("#3A6EA5" if space_name == "partner_plans" else "#252834")
        self.btn_compare.background_color = get_color_from_hex("#3A6EA5" if space_name == "compare" else "#252834")

    def toggle_export_mode(self, *args):
        if not self.cal_grid.export_selection_mode:
            self.cal_grid.export_selection_mode = True
            self.cal_grid.selected_for_export = []
            self.btn_export_mode.text = "Отправить выбранное (0)"
            self.btn_export_mode.background_color = get_color_from_hex("#2ECC71")
            self.cal_grid.bind(selected_for_export=self._on_export_count_change)
        else:
            dates = list(self.cal_grid.selected_for_export)
            self.cal_grid.export_selection_mode = False
            self.btn_export_mode.text = "Экспорт дней"
            self.btn_export_mode.background_color = get_color_from_hex("#2A2E3B")
            if dates:
                if platform == "android":
                    from jnius import autoclass
                    PythonActivity = autoclass("org.kivy.android.PythonActivity")
                    cache_dir = PythonActivity.mActivity.getExternalCacheDir().getAbsolutePath()
                    export_file = os.path.join(cache_dir, "shared_plan.json")
                else:
                    export_file = os.path.join(os.path.dirname(self.storage.filepath), "shared_plan.json")
                self.storage.export_selected_dates(dates, export_file)
                share_file_android(export_file)


    def _on_export_count_change(self, instance, val):
        if self.cal_grid.export_selection_mode:
            self.btn_export_mode.text = f"Отправить выбранное ({len(val)})"

    def open_day_view(self, date_str):
        day_screen = self.manager.get_screen("day")
        day_screen.load_date(date_str)
        self.manager.current = "day"

    def open_import_popup(self, *args):
        box = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(8))
        box.add_widget(Label(
            text="Укажите путь к полученному файлу shared_plan.json\n(например, из папки Download):",
            size_hint_y=None, height=dp(48), halign="center"
        ))
        default_dl = "/sdcard/Download/shared_plan.json" if platform == "android" else "shared_plan.json"
        path_input = TextInput(text=default_dl, multiline=False, size_hint_y=None, height=dp(40))
        box.add_widget(path_input)

        status_lbl = Label(text="", size_hint_y=None, height=dp(28), color=(0.4, 0.9, 0.5, 1))
        box.add_widget(status_lbl)

        btns = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(8))
        popup = Popup(title="Импорт плана партнера", content=box, size_hint=(0.9, 0.45))

        def do_import(*a):
            try:
                count = self.storage.import_partner_plans(path_input.text.strip())
                self.set_space("compare")
                self.cal_grid.rebuild()
                popup.dismiss()
            except Exception as e:
                status_lbl.text = f"Ошибка: {e}"
                status_lbl.color = (1, 0.4, 0.4, 1)

        btn_ok = StyledButton(text="Загрузить", bg_hex="#2ECC71")
        btn_ok.bind(on_press=do_import)
        btn_cancel = StyledButton(text="Отмена", bg_hex="#444857")
        btn_cancel.bind(on_press=popup.dismiss)

        btns.add_widget(btn_ok)
        btns.add_widget(btn_cancel)
        box.add_widget(btns)
        popup.open()


class DayScreen(Screen):
    """Экран дня: 'Цветок сот' + список выбранных дел + гранулярное слияние с планом партнера."""
    def __init__(self, storage, **kwargs):
        super().__init__(**kwargs)
        self.storage = storage
        self.current_date = ""

        root = BoxLayout(orientation="vertical", padding=dp(8), spacing=dp(6))

        # Шапка дня
        header = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(6))
        btn_back = StyledButton(text="<- Календарь", size_hint_x=0.34, bg_hex="#252834", font_size=dp(13))
        btn_back.bind(on_press=self.go_back)

        self.lbl_date = Label(text="", font_size=dp(16), bold=True)

        btn_clear = StyledButton(text="Очистить", size_hint_x=0.28, bg_hex="#8E2A2A", font_size=dp(13))
        btn_clear.bind(on_press=self.clear_current_day)

        header.add_widget(btn_back)
        header.add_widget(self.lbl_date)
        header.add_widget(btn_clear)
        root.add_widget(header)

        # Цветок сот (выбранный день в центре, категории вокруг)
        self.flower = DayFlowerSelector(
            storage=self.storage,
            size_hint_y=0.52,
            on_category_tap=self.on_category_tapped
        )
        root.add_widget(self.flower)

        # Кнопка слияния, если на эту дату есть предложения партнера
        self.btn_merge_partner = StyledButton(
            text="Сравнить и объединить с планом партнера",
            size_hint_y=None, height=dp(38),
            bg_hex="#00B4D8", font_size=dp(13)
        )
        self.btn_merge_partner.bind(on_press=self.open_merge_popup)
        root.add_widget(self.btn_merge_partner)

        # Список запланированных на день дел и событий
        self.plan_scroll = ScrollView(size_hint_y=0.40)
        self.plan_list = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(4))
        self.plan_list.bind(minimum_height=self.plan_list.setter("height"))
        self.plan_scroll.add_widget(self.plan_list)
        root.add_widget(self.plan_scroll)

        self.add_widget(root)

    def load_date(self, date_str):
        self.current_date = date_str
        self.lbl_date.text = date_str
        self.flower.date_str = date_str
        self.refresh_day_list()

    def refresh_day_list(self):
        self.plan_list.clear_widgets()
        self.flower.rebuild()

        partner_items = self.storage.data.get("partner_plans", {}).get(self.current_date, [])
        self.btn_merge_partner.disabled = len(partner_items) == 0
        self.btn_merge_partner.opacity = 1.0 if partner_items else 0.35

        # Особые даты (праздники / ДР)
        for ev in self.storage.data.get("special_dates", {}).get(self.current_date, []):
            lbl = Label(
                text=f"🎂 Событие: {ev['title']}",
                size_hint_y=None, height=dp(28),
                color=(1.0, 0.65, 0.80, 1), bold=True, font_size=dp(13)
            )
            self.plan_list.add_widget(lbl)

        my_items = self.storage.data.get("my_plans", {}).get(self.current_date, [])
        if not my_items:
            self.plan_list.add_widget(Label(
                text="Нажмите на соту категории выше, чтобы добавить занятие",
                size_hint_y=None, height=dp(36), color=(0.65, 0.68, 0.75, 1), font_size=dp(13)
            ))
            return

        for item in my_items:
            cat = self.storage.get_category(item["cat_id"])
            emoji = cat["emoji"] if cat else "•"
            row = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(4))

            rem_mark = " 🔔" if item.get("reminder") else ""
            lbl = Label(
                text=f"{emoji} {item['title']}{rem_mark}",
                halign="left", valign="middle", font_size=dp(14)
            )
            lbl.bind(size=lbl.setter("text_size"))

            btn_rem = StyledButton(text="Напомнить", size_hint_x=None, width=dp(88), bg_hex="#3A6EA5", font_size=dp(12))
            btn_rem.bind(on_press=lambda inst, it=item: self.open_reminder_popup(it))

            btn_del = StyledButton(text="X", size_hint_x=None, width=dp(36), bg_hex="#7A2828", font_size=dp(13))
            btn_del.bind(on_press=lambda inst, it=item: self.remove_item(it))

            row.add_widget(lbl)
            row.add_widget(btn_rem)
            row.add_widget(btn_del)
            self.plan_list.add_widget(row)

    def remove_item(self, item):
        self.storage.toggle_activity(self.current_date, item["cat_id"], {"id": item["act_id"], "title": item["title"]})
        self.refresh_day_list()

    def clear_current_day(self, *args):
        self.storage.clear_day(self.current_date, "my_plans")
        self.refresh_day_list()

    def on_category_tapped(self, payload):
        cat = payload["category"]
        if payload["blocked"]:
            p = Popup(
                title="Категория заблокирована",
                content=Label(text=payload["reason"], halign="center"),
                size_hint=(0.82, 0.28)
            )
            p.open()
            return

        month_num = int(self.current_date.split("-")[1])
        activities = self.storage.get_seasonal_activities(cat["id"], month_num)
        selected_ids = {it["act_id"] for it in self.storage.data.get("my_plans", {}).get(self.current_date, [])}

        box = BoxLayout(orientation="vertical", padding=dp(8), spacing=dp(6))
        scroll = ScrollView()
        grid = GridLayout(cols=1, size_hint_y=None, spacing=dp(6))
        grid.bind(minimum_height=grid.setter("height"))

        popup = Popup(title=f"{cat['emoji']} {cat['name']} (по сезону)", content=box, size_hint=(0.92, 0.72))

        for act in activities:
            is_sel = act["id"] in selected_ids
            btn = StyledButton(
                text=f"{'✓ ' if is_sel else ''}{act['title']}",
                size_hint_y=None, height=dp(44),
                bg_hex=cat["color"] if is_sel else "#2A2E3B",
                font_size=dp(14)
            )

            def on_pick(inst, a=act):
                ok, msg = self.storage.toggle_activity(self.current_date, cat["id"], a)
                if ok:
                    popup.dismiss()
                    self.refresh_day_list()
                else:
                    inst.text = msg

            btn.bind(on_press=on_pick)
            grid.add_widget(btn)

        scroll.add_widget(grid)
        box.add_widget(scroll)

        btn_close = StyledButton(text="Закрыть", size_hint_y=None, height=dp(40), bg_hex="#444857")
        btn_close.bind(on_press=popup.dismiss)
        box.add_widget(btn_close)
        popup.open()

    def open_reminder_popup(self, item):
        box = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(8))
        box.add_widget(Label(
            text=f"Напомнить забронировать:\n«{item['title']}»\nЗа сколько дней до {self.current_date}?",
            halign="center"
        ))
        days_input = TextInput(text="2", input_filter="int", multiline=False, size_hint_y=None, height=dp(40))
        box.add_widget(days_input)

        popup = Popup(title="Напоминание о бронировании", content=box, size_hint=(0.85, 0.42))

        def save_rem(*a):
            days_before = int(days_input.text or 1)
            event_dt = datetime.strptime(self.current_date, "%Y-%m-%d")
            rem_dt = (event_dt - timedelta(days=days_before)).replace(hour=12, minute=0)
            item["reminder"] = rem_dt.strftime("%Y-%m-%d %H:%M")
            self.storage.save()
            schedule_android_reminder(
                "Бронирование досуга",
                f"Не забудьте забронировать: {item['title']} на {self.current_date}",
                rem_dt
            )
            popup.dismiss()
            self.refresh_day_list()

        btn_save = StyledButton(text="Включить уведомление", size_hint_y=None, height=dp(42), bg_hex="#2ECC71")
        btn_save.bind(on_press=save_rem)
        box.add_widget(btn_save)
        popup.open()

    def open_merge_popup(self, *args):
        """Гранулярное слияние: чеклист своих дел и предложений партнера."""
        my_items = self.storage.data.get("my_plans", {}).get(self.current_date, [])
        partner_items = self.storage.data.get("partner_plans", {}).get(self.current_date, [])

        box = BoxLayout(orientation="vertical", padding=dp(8), spacing=dp(6))
        box.add_widget(Label(
            text="Отметьте пункты, которые хотите оставить на этот день:",
            size_hint_y=None, height=dp(32), font_size=dp(13)
        ))

        scroll = ScrollView()
        list_box = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(4))
        list_box.bind(minimum_height=list_box.setter("height"))

        checkbox_pairs = []

        def add_section(header_txt, items, default_checked):
            if not items:
                return
            list_box.add_widget(Label(text=header_txt, size_hint_y=None, height=dp(28), bold=True, color=(0.5, 0.85, 1, 1)))
            for it in items:
                row = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(6))
                cb = CheckBox(active=default_checked, size_hint_x=None, width=dp(36))
                lbl = Label(text=it["title"], halign="left", valign="middle", font_size=dp(14))
                lbl.bind(size=lbl.setter("text_size"))
                row.add_widget(cb)
                row.add_widget(lbl)
                list_box.add_widget(row)
                checkbox_pairs.append((cb, it))

        add_section("Мой текущий план:", my_items, True)
        add_section("Предложения партнера:", partner_items, False)

        scroll.add_widget(list_box)
        box.add_widget(scroll)

        popup = Popup(title=f"Слияние планов ({self.current_date})", content=box, size_hint=(0.94, 0.76))

        def apply_merge(*a):
            chosen = []
            seen_act_ids = set()
            for cb, it in checkbox_pairs:
                if cb.active and it["act_id"] not in seen_act_ids:
                    chosen.append(it)
                    seen_act_ids.add(it["act_id"])
            self.storage.merge_day_selection(self.current_date, chosen)
            popup.dismiss()
            self.refresh_day_list()

        btns = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(8))
        btn_apply = StyledButton(text="Применить выбранное", bg_hex="#2ECC71")
        btn_apply.bind(on_press=apply_merge)
        btn_cancel = StyledButton(text="Отмена", bg_hex="#444857")
        btn_cancel.bind(on_press=popup.dismiss)
        btns.add_widget(btn_apply)
        btns.add_widget(btn_cancel)
        box.add_widget(btns)
        popup.open()

    def go_back(self, *args):
        cal_screen = self.manager.get_screen("calendar")
        cal_screen.cal_grid.rebuild()
        self.manager.current = "calendar"


class CategoriesScreen(Screen):
    """Конструктор категорий, сезонных занятий и правил совместимости."""
    def __init__(self, storage, **kwargs):
        super().__init__(**kwargs)
        self.storage = storage

        root = BoxLayout(orientation="vertical", padding=dp(8), spacing=dp(6))

        top = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(6))
        top.add_widget(Label(text="Категории и идеи", font_size=dp(17), bold=True))
        btn_new = StyledButton(text="+ Категория", size_hint_x=0.42, bg_hex="#2ECC71", font_size=dp(13))
        btn_new.bind(on_press=lambda *a: self.open_category_editor(None))
        top.add_widget(btn_new)
        root.add_widget(top)

        self.scroll = ScrollView()
        self.cat_list = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(8))
        self.cat_list.bind(minimum_height=self.cat_list.setter("height"))
        self.scroll.add_widget(self.cat_list)
        root.add_widget(self.scroll)

        self.add_widget(root)

    def on_pre_enter(self, *args):
        self.rebuild()

    def rebuild(self):
        self.cat_list.clear_widgets()
        for cat in self.storage.data.get("categories", []):
            card = BoxLayout(orientation="vertical", size_hint_y=None, padding=dp(8), spacing=dp(4))
            card.bind(minimum_height=card.setter("height"))

            head = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(4))
            lbl = Label(
                text=f"{cat['emoji']} {cat['name']} ({len(cat['activities'])})",
                bold=True, halign="left", valign="middle", font_size=dp(15),
                color=get_color_from_hex(cat["color"])
            )
            lbl.bind(size=lbl.setter("text_size"))

            btn_add_act = StyledButton(text="+ Идея", size_hint_x=None, width=dp(68), bg_hex="#3A6EA5", font_size=dp(12))
            btn_add_act.bind(on_press=lambda inst, c=cat: self.open_add_activity_popup(c))

            btn_edit = StyledButton(text="Изм.", size_hint_x=None, width=dp(54), bg_hex="#2A2E3B", font_size=dp(12))
            btn_edit.bind(on_press=lambda inst, c=cat: self.open_category_editor(c))

            btn_del = StyledButton(text="X", size_hint_x=None, width=dp(34), bg_hex="#7A2828", font_size=dp(12))
            btn_del.bind(on_press=lambda inst, cid=cat["id"]: self.delete_cat(cid))

            head.add_widget(lbl)
            head.add_widget(btn_add_act)
            head.add_widget(btn_edit)
            head.add_widget(btn_del)
            card.add_widget(head)

            for act in cat["activities"]:
                arow = BoxLayout(size_hint_y=None, height=dp(28), padding=(dp(12), 0, 0, 0))
                s_names = ", ".join(SEASON_LABELS.get(s, s) for s in act.get("seasons", ["all"]))
                albl = Label(
                    text=f"• {act['title']} [{s_names}]",
                    halign="left", valign="middle", font_size=dp(12), color=(0.82, 0.84, 0.9, 1)
                )
                albl.bind(size=albl.setter("text_size"))

                adel = StyledButton(text="-", size_hint_x=None, width=dp(28), bg_hex="#3A2525", font_size=dp(12))
                adel.bind(on_press=lambda inst, cid=cat["id"], aid=act["id"]: self.delete_act(cid, aid))

                arow.add_widget(albl)
                arow.add_widget(adel)
                card.add_widget(arow)

            self.cat_list.add_widget(card)

    def delete_cat(self, cat_id):
        self.storage.delete_category(cat_id)
        self.rebuild()

    def delete_act(self, cat_id, act_id):
        self.storage.delete_activity(cat_id, act_id)
        self.rebuild()

    def open_add_activity_popup(self, cat):
        box = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(8))
        title_in = TextInput(hint_text="Название занятия...", multiline=False, size_hint_y=None, height=dp(40))
        box.add_widget(title_in)

        season_spin = Spinner(
            text="Круглый год",
            values=list(SEASON_LABELS.values()),
            size_hint_y=None, height=dp(40)
        )
        box.add_widget(season_spin)

        popup = Popup(title=f"Новая идея в «{cat['name']}»", content=box, size_hint=(0.88, 0.42))

        def save_act(*a):
            if not title_in.text.strip():
                return
            rev_map = {v: k for k, v in SEASON_LABELS.items()}
            s_code = rev_map.get(season_spin.text, "all")
            self.storage.add_activity(cat["id"], title_in.text.strip(), [s_code])
            popup.dismiss()
            self.rebuild()

        btn_ok = StyledButton(text="Добавить", size_hint_y=None, height=dp(42), bg_hex="#2ECC71")
        btn_ok.bind(on_press=save_act)
        box.add_widget(btn_ok)
        popup.open()

    def open_category_editor(self, cat):
        is_new = cat is None
        box = BoxLayout(orientation="vertical", padding=dp(8), spacing=dp(6))

        name_in = TextInput(text="" if is_new else cat["name"], hint_text="Название категории", multiline=False, size_hint_y=None, height=dp(38))
        emoji_in = TextInput(text="✨" if is_new else cat["emoji"], hint_text="Эмодзи (например 🎾)", multiline=False, size_hint_y=None, height=dp(38))
        tags_in = TextInput(text="#досуг" if is_new else " ".join(cat.get("tags", [])), hint_text="Теги через пробел (#актив)", multiline=False, size_hint_y=None, height=dp(38))
        color_spin = Spinner(text="#FF7A00" if is_new else cat["color"], values=PRESET_COLORS, size_hint_y=None, height=dp(38))

        box.add_widget(name_in)
        box.add_widget(emoji_in)
        box.add_widget(tags_in)
        box.add_widget(color_spin)

        box.add_widget(Label(text="Блокировать категории (режим матрицы):", size_hint_y=None, height=dp(26), font_size=dp(12)))
        incomp_checks = {}
        existing_incomp = set() if is_new else set(cat.get("incompatible_ids", []))
        for other in self.storage.data["categories"]:
            if not is_new and other["id"] == cat["id"]:
                continue
            r = BoxLayout(size_hint_y=None, height=dp(30))
            cb = CheckBox(active=(other["id"] in existing_incomp), size_hint_x=None, width=dp(36))
            r.add_widget(cb)
            r.add_widget(Label(text=f"{other['emoji']} {other['name']}", halign="left", font_size=dp(13)))
            box.add_widget(r)
            incomp_checks[other["id"]] = cb

        popup = Popup(title="Новая категория" if is_new else "Редактировать категорию", content=box, size_hint=(0.92, 0.80))

        def save_cat(*a):
            if not name_in.text.strip():
                return
            incomp_list = [cid for cid, cb in incomp_checks.items() if cb.active]
            tags_list = [t.strip() for t in tags_in.text.split() if t.strip()]
            payload = {
                "id": None if is_new else cat["id"],
                "name": name_in.text.strip(),
                "emoji": emoji_in.text.strip() or "✨",
                "vector_icon": "star",
                "color": color_spin.text,
                "tags": tags_list,
                "incompatible_ids": incomp_list
            }
            self.storage.add_or_update_category(payload)
            popup.dismiss()
            self.rebuild()

        btn_save = StyledButton(text="Сохранить", size_hint_y=None, height=dp(42), bg_hex="#2ECC71")
        btn_save.bind(on_press=save_cat)
        box.add_widget(btn_save)
        popup.open()


class SettingsAndEventsScreen(Screen):
    """Настройки логики конфликтов, иконок и управление праздниками/днями рождения."""
    def __init__(self, storage, **kwargs):
        super().__init__(**kwargs)
        self.storage = storage

        scroll = ScrollView()
        box = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(8), size_hint_y=None)
        box.bind(minimum_height=box.setter("height"))

        box.add_widget(Label(text="Настройки логики и интерфейса", font_size=dp(17), bold=True, size_hint_y=None, height=dp(34)))

        # Режим конфликтов
        self.btn_mode = StyledButton(text="", size_hint_y=None, height=dp(42), bg_hex="#3A6EA5", font_size=dp(13))
        self.btn_mode.bind(on_press=self.toggle_conflict_mode)
        box.add_widget(self.btn_mode)

        # Тип иконок (Эмодзи / Вектор)
        self.btn_icons = StyledButton(text="", size_hint_y=None, height=dp(42), bg_hex="#2A2E3B", font_size=dp(13))
        self.btn_icons.bind(on_press=self.toggle_icon_mode)
        box.add_widget(self.btn_icons)

        # Памятные даты и дни рождения
        box.add_widget(Label(text="Добавить День рождения / Праздник", font_size=dp(16), bold=True, size_hint_y=None, height=dp(34)))
        self.ev_date_in = TextInput(hint_text="Дата (ГГГГ-ММ-ДД, например 2026-05-14)", multiline=False, size_hint_y=None, height=dp(38))
        self.ev_title_in = TextInput(hint_text="Название (День рождения, Годовщина...)", multiline=False, size_hint_y=None, height=dp(38))
        self.ev_days_in = TextInput(text="3", hint_text="Напомнить за N дней", input_filter="int", multiline=False, size_hint_y=None, height=dp(38))

        btn_add_ev = StyledButton(text="Сохранить памятную дату", size_hint_y=None, height=dp(40), bg_hex="#2ECC71", font_size=dp(13))
        btn_add_ev.bind(on_press=self.add_special_event)

        box.add_widget(self.ev_date_in)
        box.add_widget(self.ev_title_in)
        box.add_widget(self.ev_days_in)
        box.add_widget(btn_add_ev)

        # Загрузка праздников по URL (.json или .ics)
        box.add_widget(Label(text="Загрузка календаря праздников (URL .json / .ics)", font_size=dp(15), bold=True, size_hint_y=None, height=dp(34)))
        self.url_in = TextInput(hint_text="https://example.com/holidays_2026.ics", multiline=False, size_hint_y=None, height=dp(38))
        btn_load_url = StyledButton(text="Загрузить праздники с сайта", size_hint_y=None, height=dp(40), bg_hex="#00B4D8", font_size=dp(13))
        btn_load_url.bind(on_press=self.load_holidays_url)

        self.lbl_status = Label(text="", size_hint_y=None, height=dp(30), color=(0.5, 0.9, 0.6, 1), font_size=dp(13))

        box.add_widget(self.url_in)
        box.add_widget(btn_load_url)
        box.add_widget(self.lbl_status)

        scroll.add_widget(box)
        self.add_widget(scroll)
        self.sync_buttons()

    def sync_buttons(self):
        mode = self.storage.data["settings"].get("conflict_mode", "matrix")
        mode_txt = "Матрица исключений" if mode == "matrix" else "По тегам нагрузки"
        self.btn_mode.text = f"Правила блокировок: {mode_txt}"

        imode = self.storage.data["settings"].get("icon_mode", "emoji")
        self.btn_icons.text = f"Значки в сотах: {'Эмодзи' if imode == 'emoji' else 'Векторные коды'}"

    def toggle_conflict_mode(self, *a):
        cur = self.storage.data["settings"].get("conflict_mode", "matrix")
        self.storage.data["settings"]["conflict_mode"] = "tags" if cur == "matrix" else "matrix"
        self.storage.save()
        self.sync_buttons()

    def toggle_icon_mode(self, *a):
        cur = self.storage.data["settings"].get("icon_mode", "emoji")
        self.storage.data["settings"]["icon_mode"] = "vector" if cur == "emoji" else "emoji"
        self.storage.save()
        self.sync_buttons()

    def add_special_event(self, *a):
        d_str = self.ev_date_in.text.strip()
        title = self.ev_title_in.text.strip()
        days = int(self.ev_days_in.text or 2)
        if not d_str or not title:
            self.lbl_status.text = "Заполните дату и название"
            return
        self.storage.add_special_date(d_str, title, "birthday", days)
        self.ev_title_in.text = ""
        self.lbl_status.text = f"Добавлено: {title} ({d_str})"

    def load_holidays_url(self, *a):
        url = self.url_in.text.strip()
        if not url:
            return
        try:
            cnt = self.storage.import_holidays_from_url(url)
            self.lbl_status.text = f"Загружено праздников: {cnt}"
        except Exception as e:
            self.lbl_status.text = f"Ошибка загрузки: {e}"


class HoneyPlannerApp(App):
    def build(self):
        self.title = "Соты для пары"
        request_android_permissions()
        self.storage = PlannerStorage(self.user_data_dir)
        check_upcoming_events(self.storage)

        root = BoxLayout(orientation="vertical")
        self.sm = ScreenManager()

        self.sm.add_widget(CalendarScreen(self.storage, name="calendar"))
        self.sm.add_widget(DayScreen(self.storage, name="day"))
        self.sm.add_widget(CategoriesScreen(self.storage, name="categories"))
        self.sm.add_widget(SettingsAndEventsScreen(self.storage, name="settings"))

        root.add_widget(self.sm)

        # Нижняя панель навигации
        nav = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(2))
        b_cal = StyledButton(text="Календарь", bg_hex="#1E222B", font_size=dp(13))
        b_cat = StyledButton(text="Категории", bg_hex="#1E222B", font_size=dp(13))
        b_set = StyledButton(text="Настройки / Даты", bg_hex="#1E222B", font_size=dp(13))

        b_cal.bind(on_press=lambda *a: setattr(self.sm, "current", "calendar"))
        b_cat.bind(on_press=lambda *a: setattr(self.sm, "current", "categories"))
        b_set.bind(on_press=lambda *a: setattr(self.sm, "current", "settings"))

        nav.add_widget(b_cal)
        nav.add_widget(b_cat)
        nav.add_widget(b_set)
        root.add_widget(nav)

        return root


if __name__ == "__main__":
    HoneyPlannerApp().run()
