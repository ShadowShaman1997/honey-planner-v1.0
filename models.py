import json
import os
import uuid
import urllib.request
from datetime import datetime

SEASONS_BY_MONTH = {
    12: "winter", 1: "winter", 2: "winter",
    3: "spring", 4: "spring", 5: "spring",
    6: "summer", 7: "summer", 8: "summer",
    9: "autumn", 10: "autumn", 11: "autumn"
}

SEASON_LABELS = {
    "all": "Круглый год",
    "winter": "Зима",
    "spring": "Весна",
    "summer": "Лето",
    "autumn": "Осень"
}

DEFAULT_DATA = {
    "settings": {
        "conflict_mode": "matrix",
        "max_per_category": 2,
        "icon_mode": "emoji",
        "tag_conflicts": [
            ["#актив", "#выезд"],
            ["#выезд", "#культура"]
        ]
    },
    "categories": [
        {
            "id": "cat_active",
            "name": "Активный отдых",
            "emoji": "🎾",
            "vector_icon": "tennis",
            "color": "#FF7A00",
            "tags": ["#актив"],
            "incompatible_ids": ["cat_trip"],
            "activities": [
                {"id": "act_1", "title": "Настольный теннис", "seasons": ["all"]},
                {"id": "act_2", "title": "Сквош", "seasons": ["all"]},
                {"id": "act_3", "title": "Скалодром", "seasons": ["all"]},
                {"id": "act_4", "title": "Картинг", "seasons": ["all"]},
                {"id": "act_5", "title": "Катание на коньках", "seasons": ["winter"]},
                {"id": "act_6", "title": "Сноуборд / горные лыжи", "seasons": ["winter"]},
                {"id": "act_7", "title": "Тюбинг (ватрушки)", "seasons": ["winter"]},
                {"id": "act_8", "title": "Большой теннис", "seasons": ["spring", "summer", "autumn"]},
                {"id": "act_9", "title": "Велопрогулка", "seasons": ["spring", "summer", "autumn"]},
                {"id": "act_10", "title": "Сапборды", "seasons": ["summer"]},
                {"id": "act_11", "title": "Веревочный парк", "seasons": ["spring", "summer", "autumn"]}
            ]
        },
        {
            "id": "cat_culture",
            "name": "Культура и впечатления",
            "emoji": "🎭",
            "vector_icon": "drama-masks",
            "color": "#8A2BE2",
            "tags": ["#культура"],
            "incompatible_ids": ["cat_trip"],
            "activities": [
                {"id": "act_12", "title": "Гончарный мастер-класс", "seasons": ["all"]},
                {"id": "act_13", "title": "Кулинарный мастер-класс", "seasons": ["all"]},
                {"id": "act_14", "title": "Планетарий", "seasons": ["all"]},
                {"id": "act_15", "title": "Интерактивный музей", "seasons": ["all"]},
                {"id": "act_16", "title": "Стендап-концерт", "seasons": ["all"]},
                {"id": "act_17", "title": "Иммерсивный театр", "seasons": ["all"]},
                {"id": "act_18", "title": "Кино под открытым небом", "seasons": ["spring", "summer"]},
                {"id": "act_19", "title": "Прогулка на теплоходе", "seasons": ["spring", "summer"]},
                {"id": "act_20", "title": "Джазовый вечер при свечах", "seasons": ["autumn", "winter"]},
                {"id": "act_21", "title": "Театральная премьера", "seasons": ["autumn", "winter"]}
            ]
        },
        {
            "id": "cat_cozy",
            "name": "Спокойный отдых и уют",
            "emoji": "☕",
            "vector_icon": "coffee",
            "color": "#2ECC71",
            "tags": ["#дом"],
            "incompatible_ids": [],
            "activities": [
                {"id": "act_22", "title": "Настольные игры", "seasons": ["all"]},
                {"id": "act_23", "title": "Кооперативные видеоигры", "seasons": ["all"]},
                {"id": "act_24", "title": "Дегустация сыров и вина", "seasons": ["all"]},
                {"id": "act_25", "title": "Сборка пазла / конструктора", "seasons": ["all"]},
                {"id": "act_26", "title": "Домашний спа-вечер", "seasons": ["all"]},
                {"id": "act_27", "title": "Киномарафон с пиццей", "seasons": ["all"]},
                {"id": "act_28", "title": "Пикник в парке с пледом", "seasons": ["spring", "summer"]}
            ]
        },
        {
            "id": "cat_trip",
            "name": "Выезд и прогулки",
            "emoji": "🧭",
            "vector_icon": "compass",
            "color": "#00B4D8",
            "tags": ["#выезд"],
            "incompatible_ids": ["cat_active", "cat_culture"],
            "activities": [
                {"id": "act_29", "title": "Поиск секретных баров", "seasons": ["all"]},
                {"id": "act_30", "title": "Гастротур по кофейням", "seasons": ["all"]},
                {"id": "act_31", "title": "Загородный термальный комплекс", "seasons": ["winter", "autumn"]},
                {"id": "act_32", "title": "Глэмпинг с баней и чаном", "seasons": ["winter", "autumn"]},
                {"id": "act_33", "title": "Загородная усадьба / экопарк", "seasons": ["spring", "summer"]},
                {"id": "act_34", "title": "Поездка на пляж / к озеру", "seasons": ["summer"]}
            ]
        }
    ],
    "my_plans": {},
    "partner_plans": {},
    "special_dates": {}
}


class PlannerStorage:
    def __init__(self, data_dir):
        os.makedirs(data_dir, exist_ok=True)
        self.filepath = os.path.join(data_dir, "planner_data.json")
        self.data = self._load()

    def _load(self):
        if not os.path.exists(self.filepath):
            self.save(DEFAULT_DATA)
            return json.loads(json.dumps(DEFAULT_DATA))
        try:
            with open(self.filepath, "r", encoding="utf-8") as f:
                loaded = json.load(f)
                for key, val in DEFAULT_DATA.items():
                    if key not in loaded:
                        loaded[key] = val
                return loaded
        except Exception:
            return json.loads(json.dumps(DEFAULT_DATA))

    def save(self, data=None):
        if data is not None:
            self.data = data
        with open(self.filepath, "w", encoding="utf-8") as f:
            json.dump(self.data, f, ensure_ascii=False, indent=2)

    def get_category(self, cat_id):
        for cat in self.data["categories"]:
            if cat["id"] == cat_id:
                return cat
        return None

    def get_seasonal_activities(self, cat_id, month_num):
        cat = self.get_category(cat_id)
        if not cat:
            return []
        current_season = SEASONS_BY_MONTH.get(month_num, "all")
        result = []
        for act in cat["activities"]:
            seasons = act.get("seasons", ["all"])
            if "all" in seasons or current_season in seasons:
                result.append(act)
        return result

    def check_category_status(self, date_str, target_cat_id, space="my_plans"):
        day_items = self.data.get(space, {}).get(date_str, [])
        if not day_items:
            return False, ""

        target_cat = self.get_category(target_cat_id)
        if not target_cat:
            return True, "Категория не найдена"

        max_limit = self.data["settings"].get("max_per_category", 2)
        same_cat_count = sum(1 for item in day_items if item["cat_id"] == target_cat_id)
        if same_cat_count >= max_limit:
            return True, f"Достигнут лимит ({max_limit}) для категории «{target_cat['name']}»"

        mode = self.data["settings"].get("conflict_mode", "matrix")
        selected_cat_ids = {item["cat_id"] for item in day_items if item["cat_id"] != target_cat_id}

        for sel_id in selected_cat_ids:
            sel_cat = self.get_category(sel_id)
            if not sel_cat:
                continue

            if mode == "matrix":
                if sel_id in target_cat.get("incompatible_ids", []) or target_cat_id in sel_cat.get("incompatible_ids", []):
                    return True, f"Несовместимо с выбранным: «{sel_cat['name']}»"
            elif mode == "tags":
                target_tags = set(target_cat.get("tags", []))
                sel_tags = set(sel_cat.get("tags", []))
                for pair in self.data["settings"].get("tag_conflicts", []):
                    if len(pair) == 2:
                        t1, t2 = pair
                        if (t1 in target_tags and t2 in sel_tags) or (t2 in target_tags and t1 in sel_tags):
                            return True, f"Конфликт тегов ({t1} и {t2}) с «{sel_cat['name']}»"

        return False, ""

    def toggle_activity(self, date_str, cat_id, act_obj, space="my_plans"):
        plans = self.data.setdefault(space, {})
        day_list = plans.setdefault(date_str, [])

        for i, item in enumerate(day_list):
            if item["act_id"] == act_obj["id"]:
                day_list.pop(i)
                if not day_list:
                    del plans[date_str]
                self.save()
                return True, "Удалено из плана"

        blocked, reason = self.check_category_status(date_str, cat_id, space)
        if blocked:
            return False, reason

        day_list.append({
            "cat_id": cat_id,
            "act_id": act_obj["id"],
            "title": act_obj["title"],
            "reminder": None
        })
        self.save()
        return True, "Добавлено в план"

    def clear_day(self, date_str, space="my_plans"):
        if date_str in self.data.get(space, {}):
            del self.data[space][date_str]
            self.save()

    def export_selected_dates(self, date_list, export_path):
        my_plans = self.data.get("my_plans", {})
        exported_days = {}
        used_cat_ids = set()

        for d_str in date_list:
            if d_str in my_plans and my_plans[d_str]:
                exported_days[d_str] = my_plans[d_str]
                for item in my_plans[d_str]:
                    used_cat_ids.add(item["cat_id"])

        cats_meta = {
            c["id"]: {"name": c["name"], "emoji": c["emoji"], "color": c["color"]}
            for c in self.data["categories"] if c["id"] in used_cat_ids
        }

        payload = {
            "app": "HoneyPlanner",
            "version": 1,
            "exported_at": datetime.now().isoformat(),
            "categories_meta": cats_meta,
            "plans": exported_days
        }
        with open(export_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        return export_path

    def import_partner_plans(self, import_path):
        with open(import_path, "r", encoding="utf-8") as f:
            payload = json.load(f)

        if payload.get("app") != "HoneyPlanner" or "plans" not in payload:
            raise ValueError("Неверный формат файла планера")

        partner_plans = self.data.setdefault("partner_plans", {})
        cats_meta = payload.get("categories_meta", {})

        for date_str, items in payload["plans"].items():
            enriched_items = []
            for item in items:
                meta = cats_meta.get(item["cat_id"], {})
                item_copy = dict(item)
                item_copy["cat_name"] = meta.get("name", "Категория партнера")
                item_copy["cat_emoji"] = meta.get("emoji", "✨")
                item_copy["cat_color"] = meta.get("color", "#888888")
                enriched_items.append(item_copy)
            partner_plans[date_str] = enriched_items

        self.save()
        return len(payload["plans"])

    def merge_day_selection(self, date_str, selected_items):
        clean_items = []
        for item in selected_items:
            clean_items.append({
                "cat_id": item["cat_id"],
                "act_id": item["act_id"],
                "title": item["title"],
                "reminder": item.get("reminder")
            })
        if clean_items:
            self.data.setdefault("my_plans", {})[date_str] = clean_items
        else:
            self.clear_day(date_str, "my_plans")
        self.save()

    def add_or_update_category(self, cat_data):
        cats = self.data["categories"]
        if not cat_data.get("id"):
            cat_data["id"] = f"cat_{uuid.uuid4().hex[:8]}"
            cat_data.setdefault("activities", [])
            cats.append(cat_data)
        else:
            for i, c in enumerate(cats):
                if c["id"] == cat_data["id"]:
                    cat_data.setdefault("activities", c.get("activities", []))
                    cats[i] = cat_data
                    break
        self.save()
        return cat_data["id"]

    def delete_category(self, cat_id):
        self.data["categories"] = [c for c in self.data["categories"] if c["id"] != cat_id]
        for c in self.data["categories"]:
            if cat_id in c.get("incompatible_ids", []):
                c["incompatible_ids"].remove(cat_id)
        self.save()

    def add_activity(self, cat_id, title, seasons=None):
        cat = self.get_category(cat_id)
        if not cat:
            return None
        new_act = {
            "id": f"act_{uuid.uuid4().hex[:8]}",
            "title": title.strip(),
            "seasons": seasons or ["all"]
        }
        cat["activities"].append(new_act)
        self.save()
        return new_act

    def delete_activity(self, cat_id, act_id):
        cat = self.get_category(cat_id)
        if cat:
            cat["activities"] = [a for a in cat["activities"] if a["id"] != act_id]
            self.save()

    def add_special_date(self, date_str, title, event_type="birthday", remind_days=2):
        events = self.data.setdefault("special_dates", {}).setdefault(date_str, [])
        events.append({
            "id": uuid.uuid4().hex[:8],
            "title": title,
            "type": event_type,
            "remind_days": remind_days
        })
        self.save()

    def import_holidays_from_url(self, url):
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            raw = resp.read().decode("utf-8")

        added = 0
        if raw.strip().startswith("{"):
            parsed = json.loads(raw)
            for d_str, title in parsed.items():
                self.add_special_date(d_str, str(title), event_type="holiday", remind_days=3)
                added += 1
        elif "BEGIN:VCALENDAR" in raw:
            cur_date = None
            cur_summary = None
            for line in raw.splitlines():
                line = line.strip()
                if line.startswith("DTSTART"):
                    val = line.split(":")[-1][:8]
                    if len(val) == 8 and val.isdigit():
                        cur_date = f"{val[:4]}-{val[4:6]}-{val[6:8]}"
                elif line.startswith("SUMMARY:"):
                    cur_summary = line.replace("SUMMARY:", "").strip()
                elif line == "END:VEVENT" and cur_date and cur_summary:
                    self.add_special_date(cur_date, cur_summary, event_type="holiday", remind_days=3)
                    added += 1
                    cur_date, cur_summary = None, None
        return added
