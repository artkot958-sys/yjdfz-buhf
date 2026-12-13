#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Локальная админ-панель PNGТубера: публичная статистика скачиваний GitHub."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import threading
import tkinter as tk
from datetime import datetime
from tkinter import ttk
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


RELEASE_API = "https://api.github.com/repos/artkot958-sys/yjdfz-buhf/releases/tags/pngtuber-windows-latest"
PASSWORD_SALT = base64.b64decode("K+/4uZSH9doNMtv7gDiNIQ==")
PASSWORD_DIGEST = base64.b64decode("U2YEFBEYnxJuINuH4fB3EsfAYmkyrX7mPfI6iyhox5E=")
PASSWORD_ITERATIONS = 600_000

BG = "#10141c"
PANEL = "#191f2b"
PANEL_LIGHT = "#202938"
TEXT = "#f2f5f9"
MUTED = "#a5b0c0"
ACCENT = "#f2a65a"
GREEN = "#65c995"
RED = "#f17b7b"
FONT = "Segoe UI"


def password_matches(candidate: str) -> bool:
    candidate_digest = hashlib.pbkdf2_hmac(
        "sha256", candidate.encode("utf-8"), PASSWORD_SALT, PASSWORD_ITERATIONS
    )
    return hmac.compare_digest(candidate_digest, PASSWORD_DIGEST)


class AdminPanel:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("PNGТубер · Админ-панель")
        self.root.geometry("780x590")
        self.root.minsize(680, 520)
        self.root.configure(bg=BG)
        self.root.option_add("*Font", (FONT, 10))
        self._configure_styles()
        self._show_login()

    def _configure_styles(self) -> None:
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure("TFrame", background=BG)
        style.configure("Card.TFrame", background=PANEL)
        style.configure("TLabel", background=BG, foreground=TEXT, font=(FONT, 10))
        style.configure("Muted.TLabel", background=BG, foreground=MUTED, font=(FONT, 9))
        style.configure("Card.TLabel", background=PANEL, foreground=TEXT, font=(FONT, 10))
        style.configure("CardMuted.TLabel", background=PANEL, foreground=MUTED, font=(FONT, 9))
        style.configure("Title.TLabel", background=BG, foreground=TEXT, font=(FONT, 22, "bold"))
        style.configure("CardTitle.TLabel", background=PANEL, foreground=MUTED, font=(FONT, 9))
        style.configure("Metric.TLabel", background=PANEL, foreground=TEXT, font=(FONT, 25, "bold"))
        style.configure("Accent.TButton", background=ACCENT, foreground="#17130e", padding=(16, 10), font=(FONT, 10, "bold"), borderwidth=0)
        style.map("Accent.TButton", background=[("active", "#ffc27c"), ("disabled", "#766149")])
        style.configure("TEntry", fieldbackground=PANEL_LIGHT, foreground=TEXT, insertcolor=TEXT, padding=10, borderwidth=0)

    def _clear(self) -> None:
        for child in self.root.winfo_children():
            child.destroy()

    def _show_login(self) -> None:
        self._clear()
        wrapper = tk.Frame(self.root, bg=BG)
        wrapper.place(relx=0.5, rely=0.5, anchor="center", width=400)
        tk.Label(wrapper, text="PNGТубер", bg=BG, fg=TEXT, font=(FONT, 25, "bold")).pack(anchor="w")
        tk.Label(wrapper, text="Закрытая панель администратора", bg=BG, fg=MUTED, font=(FONT, 10)).pack(anchor="w", pady=(4, 22))

        card = tk.Frame(wrapper, bg=PANEL, padx=22, pady=22)
        card.pack(fill="x")
        tk.Label(card, text="Вход", bg=PANEL, fg=TEXT, font=(FONT, 14, "bold")).pack(anchor="w")
        tk.Label(card, text="Введите пароль для продолжения", bg=PANEL, fg=MUTED).pack(anchor="w", pady=(5, 13))
        self.password_entry = ttk.Entry(card, show="●")
        self.password_entry.pack(fill="x")
        self.login_error = tk.Label(card, text="", bg=PANEL, fg=RED, font=(FONT, 9))
        self.login_error.pack(anchor="w", pady=(7, 0))
        ttk.Button(card, text="Войти", style="Accent.TButton", command=self._check_password).pack(fill="x", pady=(12, 0))
        self.password_entry.bind("<Return>", lambda _event: self._check_password())
        tk.Label(wrapper, text="Данные панели загружаются из публичной статистики GitHub.", bg=BG, fg=MUTED, font=(FONT, 8)).pack(anchor="w", pady=(14, 0))
        self.password_entry.focus_set()

    def _check_password(self) -> None:
        if password_matches(self.password_entry.get()):
            self._show_dashboard()
        else:
            self.login_error.configure(text="Неверный пароль. Попробуйте ещё раз.")
            self.password_entry.delete(0, tk.END)
            self.password_entry.focus_set()

    def _show_dashboard(self) -> None:
        self._clear()
        outer = ttk.Frame(self.root, padding=(26, 22))
        outer.pack(fill="both", expand=True)

        header = ttk.Frame(outer)
        header.pack(fill="x", pady=(0, 18))
        title_block = ttk.Frame(header)
        title_block.pack(side="left", fill="x", expand=True)
        ttk.Label(title_block, text="Панель управления", style="Title.TLabel").pack(anchor="w")
        ttk.Label(title_block, text="PNGТубер · публичная статистика выпуска", style="Muted.TLabel").pack(anchor="w", pady=(4, 0))
        self.refresh_button = ttk.Button(header, text="Обновить статистику", style="Accent.TButton", command=self._refresh_stats)
        self.refresh_button.pack(side="right", anchor="center")

        grid = ttk.Frame(outer)
        grid.pack(fill="x")
        grid.columnconfigure(0, weight=1, uniform="metric")
        grid.columnconfigure(1, weight=1, uniform="metric")
        self.metric_labels: dict[str, ttk.Label] = {}
        metrics = [
            ("pngtuber.exe", "Скачивания приложения"),
            ("pngtuber_setup.exe", "Скачивания установщика"),
            ("active", "Активные пользователи сейчас"),
        ]
        for index, (key, heading) in enumerate(metrics):
            card = ttk.Frame(grid, style="Card.TFrame", padding=(18, 15))
            card.grid(row=index // 2, column=index % 2, sticky="nsew", padx=(0 if index % 2 == 0 else 7, 7 if index % 2 == 0 else 0), pady=(0, 14))
            ttk.Label(card, text=heading, style="CardTitle.TLabel", wraplength=290).pack(anchor="w")
            value = ttk.Label(card, text="—", style="Metric.TLabel")
            value.pack(anchor="w", pady=(9, 0))
            self.metric_labels[key] = value

        note = tk.Frame(outer, bg=PANEL, padx=17, pady=14)
        note.pack(fill="x", pady=(0, 14))
        tk.Label(note, text="Важно про цифры", bg=PANEL, fg=ACCENT, font=(FONT, 10, "bold")).pack(anchor="w")
        tk.Label(
            note,
            text="GitHub считает скачивания файлов релиза, а не уникальные установки или людей. Один человек может скачать файл несколько раз. Счётчик активных пользователей пока недоступен: для него нужен отдельный сервер и согласие пользователей в самом PNGТубере.",
            bg=PANEL,
            fg=MUTED,
            justify="left",
            wraplength=680,
            font=(FONT, 9),
        ).pack(anchor="w", pady=(5, 0))

        self.status_label = ttk.Label(outer, text="Подключение к GitHub…", style="Muted.TLabel")
        self.status_label.pack(anchor="w")
        ttk.Label(outer, text="Запрос только читает публичные данные релиза. Панель не отправляет сведения об установках.", style="Muted.TLabel", wraplength=710).pack(anchor="w", pady=(8, 0))
        self._refresh_stats()

    def _refresh_stats(self) -> None:
        if not hasattr(self, "metric_labels"):
            return
        self.refresh_button.configure(state="disabled")
        self.status_label.configure(text="Получаю данные GitHub…")
        threading.Thread(target=self._fetch_release, daemon=True).start()

    def _fetch_release(self) -> None:
        request = Request(
            RELEASE_API,
            headers={"Accept": "application/vnd.github+json", "User-Agent": "PNGtuber-Admin-Panel"},
        )
        try:
            with urlopen(request, timeout=12) as response:
                release = json.loads(response.read().decode("utf-8"))
            tracked_assets = {"pngtuber.exe", "pngtuber_setup.exe"}
            counts = {
                asset.get("name"): int(asset.get("download_count", 0))
                for asset in release.get("assets", [])
                if asset.get("name") in tracked_assets
            }
            timestamp = release.get("published_at") or release.get("created_at") or ""
            self.root.after(0, lambda: self._show_counts(counts, timestamp))
        except (HTTPError, URLError, TimeoutError, OSError, ValueError, TypeError) as error:
            self.root.after(0, lambda error=error: self._show_error(error))

    def _show_counts(self, counts: dict[str, int], timestamp: str) -> None:
        if not self.root.winfo_exists() or not hasattr(self, "metric_labels"):
            return
        for name in ("pngtuber.exe", "pngtuber_setup.exe", "pngtuber_santa.exe"):
            self.metric_labels[name].configure(text=f"{counts.get(name, 0):,}".replace(",", " "))
        self.metric_labels["active"].configure(text="—")
        if timestamp:
            try:
                parsed = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
                timestamp = parsed.astimezone().strftime("%d.%m.%Y %H:%M")
            except ValueError:
                pass
        self.status_label.configure(text=f"Обновлено: {datetime.now().astimezone().strftime('%d.%m.%Y %H:%M')} · выпуск опубликован: {timestamp or 'дата неизвестна'}")
        self.refresh_button.configure(state="normal")

    def _show_error(self, error: Exception) -> None:
        if not self.root.winfo_exists() or not hasattr(self, "status_label"):
            return
        self.status_label.configure(text=f"Не удалось загрузить статистику GitHub: {error}")
        self.refresh_button.configure(state="normal")


def main() -> None:
    root = tk.Tk()
    AdminPanel(root)
    root.mainloop()


if __name__ == "__main__":
    main()
