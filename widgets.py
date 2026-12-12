import math
import calendar
from datetime import date, datetime
from kivy.uix.widget import Widget
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.graphics import Color, Mesh, Line, Ellipse
from kivy.properties import (
    StringProperty, ListProperty, NumericProperty, BooleanProperty, ObjectProperty
)
from kivy.utils import get_color_from_hex
from kivy.animation import Animation
from kivy.metrics import dp


def get_hex_vertices(cx, cy, radius, pointy_top=True):
    """Вычисляет 6 вершин правильного шестиугольника."""
    vertices = []
    start_angle = 30 if pointy_top else 0
    for i in range(6):
        angle_rad = math.radians(start_angle + 60 * i)
        vx = cx + radius * math.cos(angle_rad)
        vy = cy + radius * math.sin(angle_rad)
        vertices.append((vx, vy))
    return vertices


def point_in_hex(px, py, cx, cy, radius):
    """Проверяет, попадает ли нажатие пальцем внутрь шестиугольника."""
    dx = abs(px - cx)
    dy = abs(py - cy)
    if dx > radius * math.sqrt(3) / 2 or dy > radius:
        return False
    return (radius * math.sqrt(3) / 2 - dx) * math.sqrt(3) >= (dy - radius / 2)


class HexTile(Widget):
    """Базовый виджет одной соты с поддержкой нажатия, цвета, рамки и индикаторов."""
    text = StringProperty("")
    subtext = StringProperty("")
    fill_color = ListProperty([0.18, 0.20, 0.25, 1])
    border_color = ListProperty([0.35, 0.38, 0.45, 1])
    border_width = NumericProperty(1.5)
    radius = NumericProperty(dp(34))
    is_selected = BooleanProperty(False)
    is_blocked = BooleanProperty(False)
    is_special = BooleanProperty(False)
    dot_colors = ListProperty([])
    partner_dot_colors = ListProperty([])
    font_size_main = NumericProperty(dp(16))
    on_press_callback = ObjectProperty(None, allownone=True)
    payload = ObjectProperty(None, allownone=True)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.size_hint = (None, None)
        self._update_size()

        self.main_label = Label(
            text=self.text,
            font_size=self.font_size_main,
            bold=True,
            halign="center",
            valign="middle",
            color=(1, 1, 1, 1)
        )
        self.sub_label = Label(
            text=self.subtext,
            font_size=dp(10),
            halign="center",
            valign="middle",
            color=(0.85, 0.85, 0.9, 0.9)
        )
        self.add_widget(self.main_label)
        self.add_widget(self.sub_label)

        self.bind(
            pos=self._redraw, size=self._redraw, radius=self._on_radius,
            fill_color=self._redraw, border_color=self._redraw,
            is_selected=self._redraw, is_blocked=self._redraw,
            is_special=self._redraw, dot_colors=self._redraw,
            partner_dot_colors=self._redraw,
            text=self._sync_labels, subtext=self._sync_labels,
            font_size_main=self._sync_labels
        )

    def _on_radius(self, *args):
        self._update_size()
        self._redraw()

    def _update_size(self):
        w = self.radius * math.sqrt(3)
        h = self.radius * 2
        self.size = (w, h)

    def _sync_labels(self, *args):
        self.main_label.text = self.text
        self.main_label.font_size = self.font_size_main
        self.sub_label.text = self.subtext
        self.main_label.opacity = 0.45 if self.is_blocked else 1.0
        self.sub_label.opacity = 0.45 if self.is_blocked else 0.9

    def _redraw(self, *args):
        self.canvas.before.clear()
        cx, cy = self.center_x, self.center_y
        verts = get_hex_vertices(cx, cy, self.radius - dp(1.5), pointy_top=True)

        # Формируем треугольный веер для Mesh
        mesh_verts = [cx, cy, 0, 0]
        for vx, vy in verts:
            mesh_verts.extend([vx, vy, 0, 0])
        indices = [0, 1, 2, 0, 2, 3, 0, 3, 4, 0, 4, 5, 0, 5, 6, 0, 6, 1]

        bg = list(self.fill_color)
        if self.is_blocked:
            bg = [0.22, 0.22, 0.24, 0.45]

        brd = list(self.border_color)
        b_width = self.border_width
        if self.is_selected:
            brd = [1.0, 0.84, 0.25, 1.0]
            b_width = dp(2.5)
        elif self.is_special:
            brd = [1.0, 0.42, 0.62, 1.0]
            b_width = dp(2.0)

        line_pts = []
        for vx, vy in verts:
            line_pts.extend([vx, vy])
        line_pts.extend([verts[0][0], verts[0][1]])

        with self.canvas.before:
            Color(*bg)
            Mesh(vertices=mesh_verts, indices=indices, mode="triangles")
            Color(*brd)
            Line(points=line_pts, width=b_width)

            # Точки запланированных дел (мои - снизу)
            if self.dot_colors:
                dot_r = dp(3.2)
                spacing = dp(8)
                total_w = (len(self.dot_colors) - 1) * spacing
                start_x = cx - total_w / 2 - dot_r
                dot_y = cy - self.radius * 0.45 - dot_r
                for idx, hex_col in enumerate(self.dot_colors[:4]):
                    Color(*get_color_from_hex(hex_col))
                    Ellipse(pos=(start_x + idx * spacing, dot_y), size=(dot_r * 2, dot_r * 2))

            # Точки плана партнера (сверху в режиме сравнения)
            if self.partner_dot_colors:
                dot_r = dp(2.8)
                spacing = dp(7)
                total_w = (len(self.partner_dot_colors) - 1) * spacing
                start_x = cx - total_w / 2 - dot_r
                dot_y = cy + self.radius * 0.42 - dot_r
                for idx, hex_col in enumerate(self.partner_dot_colors[:4]):
                    Color(*get_color_from_hex(hex_col))
                    Ellipse(pos=(start_x + idx * spacing, dot_y), size=(dot_r * 2, dot_r * 2))

        # Позиционирование текста внутри соты
        if self.subtext:
            self.main_label.size = (self.width * 0.85, self.height * 0.45)
            self.main_label.center = (cx, cy + self.radius * 0.14)
            self.sub_label.size = (self.width * 0.85, self.height * 0.3)
            self.sub_label.center = (cx, cy - self.radius * 0.24)
        else:
            self.main_label.size = (self.width * 0.85, self.height * 0.6)
            self.main_label.center = (cx, cy + (dp(4) if self.dot_colors else 0))
            self.sub_label.size = (0, 0)

    def on_touch_down(self, touch):
        if not self.disabled and self.collide_point(*touch.pos):
            if point_in_hex(touch.x, touch.y, self.center_x, self.center_y, self.radius):
                anim = Animation(radius=self.radius * 0.92, duration=0.07) + Animation(radius=self.radius, duration=0.07)
                anim.start(self)
                if self.on_press_callback:
                    self.on_press_callback(self)
                return True
        return super().on_touch_down(touch)


class HoneyCalendarGrid(FloatLayout):
    """Гексагональная календарная сетка месяца со смещением рядов (пчелиные соты)."""
    year = NumericProperty(2026)
    month = NumericProperty(12)
    selected_date = StringProperty("")
    view_space = StringProperty("my_plans")  # "my_plans", "partner_plans", "compare"
    export_selection_mode = BooleanProperty(False)
    selected_for_export = ListProperty([])
    on_day_selected = ObjectProperty(None, allownone=True)

    def __init__(self, storage, **kwargs):
        super().__init__(**kwargs)
        self.storage = storage
        self.tiles = []
        self.bind(
            size=self.rebuild, pos=self.rebuild,
            year=self.rebuild, month=self.rebuild,
            view_space=self.rebuild,
            export_selection_mode=self.rebuild,
            selected_for_export=self.rebuild
        )

    def rebuild(self, *args):
        self.clear_widgets()
        self.tiles.clear()
        if self.width <= 0 or self.height <= 0:
            return

        # Заголовки дней недели (Пн - Вс)
        weekdays = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
        cal = calendar.monthcalendar(self.year, self.month)
        num_rows = len(cal)

        # Рассчитываем оптимальный радиус соты под ширину и высоту экрана
        avail_w = self.width - dp(24)
        avail_h = self.height - dp(36)
        r_by_w = avail_w / (7.5 * math.sqrt(3))
        r_by_h = avail_h / (1.5 * num_rows + 0.6)
        radius = min(r_by_w, r_by_h, dp(32))
        if radius < dp(16):
            radius = dp(16)

        hex_w = radius * math.sqrt(3)
        row_step_y = radius * 1.5

        total_grid_w = 7.5 * hex_w
        start_x = self.x + (self.width - total_grid_w) / 2 + hex_w / 2
        top_y = self.top - dp(24)

        for col_idx, wd_name in enumerate(weekdays):
            lbl = Label(
                text=wd_name,
                size_hint=(None, None),
                size=(hex_w, dp(20)),
                center=(start_x + col_idx * hex_w + hex_w * 0.25, top_y + dp(10)),
                font_size=dp(12),
                bold=True,
                color=(0.75, 0.78, 0.85, 1)
            )
            self.add_widget(lbl)

        my_plans = self.storage.data.get("my_plans", {})
        partner_plans = self.storage.data.get("partner_plans", {})
        special_dates = self.storage.data.get("special_dates", {})

        for r_idx, week in enumerate(cal):
            row_offset_x = (hex_w / 2) if (r_idx % 2 == 1) else 0
            cy = top_y - radius - r_idx * row_step_y

            for c_idx, day_num in enumerate(week):
                if day_num == 0:
                    continue
                date_str = f"{self.year:04d}-{self.month:02d}-{day_num:02d}"
                cx = start_x + c_idx * hex_w + row_offset_x

                my_dots = [
                    self.storage.get_category(it["cat_id"])["color"]
                    for it in my_plans.get(date_str, [])
                    if self.storage.get_category(it["cat_id"])
                ]
                partner_dots = [
                    it.get("cat_color", "#00B4D8")
                    for it in partner_plans.get(date_str, [])
                ]

                is_spec = date_str in special_dates and len(special_dates[date_str]) > 0
                is_sel = (date_str == self.selected_date)
                if self.export_selection_mode:
                    is_sel = date_str in self.selected_for_export

                fill = [0.16, 0.18, 0.23, 1]
                if self.export_selection_mode and is_sel:
                    fill = [0.15, 0.45, 0.35, 1]
                elif c_idx >= 5:  # Выходные слегка теплее
                    fill = [0.21, 0.19, 0.25, 1]

                tile = HexTile(
                    text=str(day_num),
                    subtext="🎂" if is_spec else "",
                    radius=radius,
                    fill_color=fill,
                    is_selected=is_sel,
                    is_special=is_spec,
                    dot_colors=partner_dots if self.view_space == "partner_plans" else my_dots,
                    partner_dot_colors=partner_dots if self.view_space == "compare" else [],
                    font_size_main=dp(15),
                    payload=date_str,
                    on_press_callback=self._handle_tile_tap
                )
                tile.center = (cx, cy)
                self.add_widget(tile)
                self.tiles.append(tile)

    def _handle_tile_tap(self, tile):
        date_str = tile.payload
        if self.export_selection_mode:
            cur = list(self.selected_for_export)
            if date_str in cur:
                cur.remove(date_str)
            else:
                cur.append(date_str)
            self.selected_for_export = cur
            return

        self.selected_date = date_str
        self.rebuild()
        if self.on_day_selected:
            self.on_day_selected(date_str)


class DayFlowerSelector(FloatLayout):
    """
    Экран 'Цветок сот': выбранный день в центре экрана,
    вокруг него по периметру раскрываются соты категорий с эмодзи.
    """
    date_str = StringProperty("")
    on_category_tap = ObjectProperty(None, allownone=True)
    on_center_tap = ObjectProperty(None, allownone=True)

    def __init__(self, storage, **kwargs):
        super().__init__(**kwargs)
        self.storage = storage
        self.bind(size=self.rebuild, pos=self.rebuild, date_str=self.rebuild)

    def rebuild(self, *args):
        self.clear_widgets()
        if not self.date_str or self.width <= 0 or self.height <= 0:
            return

        cx, cy = self.center_x, self.center_y
        base_r = min(self.width, self.height) * 0.165
        base_r = max(dp(38), min(base_r, dp(56)))

        try:
            dt = datetime.strptime(self.date_str, "%Y-%m-%d")
            day_label = dt.strftime("%d.%m")
        except Exception:
            day_label = self.date_str

        # Центральная сота — выбранный день
        center_tile = HexTile(
            text=day_label,
            subtext="Выбранный день",
            radius=base_r * 1.08,
            fill_color=[0.22, 0.25, 0.33, 1],
            border_color=[1.0, 0.84, 0.25, 1],
            border_width=dp(2.5),
            is_selected=True,
            font_size_main=dp(18),
            on_press_callback=lambda t: self.on_center_tap(self.date_str) if self.on_center_tap else None
        )
        center_tile.center = (cx, cy)
        self.add_widget(center_tile)

        categories = self.storage.data.get("categories", [])
        day_items = self.storage.data.get("my_plans", {}).get(self.date_str, [])
        selected_cat_ids = {it["cat_id"] for it in day_items}

        # Расставляем соты категорий по кругу вокруг центральной соты
        orbit_dist = base_r * math.sqrt(3) + dp(10)
        total_cats = len(categories)

        for idx, cat in enumerate(categories):
            # Первый круг вмещает до 6 сот идеально по граням шестиугольника
            ring = idx // 6
            pos_in_ring = idx % 6
            count_in_ring = min(6, total_cats - ring * 6)

            angle_deg = 90 + pos_in_ring * (360 / count_in_ring) + (ring * 30)
            angle_rad = math.radians(angle_deg)
            dist = orbit_dist * (1 + ring * 0.95)

            tx = cx + dist * math.cos(angle_rad)
            ty = cy + dist * math.sin(angle_rad)

            blocked, reason = self.storage.check_category_status(self.date_str, cat["id"], "my_plans")
            is_cat_active = cat["id"] in selected_cat_ids

            hex_rgba = list(get_color_from_hex(cat["color"]))
            if not is_cat_active:
                hex_rgba[3] = 0.78

            icon_mode = self.storage.data["settings"].get("icon_mode", "emoji")
            main_glyph = cat["emoji"] if icon_mode == "emoji" else f"[{cat['name'][:2].upper()}]"
            short_name = cat["name"] if len(cat["name"]) <= 12 else cat["name"][:11] + "…"

            cat_tile = HexTile(
                text=f"🔒 {main_glyph}" if blocked else main_glyph,
                subtext=short_name,
                radius=base_r * 0.94,
                fill_color=hex_rgba,
                is_selected=is_cat_active,
                is_blocked=blocked,
                font_size_main=dp(22),
                payload={"category": cat, "blocked": blocked, "reason": reason},
                on_press_callback=self._on_cat_pressed
            )
            cat_tile.center = (cx, cy)
            self.add_widget(cat_tile)

            # Плавное раскрытие сот от центра
            anim = Animation(center=(tx, ty), duration=0.22, t="out_back")
            anim.start(cat_tile)

    def _on_cat_pressed(self, tile):
        if self.on_category_tap:
            self.on_category_tap(tile.payload)
