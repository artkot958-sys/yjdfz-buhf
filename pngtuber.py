#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PNGТубер — настольный 2D-аватар с хромакей-фоном для OBS Studio."""

from __future__ import annotations

import json
import math
import os
import queue
import sys
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

try:
    import numpy as np
except Exception:
    np = None

try:
    import sounddevice as sd
except Exception:
    sd = None

try:
    from PIL import Image, ImageTk
except Exception as exc:
    raise SystemExit(
        "Не найдена библиотека Pillow. Установите зависимости командой: "
        "pip install pillow sounddevice numpy pyinstaller"
    ) from exc


CHROMA_GREEN = "#00FF00"
CONFIG_NAME = "pngtuber_config.json"


def application_directory() -> Path:
    """Папка рядом с .py-файлом или собранным .exe."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


class ToolTip:
    """Небольшая подсказка, отображаемая при наведении мыши."""

    _instances = []

    def __init__(self, widget: tk.Widget, text: str) -> None:
        self.widget = widget
        self.text = text
        self.window: Optional[tk.Toplevel] = None
        self._instances.append(self)
        widget.bind("<Enter>", self._show, add="+")
        widget.bind("<Leave>", self._hide, add="+")
        widget.bind("<ButtonPress>", self._hide, add="+")

    def _show(self, _event: Any = None) -> None:
        if self.window is not None or not self.text:
            return
        try:
            x = self.widget.winfo_rootx() + 12
            y = self.widget.winfo_rooty() + self.widget.winfo_height() + 4
            self.window = tk.Toplevel(self.widget)
            self.window.wm_overrideredirect(True)
            self.window.wm_geometry(f"+{x}+{y}")
            label = tk.Label(
                self.window,
                text=self.text,
                justify="left",
                background="#303740",
                foreground="#F4F6F8",
                relief="solid",
                borderwidth=1,
                padx=9,
                pady=5,
                font=("Segoe UI", 9),
            )
            label.pack()
        except tk.TclError:
            self.window = None

    def _hide(self, _event: Any = None) -> None:
        if self.window is not None:
            try:
                self.window.destroy()
            except tk.TclError:
                pass
            self.window = None

    @classmethod
    def hide_all(cls) -> None:
        for tooltip in cls._instances:
            tooltip._hide()


class PngTuberApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("PNGТубер — аватар для OBS")
        self.root.configure(background=CHROMA_GREEN)
        self.root.minsize(620, 680)
        self.root.geometry("860x900")
        self.root.protocol("WM_DELETE_WINDOW", self.close)

        self.config_path = application_directory() / CONFIG_NAME
        self.config_data = self._load_config()
        try:
            initial_threshold = float(self.config_data.get("threshold", 5.0))
        except (TypeError, ValueError):
            initial_threshold = 5.0
        self.threshold = tk.DoubleVar(value=max(0.0, min(30.0, initial_threshold)))

        self.frames: Dict[int, Image.Image] = {}
        self.frame_paths: Dict[int, str] = {}
        self._photo_image: Optional[ImageTk.PhotoImage] = None
        self._last_canvas_size = (0, 0)
        self._redraw_job: Optional[str] = None
        self._save_job: Optional[str] = None
        self._blink_active = False
        self._next_blink = time.monotonic() + 1.6
        self._talking = False
        self._bounce_started = 0.0
        self._volume = 0.0
        self._visible_panel = True
        self._closing = False
        self._device_choices: Dict[str, Optional[int]] = {}
        self._device_name_by_index: Dict[int, str] = {}
        self._audio_lock = threading.Lock()
        self._audio_revision = 0
        self._requested_device: Optional[int] = None
        self._audio_stop = threading.Event()
        self._audio_status_queue: "queue.Queue[Tuple[str, str]]" = queue.Queue()
        self._audio_status = "Микрофон: запуск..."
        self._audio_worker_thread: Optional[threading.Thread] = None

        self._build_ui()
        self._load_saved_images()
        self._populate_devices(initial=True)
        self._set_requested_device(self._selected_device_from_config())
        self._start_audio_worker()
        self.root.bind_all("<KeyPress>", self._on_key_press, add="+")
        self.root.bind("<Configure>", self._on_root_configure, add="+")
        self._redraw_avatar()
        self._tick()
        self._poll_audio_status()

    def _load_config(self) -> Dict[str, Any]:
        try:
            with self.config_path.open("r", encoding="utf-8") as handle:
                loaded = json.load(handle)
            return loaded if isinstance(loaded, dict) else {}
        except FileNotFoundError:
            return {}
        except (OSError, json.JSONDecodeError):
            return {}

    def _build_ui(self) -> None:
        # Чистая зелёная область аватара остаётся отдельной от тёмной панели.
        self.canvas = tk.Canvas(
            self.root,
            background=CHROMA_GREEN,
            highlightthickness=0,
            borderwidth=0,
        )
        self.canvas.pack(side="top", fill="both", expand=True)
        self.canvas.bind("<Configure>", self._on_canvas_configure, add="+")

        ui = {
            "panel": "#171B20",
            "card": "#242A31",
            "card2": "#2D343D",
            "edge": "#3A424C",
            "text": "#F4F6F8",
            "muted": "#AEB7C2",
            "accent": "#FF9A2E",
            "green": "#35D06F",
        }
        self.ui_colors = ui
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure(
            "Dark.TCombobox",
            fieldbackground=ui["card2"],
            background=ui["card2"],
            foreground=ui["text"],
            arrowcolor=ui["accent"],
            bordercolor=ui["edge"],
            lightcolor=ui["edge"],
            darkcolor=ui["edge"],
            padding=(8, 6),
        )
        style.map(
            "Dark.TCombobox",
            fieldbackground=[("readonly", ui["card2"])],
            foreground=[("readonly", ui["text"])],
            selectbackground=[("readonly", ui["card2"])],
            selectforeground=[("readonly", ui["text"])],
        )

        self.panel = tk.Frame(
            self.root,
            background=ui["panel"],
            padx=14,
            pady=10,
            highlightthickness=1,
            highlightbackground="#30363E",
        )
        self.panel.pack(side="bottom", fill="x")

        header = tk.Frame(self.panel, background=ui["panel"])
        header.pack(fill="x", pady=(0, 9))
        title_block = tk.Frame(header, background=ui["panel"])
        title_block.pack(side="left", fill="x", expand=True)
        tk.Label(
            title_block,
            text="СТУДИЯ АВАТАРА",
            background=ui["panel"],
            foreground=ui["text"],
            font=("Segoe UI", 12, "bold"),
            anchor="w",
        ).pack(anchor="w")
        tk.Label(
            title_block,
            text="Серый котик · хромакей для OBS",
            background=ui["panel"],
            foreground=ui["muted"],
            font=("Segoe UI", 9),
            anchor="w",
        ).pack(anchor="w", pady=(1, 0))
        self._make_button(
            header,
            "Скрыть панель  ·  H",
            self._toggle_panel,
            "Спрятать управление и оставить только аватар на зелёном фоне.",
        ).pack(side="right", padx=(12, 0))

        # Кадры вынесены в отдельную карточку, чтобы их было проще находить.
        frames_card = tk.Frame(self.panel, background=ui["card"], padx=10, pady=8)
        frames_card.pack(fill="x", pady=(0, 8))
        tk.Label(
            frames_card,
            text="КАДРЫ АВАТАРА",
            background=ui["card"],
            foreground=ui["accent"],
            font=("Segoe UI", 8, "bold"),
            anchor="w",
        ).pack(fill="x", pady=(0, 6))
        image_row = tk.Frame(frames_card, background=ui["card"])
        image_row.pack(fill="x")
        self._make_button(
            image_row,
            "Кадр 1: Молчит",
            lambda: self._choose_image(1),
            "Загрузить PNG-кадр для состояния покоя.",
        ).pack(side="left", padx=(0, 4), fill="x", expand=True)
        self._make_button(
            image_row,
            "Кадр 2: Говорит",
            lambda: self._choose_image(2),
            "Загрузить PNG-кадр, который показывается при обнаружении речи.",
        ).pack(side="left", padx=4, fill="x", expand=True)
        self._make_button(
            image_row,
            "Кадр 3: Моргает (необязательно)",
            lambda: self._choose_image(3),
            "Необязательный PNG-кадр закрытых глаз для анимации моргания.",
        ).pack(side="left", padx=(4, 0), fill="x", expand=True)

        actions = tk.Frame(self.panel, background=ui["panel"])
        actions.pack(fill="x", pady=(0, 8))
        self._make_button(
            actions,
            "Сбросить на котика",
            self._reset_to_cat,
            "Удалить выбранные кадры и вернуть встроенного векторного котика.",
            accent=True,
        ).pack(side="left")
        self._make_button(
            actions,
            "Обновить микрофоны",
            self._refresh_devices,
            "Повторно найти доступные устройства ввода звука.",
        ).pack(side="left", padx=(7, 0))

        controls = tk.Frame(self.panel, background=ui["card"], padx=10, pady=8)
        controls.pack(fill="x")
        device_row = tk.Frame(controls, background=ui["card"])
        device_row.pack(fill="x", pady=(0, 7))
        tk.Label(
            device_row,
            text="МИКРОФОН",
            background=ui["card"],
            foreground=ui["muted"],
            font=("Segoe UI", 8, "bold"),
        ).pack(side="left", padx=(0, 10))
        self.device_combo = ttk.Combobox(
            device_row,
            state="readonly",
            width=42,
            style="Dark.TCombobox",
        )
        self.device_combo.pack(side="left", fill="x", expand=True)
        self.device_combo.bind("<<ComboboxSelected>>", self._on_device_selected)
        ToolTip(self.device_combo, "Выберите микрофон для определения речи.")

        meter_row = tk.Frame(controls, background=ui["card"])
        meter_row.pack(fill="x", pady=(0, 4))
        tk.Label(
            meter_row,
            text="УРОВЕНЬ ЗВУКА",
            background=ui["card"],
            foreground=ui["muted"],
            font=("Segoe UI", 8, "bold"),
        ).pack(side="left", padx=(0, 10))
        self.meter = tk.Canvas(
            meter_row,
            height=24,
            background="#121519",
            highlightthickness=1,
            highlightbackground=ui["edge"],
            borderwidth=0,
        )
        self.meter.pack(side="left", fill="x", expand=True)
        self.meter.bind("<Configure>", lambda _event: self._draw_meter(), add="+")
        ToolTip(self.meter, "Зелёная полоса — сигнал микрофона, оранжевая метка — порог речи.")

        threshold_row = tk.Frame(controls, background=ui["card"])
        threshold_row.pack(fill="x")
        tk.Label(
            threshold_row,
            text="ЧУВСТВИТЕЛЬНОСТЬ",
            background=ui["card"],
            foreground=ui["muted"],
            font=("Segoe UI", 8, "bold"),
        ).pack(side="left", padx=(0, 10))
        self.threshold_scale = tk.Scale(
            threshold_row,
            from_=0,
            to=30,
            resolution=0.5,
            orient="horizontal",
            variable=self.threshold,
            showvalue=True,
            length=330,
            sliderlength=18,
            background=ui["card"],
            foreground=ui["text"],
            activebackground=ui["accent"],
            highlightthickness=0,
            troughcolor="#424A54",
            font=("Segoe UI", 9),
            command=self._on_threshold_changed,
        )
        self.threshold_scale.pack(side="left", fill="x", expand=True)
        self._make_button(
            threshold_row,
            "Сброс",
            self._reset_threshold,
            "Вернуть рекомендуемую чувствительность микрофона.",
        ).pack(side="right", padx=(8, 0))
        ToolTip(
            self.threshold_scale,
            "Увеличьте порог, если котик реагирует на шум; уменьшите, если речь не распознаётся.",
        )

        status_row = tk.Frame(self.panel, background=ui["panel"])
        status_row.pack(fill="x", pady=(7, 0))
        self.status_indicator = tk.Label(
            status_row,
            text="●",
            background=ui["panel"],
            foreground="#F0B44D",
            font=("Segoe UI", 10, "bold"),
        )
        self.status_indicator.pack(side="left", padx=(2, 6))
        self.status_label = tk.Label(
            status_row,
            text="Микрофон: запуск...",
            anchor="w",
            background=ui["panel"],
            foreground=ui["muted"],
            font=("Segoe UI", 9),
        )
        self.status_label.pack(side="left", fill="x", expand=True)

    @staticmethod
    def _make_button(
        parent: tk.Widget,
        text: str,
        command: Any,
        tooltip: str,
        accent: bool = False,
    ) -> tk.Button:
        background = "#FF9A2E" if accent else "#343B44"
        active = "#FFB45E" if accent else "#454F5A"
        foreground = "#171B20" if accent else "#F4F6F8"
        button = tk.Button(
            parent,
            text=text,
            command=command,
            background=background,
            activebackground=active,
            foreground=foreground,
            activeforeground=foreground,
            relief="flat",
            borderwidth=0,
            highlightthickness=0,
            cursor="hand2",
            padx=10,
            pady=7,
            font=("Segoe UI", 9, "bold"),
        )
        ToolTip(button, tooltip)
        return button

    def _load_saved_images(self) -> None:
        saved = self.config_data.get("images", {})
        if not isinstance(saved, dict):
            return
        for frame_number in (1, 2, 3):
            path = saved.get(str(frame_number))
            if not isinstance(path, str) or not path:
                continue
            try:
                image = Image.open(path).convert("RGBA")
                if image.width > 0 and image.height > 0:
                    self.frames[frame_number] = image
                    self.frame_paths[frame_number] = path
            except (OSError, ValueError):
                # Отсутствующий или повреждённый файл не мешает запуску приложения.
                continue

    def _save_config(self) -> None:
        with self._audio_lock:
            device_index = self._requested_device
        device_name = self._device_name_by_index.get(device_index, "") if device_index is not None else ""
        payload = {
            "microphone_index": device_index,
            "microphone_name": device_name,
            "threshold": round(float(self.threshold.get()), 2),
            "images": {str(key): value for key, value in self.frame_paths.items()},
        }
        temporary_path = self.config_path.with_name(self.config_path.name + ".tmp")
        try:
            with temporary_path.open("w", encoding="utf-8") as handle:
                json.dump(payload, handle, ensure_ascii=False, indent=2)
            os.replace(temporary_path, self.config_path)
        except OSError:
            try:
                temporary_path.unlink(missing_ok=True)
            except OSError:
                pass
            self._set_status("Не удалось сохранить настройки рядом с приложением.")

    def _schedule_save(self) -> None:
        if self._save_job is not None:
            try:
                self.root.after_cancel(self._save_job)
            except tk.TclError:
                pass
        self._save_job = self.root.after(350, self._save_config)

    def _choose_image(self, frame_number: int) -> None:
        titles = {
            1: "Выберите кадр покоя",
            2: "Выберите кадр речи",
            3: "Выберите кадр моргания",
        }
        path = filedialog.askopenfilename(
            parent=self.root,
            title=titles[frame_number],
            filetypes=[("Изображения PNG", "*.png"), ("Все файлы", "*.*")],
        )
        if not path:
            return
        try:
            with Image.open(path) as source:
                image = source.convert("RGBA")
                if image.width < 1 or image.height < 1:
                    raise ValueError("Пустое изображение")
            self.frames[frame_number] = image
            self.frame_paths[frame_number] = str(Path(path).resolve())
            self._redraw_avatar()
            self._schedule_save()
            self._set_status(f"Кадр {frame_number} загружен.")
        except (OSError, ValueError) as exc:
            messagebox.showerror(
                "Не удалось загрузить изображение",
                f"Выберите корректный файл PNG.\n\nПодробности: {exc}",
                parent=self.root,
            )

    def _reset_to_cat(self) -> None:
        self.frames.clear()
        self.frame_paths.clear()
        self._blink_active = False
        self._redraw_avatar()
        self._schedule_save()
        self._set_status("Встроенный котик включён.")

    def _populate_devices(self, initial: bool = False) -> None:
        old_choice = self.device_combo.get() if hasattr(self, "device_combo") else ""
        choices: Dict[str, Optional[int]] = {"По умолчанию": None}
        names: Dict[int, str] = {}
        if sd is not None:
            try:
                devices = sd.query_devices()
                for index, device in enumerate(devices):
                    try:
                        if int(device.get("max_input_channels", 0)) <= 0:
                            continue
                    except (TypeError, ValueError, AttributeError):
                        continue
                    name = str(device.get("name", f"Устройство {index}"))
                    names[index] = name
                    label = f"{index}: {name}"
                    choices[label] = index
            except Exception:
                # Потеря доступа к списку устройств не должна завершать приложение.
                pass
        self._device_choices = choices
        self._device_name_by_index = names
        self.device_combo["values"] = tuple(choices.keys())

        desired = self._selected_device_from_config() if initial else self._requested_device
        if initial and desired not in choices.values():
            saved_name = self.config_data.get("microphone_name")
            if isinstance(saved_name, str) and saved_name:
                desired = next(
                    (idx for label, idx in choices.items() if idx is not None and label.split(": ", 1)[-1] == saved_name),
                    None,
                )
        selected_label = next((label for label, idx in choices.items() if idx == desired), None)
        if selected_label is None and old_choice in choices:
            selected_label = old_choice
        if selected_label is None:
            selected_label = "По умолчанию"
        self.device_combo.set(selected_label)
        if not initial and selected_label in choices:
            selected_index = choices[selected_label]
            self._set_requested_device(selected_index)

    def _selected_device_from_config(self) -> Optional[int]:
        value = self.config_data.get("microphone_index")
        try:
            return int(value) if value is not None else None
        except (TypeError, ValueError):
            return None

    def _refresh_devices(self) -> None:
        previous = self._requested_device
        self._populate_devices(initial=False)
        if previous is not None and previous not in self._device_name_by_index:
            self._set_status("Выбранный микрофон недоступен; используется устройство по умолчанию.")
        self._schedule_save()

    def _on_device_selected(self, _event: Any = None) -> None:
        label = self.device_combo.get()
        if label in self._device_choices:
            self._set_requested_device(self._device_choices[label])
            self._schedule_save()

    def _set_requested_device(self, device_index: Optional[int]) -> None:
        with self._audio_lock:
            self._requested_device = device_index
            self._audio_revision += 1
        if sd is None or np is None:
            self._set_status("Микрофон недоступен: установите необходимые библиотеки.")
        else:
            self._set_status("Подключение к микрофону...")

    def _on_threshold_changed(self, _value: str) -> None:
        self._draw_meter()
        self._schedule_save()

    def _reset_threshold(self) -> None:
        self.threshold.set(5.0)
        self._on_threshold_changed("5.0")
        self._set_status("Чувствительность сброшена до рекомендуемого значения.")

    def _start_audio_worker(self) -> None:
        self._audio_worker_thread = threading.Thread(
            target=self._audio_worker,
            name="pngtuber-audio",
            daemon=True,
        )
        self._audio_worker_thread.start()

    def _audio_worker(self) -> None:
        if sd is None or np is None:
            self._audio_status_queue.put(("error", "Микрофон отключён: проверьте установку библиотек."))
            return

        while not self._audio_stop.is_set():
            with self._audio_lock:
                device = self._requested_device
                revision = self._audio_revision
            stream = None
            try:
                device_info = sd.query_devices(device, "input") if device is not None else sd.query_devices(kind="input")
                try:
                    channels = max(1, min(2, int(device_info.get("max_input_channels", 1))))
                    sample_rate = int(device_info.get("default_samplerate", 44100))
                except (TypeError, ValueError, AttributeError):
                    channels, sample_rate = 1, 44100
                if sample_rate <= 0:
                    sample_rate = 44100

                callback_failed = threading.Event()

                def audio_callback(indata: Any, _frames: int, _time_info: Any, _status: Any) -> None:
                    try:
                        level = float(np.sqrt(np.mean(np.square(indata, dtype=np.float64))))
                        if not math.isfinite(level):
                            level = 0.0
                        with self._audio_lock:
                            self._volume = max(0.0, level)
                    except Exception:
                        # Запрашиваем перезапуск потока, но не выпускаем исключение из callback.
                        callback_failed.set()

                stream = sd.InputStream(
                    device=device,
                    channels=channels,
                    samplerate=sample_rate,
                    blocksize=1024,
                    dtype="float32",
                    callback=audio_callback,
                )
                stream.start()
                label = "Микрофон работает."
                self._audio_status_queue.put(("ok", label))
                while not self._audio_stop.wait(0.15):
                    with self._audio_lock:
                        changed = revision != self._audio_revision
                    if changed:
                        break
                    if callback_failed.is_set() or not stream.active:
                        raise RuntimeError("Поток микрофона остановился")
            except Exception:
                self._audio_status_queue.put(
                    ("error", "Не удалось открыть микрофон; повторная попытка через несколько секунд.")
                )
                self._audio_stop.wait(2.0)
            finally:
                if stream is not None:
                    try:
                        stream.stop()
                    except Exception:
                        pass
                    try:
                        stream.close()
                    except Exception:
                        pass

    def _poll_audio_status(self) -> None:
        if self._closing:
            return
        try:
            while True:
                _kind, message = self._audio_status_queue.get_nowait()
                self._set_status(message)
        except queue.Empty:
            pass
        with self._audio_lock:
            level = self._volume
        self._volume = level
        self._draw_meter()
        self.root.after(250, self._poll_audio_status)

    def _set_status(self, text: str) -> None:
        self._audio_status = text
        if hasattr(self, "status_label"):
            try:
                self.status_label.configure(text=text)
                if hasattr(self, "status_indicator"):
                    lowered = text.lower()
                    has_error = any(word in lowered for word in ("ошиб", "недоступен", "не удалось", "отключён"))
                    color = "#35D06F" if "работает" in lowered else "#FF6B6B" if has_error else "#F0B44D"
                    self.status_indicator.configure(foreground=color)
            except tk.TclError:
                pass

    def _on_key_press(self, event: Any) -> Optional[str]:
        keysym = str(getattr(event, "keysym", "")).lower()
        keycode = getattr(event, "keycode", None)
        if keysym in ("h", "р", "cyrillic_er") or keycode == 72:
            self._toggle_panel()
            return "break"
        return None

    def _toggle_panel(self) -> None:
        ToolTip.hide_all()
        if self._visible_panel:
            self.panel.pack_forget()
            self._visible_panel = False
        else:
            self.panel.pack(side="bottom", fill="x")
            self._visible_panel = True
        self._redraw_avatar()

    def _on_root_configure(self, event: Any) -> None:
        if event.widget is self.root:
            self._schedule_redraw()

    def _on_canvas_configure(self, _event: Any) -> None:
        self._schedule_redraw()
        self._draw_meter()

    def _schedule_redraw(self) -> None:
        if self._redraw_job is not None:
            try:
                self.root.after_cancel(self._redraw_job)
            except tk.TclError:
                pass
        self._redraw_job = self.root.after(35, self._redraw_avatar)

    def _draw_meter(self) -> None:
        if not hasattr(self, "meter"):
            return
        try:
            width = self.meter.winfo_width()
            height = self.meter.winfo_height()
            if width < 8 or height < 8:
                return
            self.meter.delete("all")
            level = min(1.0, max(0.0, self._volume * 5.0))
            # RMS отображается как уровень * 5, а порог речи равен RMS * 500.
            # Поэтому координата маркера на той же шкале равна значению порога / 100.
            threshold = min(1.0, max(0.0, float(self.threshold.get()) / 100.0))
            fill_width = int((width - 2) * level)
            self.meter.create_rectangle(1, 1, 1 + fill_width, height - 1, fill="#35D06F", outline="")
            mark_x = 1 + int((width - 2) * threshold)
            self.meter.create_line(mark_x, 0, mark_x, height, fill="#FF9A2E", width=2)
        except (tk.TclError, ValueError):
            pass

    def _tick(self) -> None:
        if self._closing:
            return
        now = time.monotonic()
        with self._audio_lock:
            volume = self._volume
        is_talking = volume * 500.0 > float(self.threshold.get())
        if is_talking and not self._talking:
            self._bounce_started = now
            self._blink_active = False
        self._talking = is_talking

        if not is_talking:
            if self._blink_active and now >= self._blink_until:
                self._blink_active = False
                self._next_blink = now + 1.5 + ((now * 17.0) % 0.5)
            elif not self._blink_active and now >= self._next_blink:
                self._blink_active = True
                self._blink_until = now + 0.15
        else:
            self._blink_active = False

        self._redraw_avatar()
        self.root.after(40, self._tick)

    def _redraw_avatar(self) -> None:
        self._redraw_job = None
        if self._closing:
            return
        try:
            width = max(1, self.canvas.winfo_width())
            height = max(1, self.canvas.winfo_height())
            self.canvas.delete("avatar")
            now = time.monotonic()
            bounce = 0.0
            if self._talking:
                elapsed = now - self._bounce_started
                if 0.0 <= elapsed <= 0.30:
                    bounce = -7.0 * math.sin(math.pi * elapsed / 0.30)
            if self.frames:
                self._draw_custom_avatar(width, height, bounce)
            else:
                self._draw_cat(width, height, bounce)
        except tk.TclError:
            pass

    def _draw_custom_avatar(self, width: int, height: int, bounce: float) -> None:
        if self._talking:
            image = self.frames.get(2) or self.frames.get(1) or self.frames.get(3)
        elif self._blink_active and 3 in self.frames:
            image = self.frames[3]
        else:
            image = self.frames.get(1) or self.frames.get(2) or self.frames.get(3)
        if image is None:
            self._draw_cat(width, height, bounce)
            return

        breathing = self._blink_active and not self._talking and 3 not in self.frames
        target_w = max(1, int(width * 0.78))
        target_h = max(1, int(height * 0.86))
        scale = min(target_w / image.width, target_h / image.height)
        new_width = max(1, int(image.width * scale))
        new_height = max(1, int(image.height * scale))
        if breathing:
            new_height = max(1, new_height - 3)
        resized = image.resize((new_width, new_height), Image.Resampling.LANCZOS)
        self._photo_image = ImageTk.PhotoImage(resized, master=self.root)
        vertical_offset = 2.5 if breathing else 0.0
        self.canvas.create_image(
            width / 2,
            height / 2 + bounce + vertical_offset,
            image=self._photo_image,
            anchor="center",
            tags="avatar",
        )

    def _draw_cat(self, width: int, height: int, bounce: float) -> None:
        # Встроенный аватар оформлен как эмблема: оранжевый медальон и
        # выразительная серая мордочка. Зелёный фон холста остаётся нетронутым.
        # Рисунок остаётся векторным и не теряет чёткость при увеличении холста.
        scale = min(width / 430.0, height / 430.0, 1.45)
        cx = width / 2.0
        cy = height / 2.0 + bounce
        blink = self._blink_active and not self._talking

        def point(x: float, y: float) -> Tuple[float, float]:
            return cx + x * scale, cy + y * scale

        def polygon(
            points: Tuple[Tuple[float, float], ...],
            fill: str,
            outline_color: str,
            line_width: float = 3,
        ) -> None:
            coords = [coordinate for p in points for coordinate in point(*p)]
            self.canvas.create_polygon(
                *coords,
                fill=fill,
                outline=outline_color,
                width=max(1, line_width * scale),
                joinstyle="round",
                tags="avatar",
            )

        def line(
            points: Tuple[Tuple[float, float], ...],
            color: str,
            line_width: float = 3,
            smooth: bool = False,
        ) -> None:
            coords = [coordinate for p in points for coordinate in point(*p)]
            self.canvas.create_line(
                *coords,
                fill=color,
                width=max(1, line_width * scale),
                capstyle="round",
                joinstyle="round",
                smooth=smooth,
                splinesteps=18,
                tags="avatar",
            )

        outline = "#29272B"
        fur = "#808080"
        fur_light = "#A1A1A1"
        fur_shadow = "#626268"

        # Эмблема с тонким тёплым кантом и несколькими мягкими бликами.
        bx1, by1 = point(-166, -166)
        bx2, by2 = point(166, 166)
        self.canvas.create_oval(
            bx1, by1, bx2, by2,
            fill="#D9630A",
            outline=outline,
            width=max(3, 6 * scale),
            tags="avatar",
        )
        # Три тёплых кольца создают эффект лакированного значка.
        glow1 = (point(-157, -157), point(157, 157))
        self.canvas.create_oval(
            glow1[0][0], glow1[0][1], glow1[1][0], glow1[1][1],
            fill="#F58212", outline="", tags="avatar",
        )
        glow2 = (point(-147, -147), point(147, 147))
        self.canvas.create_oval(
            glow2[0][0], glow2[0][1], glow2[1][0], glow2[1][1],
            fill="#FF9620", outline="", tags="avatar",
        )
        ix1, iy1 = point(-157, -157)
        ix2, iy2 = point(157, 157)
        self.canvas.create_oval(
            ix1, iy1, ix2, iy2,
            outline="#FFC15A",
            width=max(1, 2 * scale),
            tags="avatar",
        )
        # Небольшие искры на ободке делают значок живее, не отвлекая от лица.
        for sx, sy, radius in ((-132, -8, 3), (132, -8, 3), (-113, 92, 2), (113, 92, 2)):
            px, py = point(sx, sy)
            r = radius * scale
            self.canvas.create_oval(
                px - r, py - r, px + r, py + r,
                fill="#FFD27A", outline="", tags="avatar",
            )

        # Уши — позади головы; внутренняя часть имеет отдельный розовый кант.
        polygon(((-119, -67), (-111, -151), (-42, -101)), fur, outline, 5)
        polygon(((119, -67), (111, -151), (42, -101)), fur, outline, 5)
        polygon(((-104, -89), (-101, -132), (-68, -105)), "#F19AAF", "#B65C72", 2)
        polygon(((104, -89), (101, -132), (68, -105)), "#F19AAF", "#B65C72", 2)
        polygon(((-99, -96), (-98, -121), (-79, -105)), "#F7B6C4", "#F7B6C4", 1)
        polygon(((99, -96), (98, -121), (79, -105)), "#F7B6C4", "#F7B6C4", 1)

        # Мягкая тень под мордочкой и округлая голова.
        hx1, hy1 = point(-130, -103)
        hx2, hy2 = point(130, 132)
        sx1, sy1 = point(-122, -94)
        sx2, sy2 = point(122, 137)
        self.canvas.create_oval(
            sx1, sy1, sx2, sy2,
            fill=fur_shadow,
            outline="",
            tags="avatar",
        )
        # Небольшие щёчные кисточки делают силуэт узнаваемо кошачьим.
        polygon(((-108, 29), (-143, 48), (-119, 72), (-99, 63)), fur, outline, 3)
        polygon(((108, 29), (143, 48), (119, 72), (99, 63)), fur, outline, 3)
        self.canvas.create_oval(
            hx1, hy1, hx2, hy2,
            fill=fur,
            outline=outline,
            width=max(2, 4 * scale),
            tags="avatar",
        )

        # Лёгкие блики и короткие штрихи шерсти добавляют глубину рисунку.
        line(((-77, -75), (-48, -88), (-16, -91)), "#A7A7A7", 2.4, True)
        line(((16, -91), (48, -88), (77, -75)), "#707075", 1.8, True)
        line(((-14, -79), (-5, -86), (0, -88), (5, -86), (14, -79)), "#66666B", 1.8, True)
        cheek_left = point(-82, 42)
        cheek_right = point(82, 42)
        for px, py in (cheek_left, cheek_right):
            rx, ry = 25 * scale, 18 * scale
            self.canvas.create_oval(
                px - rx, py - ry, px + rx, py + ry,
                fill=fur_light,
                outline="",
                tags="avatar",
            )

        # Объёмная светлая переносица и две мягкие подушечки усов.
        muzzle_a = point(-43, 21)
        muzzle_b = point(43, 78)
        self.canvas.create_oval(
            muzzle_a[0], muzzle_a[1], muzzle_b[0], muzzle_b[1],
            fill="#909095",
            outline="#77777D",
            width=max(1, 1.2 * scale),
            tags="avatar",
        )
        for mx in (-22, 22):
            pad_a = point(mx - 19, 34)
            pad_b = point(mx + 19, 61)
            self.canvas.create_oval(
                pad_a[0], pad_a[1], pad_b[0], pad_b[1],
                fill="#A5A5A8",
                outline="#85858A",
                width=max(1, 0.9 * scale),
                tags="avatar",
            )
        line(((-29, 79), (0, 86), (29, 79)), "#6C6C72", 1.8, True)

        # Прищуренные янтарные глаза, тёмные вертикальные зрачки и блики.
        if blink:
            line(((-92, -26), (-70, -32), (-49, -29), (-30, -22)), outline, 5)
            line(((30, -22), (49, -29), (70, -32), (92, -26)), outline, 5)
            line(((-92, -20), (-67, -24), (-43, -22)), "#A6A6A6", 1.5)
            line(((43, -22), (67, -24), (92, -20)), "#A6A6A6", 1.5)
        else:
            polygon(
                ((-99, -30), (-80, -45), (-52, -43), (-29, -28), (-50, -17), (-79, -18)),
                "#FF8C00", outline, 2.5,
            )
            polygon(
                ((99, -30), (80, -45), (52, -43), (29, -28), (50, -17), (79, -18)),
                "#FF8C00", outline, 2.5,
            )
            # Золотистые внутренние переливы подчёркивают янтарную радужку.
            polygon(((-86, -25), (-71, -21), (-53, -21), (-39, -27), (-53, -29), (-72, -29)), "#FFB52E", "#FFB52E", 1)
            polygon(((86, -25), (71, -21), (53, -21), (39, -27), (53, -29), (72, -29)), "#FFB52E", "#FFB52E", 1)
            for px, py in (point(-59, -30), point(59, -30)):
                rx, ry = 5.0 * scale, 10.5 * scale
                self.canvas.create_oval(
                    px - rx, py - ry, px + rx, py + ry,
                    fill="#24170D", outline="", tags="avatar",
                )
                self.canvas.create_oval(
                    px - 1.5 * scale, py - 6 * scale,
                    px + 1.5 * scale, py - 3 * scale,
                    fill="#FFF0C7", outline="", tags="avatar",
                )
                self.canvas.create_oval(
                    px - 3.0 * scale, py - 8.0 * scale,
                    px - 1.8 * scale, py - 6.8 * scale,
                    fill="#FFFFFF", outline="", tags="avatar",
                )
            # Выразительные приподнятые веки — хитрый, но дружелюбный взгляд.
            line(((-106, -37), (-80, -56), (-50, -52), (-28, -36)), outline, 5)
            line(((106, -37), (80, -56), (50, -52), (28, -36)), outline, 5)
            line(((-96, -39), (-78, -51), (-58, -50)), "#A3A3A3", 1.5)
            line(((58, -50), (78, -51), (96, -39)), "#A3A3A3", 1.5)

        # Нос, симметричные подушечки усов и улыбка.
        polygon(((-12, 1), (12, 1), (0, 13)), "#F19AAF", "#6F414B", 2)
        line(((-5, 4), (-1, 3)), "#FFD4DB", 1.7)
        line(((0, 13), (0, 23)), outline, 2.5)
        if self._talking:
            mx1, my1 = point(-27, 22)
            mx2, my2 = point(27, 68)
            self.canvas.create_oval(
                mx1, my1, mx2, my2,
                fill="#35151D",
                outline=outline,
                width=max(1, 2.5 * scale),
                tags="avatar",
            )
            tx1, ty1 = point(-14, 48)
            tx2, ty2 = point(14, 64)
            self.canvas.create_oval(
                tx1, ty1, tx2, ty2,
                fill="#F07891",
                outline="",
                tags="avatar",
            )
            line(((-13, 54), (0, 51), (13, 54)), "#FFB0BE", 1.5, True)
        else:
            line(((-2, 22), (8, 33), (20, 38), (32, 34), (40, 27)), outline, 3.5, True)
            line(((-2, 22), (-12, 28), (-22, 26)), outline, 2.7, True)
            # Маленький клык добавляет кошке озорства.
            polygon(((29, 34), (36, 32), (34, 39)), "#FFF1D8", "#FFF1D8", 1)

        # Усы с тонкими верхними бликами и аккуратными точками у основания.
        whisker_sets = (
            (((-36, 25), (-65, 18), (-96, 20)), "#48484D"),
            (((-38, 34), (-70, 36), (-98, 46)), "#55555A"),
            (((-36, 43), (-63, 53), (-87, 65)), "#66666A"),
            (((36, 25), (65, 18), (96, 20)), "#48484D"),
            (((38, 34), (70, 36), (98, 46)), "#55555A"),
            (((36, 43), (63, 53), (87, 65)), "#66666A"),
        )
        for points, color in whisker_sets:
            line(points, color, 2.2, True)
        for x, y in ((-37, 24), (-32, 33), (-27, 42), (37, 24), (32, 33), (27, 42)):
            px, py = point(x, y)
            r = 1.8 * scale
            self.canvas.create_oval(
                px - r, py - r, px + r, py + r,
                fill="#424247", outline="", tags="avatar",
            )

        # Небольшая эмблемная плашка по мотивам референса.
        label_a = point(-59, 137)
        label_b = point(59, 162)
        self.canvas.create_oval(
            label_a[0], label_a[1], label_b[0], label_b[1],
            fill="#29272B",
            outline="#FFD06A",
            width=max(1, 1.6 * scale),
            tags="avatar",
        )
        label_x, label_y = point(0, 149.5)
        self.canvas.create_text(
            label_x, label_y,
            text="ARTKOT",
            fill="#FFF0D1",
            font=("Segoe UI", max(8, int(10 * scale)), "bold"),
            tags="avatar",
        )

    def close(self) -> None:
        if self._closing:
            return
        self._closing = True
        if self._save_job is not None:
            try:
                self.root.after_cancel(self._save_job)
            except tk.TclError:
                pass
        self._audio_stop.set()
        self._save_config()
        try:
            self.root.destroy()
        except tk.TclError:
            pass


def main() -> None:
    root = tk.Tk()
    PngTuberApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
