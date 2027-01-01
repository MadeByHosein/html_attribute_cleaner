import os
import sys
import tkinter as tk
from tkinter import filedialog, messagebox

import customtkinter as ctk

from core import clean_text, detect_content


APP_NAME = "HTML Cleaner"
APP_VERSION = "1.1.0"


class HTMLCleanerApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title(f"{APP_NAME} | پاکسازی HTML و تبدیل Markdown")
        self.geometry("1360x840")
        self.minsize(1100, 700)

        # Appearance
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        # Colors / fonts
        self.colors = {
            "bg": "#0B1220",
            "surface": "#121B2B",
            "surface_2": "#172335",
            "border": "#26344A",
            "text": "#EAF2FF",
            "muted": "#9AB0C9",
            "accent": "#3B82F6",
            "accent_hover": "#2563EB",
            "success": "#22C55E",
            "warning": "#F59E0B",
        }
        self.fonts = {
            "title": ctk.CTkFont(family="Segoe UI", size=28, weight="bold"),
            "subtitle": ctk.CTkFont(family="Segoe UI", size=13),
            "section": ctk.CTkFont(family="Segoe UI", size=15, weight="bold"),
            "body": ctk.CTkFont(family="Segoe UI", size=13),
            "small": ctk.CTkFont(family="Segoe UI", size=12),
            # Use a font with reliable Persian/Arabic shaping on Windows for mixed FA/EN text.
            "mono": ctk.CTkFont(family="Segoe UI", size=13),
            "badge": ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
        }

        self.configure(fg_color=self.colors["bg"])

        # State
        self.remove_attrs_var = tk.BooleanVar(value=True)
        self.convert_md_var = tk.BooleanVar(value=True)
        self.preserve_structure_var = tk.BooleanVar(value=True)
        self.remove_links_var = tk.BooleanVar(value=False)
        self.status_state = tk.StringVar(value="آماده")
        self._busy = False

        self._build_ui()
        self._bind_shortcuts()
        self._refresh_counts()

        # Focus input for immediate Ctrl+V
        self.after(100, self._focus_input)

    # ---------------- UI ----------------
    def _build_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        self._build_header()
        self._build_settings_bar()
        self._build_main_panels()
        self._build_footer()

    def _build_header(self):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=24, pady=(20, 10))
        header.grid_columnconfigure(0, weight=1)
        header.grid_columnconfigure(1, weight=0)

        left = ctk.CTkFrame(header, fg_color="transparent")
        left.grid(row=0, column=0, sticky="w")

        badge = ctk.CTkLabel(
            left,
            text="DESKTOP TOOL",
            font=self.fonts["badge"],
            text_color="#93C5FD",
            fg_color="#13243D",
            corner_radius=999,
            padx=12,
            pady=6,
        )
        badge.pack(anchor="w")

        title_row = ctk.CTkFrame(left, fg_color="transparent")
        title_row.pack(anchor="w", pady=(10, 4))

        logo = ctk.CTkLabel(
            title_row,
            text="</>",
            width=44,
            height=44,
            corner_radius=12,
            fg_color="#1D4ED8",
            text_color="white",
            font=ctk.CTkFont(family="Consolas", size=18, weight="bold"),
        )
        logo.pack(side="left", padx=(0, 12))

        ctk.CTkLabel(
            title_row,
            text=APP_NAME,
            font=self.fonts["title"],
            text_color=self.colors["text"],
        ).pack(side="left")

        ctk.CTkLabel(
            left,
            text="پاکسازی Attributeهای HTML و تبدیل Markdown به HTML تمیز — سریع، ساده و قابل اتکا.",
            font=self.fonts["subtitle"],
            text_color=self.colors["muted"],
        ).pack(anchor="w")

        right = ctk.CTkFrame(header, fg_color="transparent")
        right.grid(row=0, column=1, sticky="e")

        self.status_chip = ctk.CTkLabel(
            right,
            text="● آماده",
            font=self.fonts["small"],
            text_color="#86EFAC",
            fg_color="#132B1F",
            corner_radius=999,
            padx=14,
            pady=8,
        )
        self.status_chip.pack(anchor="e")

        ctk.CTkLabel(
            right,
            text=f"Version {APP_VERSION}",
            font=self.fonts["small"],
            text_color=self.colors["muted"],
        ).pack(anchor="e", pady=(8, 0))

    def _build_settings_bar(self):
        bar = ctk.CTkFrame(self, fg_color=self.colors["surface"], corner_radius=18, border_width=1, border_color=self.colors["border"])
        bar.grid(row=1, column=0, sticky="ew", padx=24, pady=(0, 14))
        bar.grid_columnconfigure(0, weight=1)
        bar.grid_columnconfigure(1, weight=0)

        left = ctk.CTkFrame(bar, fg_color="transparent")
        left.grid(row=0, column=0, sticky="w", padx=18, pady=14)

        ctk.CTkLabel(left, text="تنظیمات پردازش", font=self.fonts["section"], text_color=self.colors["text"]).pack(anchor="w")
        toggles = ctk.CTkFrame(left, fg_color="transparent")
        toggles.pack(anchor="w", pady=(8, 0))

        self._make_toggle(toggles, "حذف Attributeهای HTML", self.remove_attrs_var, 0)
        self._make_toggle(toggles, "تبدیل Markdown به HTML", self.convert_md_var, 1)
        self._make_toggle(toggles, "حفظ ساختار (تیتر/جدول/لیست/بولد)", self.preserve_structure_var, 2)
        self._make_toggle(toggles, "حذف لینک‌ها (a)", self.remove_links_var, 3)

        actions = ctk.CTkFrame(bar, fg_color="transparent")
        actions.grid(row=0, column=1, sticky="e", padx=18, pady=14)

        self.process_btn = ctk.CTkButton(
            actions,
            text="پردازش (Ctrl+Enter)",
            command=self.process_text,
            height=42,
            corner_radius=12,
            font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"),
            fg_color=self.colors["accent"],
            hover_color=self.colors["accent_hover"],
        )
        self.process_btn.pack(side="left", padx=(0, 10))

        self.copy_btn = ctk.CTkButton(
            actions,
            text="کپی خروجی",
            command=self.copy_output,
            height=42,
            corner_radius=12,
            font=self.fonts["body"],
            fg_color="#1E3A5F",
            hover_color="#27486F",
            border_width=1,
            border_color="#35557D",
        )
        self.copy_btn.pack(side="left", padx=(0, 10))

        self.save_btn = ctk.CTkButton(
            actions,
            text="ذخیره خروجی",
            command=self.save_output,
            height=42,
            corner_radius=12,
            font=self.fonts["body"],
            fg_color="#1B2B3F",
            hover_color="#243A55",
            border_width=1,
            border_color=self.colors["border"],
        )
        self.save_btn.pack(side="left")

    def _make_toggle(self, parent, text, variable, col):
        cb = ctk.CTkCheckBox(
            parent,
            text=text,
            variable=variable,
            font=self.fonts["small"],
            text_color=self.colors["text"],
            fg_color=self.colors["accent"],
            hover_color=self.colors["accent_hover"],
            border_color="#4B647F",
            corner_radius=6,
            checkbox_width=20,
            checkbox_height=20,
        )
        cb.grid(row=0, column=col, padx=(0, 18), pady=4, sticky="w")

    def _build_main_panels(self):
        main = ctk.CTkFrame(self, fg_color="transparent")
        main.grid(row=2, column=0, sticky="nsew", padx=24, pady=(0, 10))
        main.grid_columnconfigure(0, weight=1)
        main.grid_columnconfigure(1, weight=1)
        main.grid_rowconfigure(0, weight=1)

        # Output left, Input right (Persian-friendly as requested before)
        self.output_panel = self._build_text_panel(
            main,
            col=0,
            title="خروجی HTML",
            subtitle="نتیجه پردازش اینجا نمایش داده می‌شود",
            badge="OUTPUT",
            is_input=False,
        )
        self.input_panel = self._build_text_panel(
            main,
            col=1,
            title="ورودی",
            subtitle="متن یا کد HTML/Markdown را اینجا پیست کنید (Ctrl+V)",
            badge="INPUT",
            is_input=True,
        )

    def _build_text_panel(self, parent, col, title, subtitle, badge, is_input):
        panel = ctk.CTkFrame(parent, fg_color=self.colors["surface"], corner_radius=18, border_width=1, border_color=self.colors["border"])
        panel.grid(row=0, column=col, sticky="nsew", padx=(0, 10) if col == 0 else (10, 0))
        panel.grid_columnconfigure(0, weight=1)
        panel.grid_rowconfigure(2, weight=1)

        head = ctk.CTkFrame(panel, fg_color="transparent")
        head.grid(row=0, column=0, sticky="ew", padx=18, pady=(16, 6))
        head.grid_columnconfigure(0, weight=1)

        title_wrap = ctk.CTkFrame(head, fg_color="transparent")
        title_wrap.grid(row=0, column=0, sticky="w")

        ctk.CTkLabel(title_wrap, text=title, font=self.fonts["section"], text_color=self.colors["text"]).pack(anchor="w")
        ctk.CTkLabel(title_wrap, text=subtitle, font=self.fonts["small"], text_color=self.colors["muted"]).pack(anchor="w", pady=(2, 0))

        ctk.CTkLabel(
            head,
            text=badge,
            font=self.fonts["badge"],
            text_color="#93C5FD" if is_input else "#86EFAC",
            fg_color="#15263F" if is_input else "#132B1F",
            corner_radius=999,
            padx=10,
            pady=5,
        ).grid(row=0, column=1, sticky="e")

        toolbar = ctk.CTkFrame(panel, fg_color="transparent")
        toolbar.grid(row=1, column=0, sticky="ew", padx=18, pady=(0, 8))
        toolbar.grid_columnconfigure(0, weight=1)

        info_label = ctk.CTkLabel(toolbar, text="0 کاراکتر | 0 خط", font=self.fonts["small"], text_color=self.colors["muted"])
        info_label.grid(row=0, column=0, sticky="w")

        if is_input:
            btns = ctk.CTkFrame(toolbar, fg_color="transparent")
            btns.grid(row=0, column=1, sticky="e")
            ctk.CTkButton(
                btns, text="پاک کردن ورودی", width=120, height=32, corner_radius=10,
                font=self.fonts["small"], fg_color="#2A1E2A", hover_color="#3A2432",
                border_width=1, border_color="#5A2F45", text_color="#FCA5A5",
                command=self.clear_input
            ).pack(side="left", padx=(0, 8))
            ctk.CTkButton(
                btns, text="پیست", width=80, height=32, corner_radius=10,
                font=self.fonts["small"], fg_color="#1B2B3F", hover_color="#243A55",
                border_width=1, border_color=self.colors["border"],
                command=self.paste_from_clipboard
            ).pack(side="left")
        else:
            ctk.CTkButton(
                toolbar, text="پاک کردن خروجی", width=120, height=32, corner_radius=10,
                font=self.fonts["small"], fg_color="#1B2B3F", hover_color="#243A55",
                border_width=1, border_color=self.colors["border"],
                command=self.clear_output
            ).grid(row=0, column=1, sticky="e")

        textbox = ctk.CTkTextbox(
            panel,
            font=self.fonts["mono"],
            fg_color=self.colors["surface_2"],
            text_color=self.colors["text"],
            border_width=1,
            border_color="#2A3A52",
            corner_radius=14,
            wrap="none",
            undo=True,
        )
        textbox.grid(row=2, column=0, sticky="nsew", padx=18, pady=(0, 12))
        # Improve internal padding a bit
        try:
            textbox._textbox.configure(padx=12, pady=12, insertbackground="#EAF2FF", selectbackground="#2F5D8A")
        except Exception:
            pass

        hint = ctk.CTkLabel(
            panel,
            text=("می‌توانید مستقیم Ctrl+V بزنید. برای پردازش: Ctrl+Enter" if is_input else "می‌توانید خروجی را کپی یا به فایل HTML ذخیره کنید."),
            font=self.fonts["small"],
            text_color="#89A0BA",
        )
        hint.grid(row=3, column=0, sticky="w", padx=18, pady=(0, 14))

        return {"panel": panel, "textbox": textbox, "count": info_label}

    def _build_footer(self):
        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.grid(row=3, column=0, sticky="ew", padx=24, pady=(0, 18))
        footer.grid_columnconfigure(0, weight=1)

        self.status_label = ctk.CTkLabel(
            footer,
            text="آماده برای پردازش. متن خود را پیست کنید.",
            font=self.fonts["small"],
            text_color=self.colors["muted"],
            anchor="w",
        )
        self.status_label.grid(row=0, column=0, sticky="w")

        ctk.CTkLabel(
            footer,
            text="میانبرها: Ctrl+V پیست | Ctrl+Enter پردازش | Ctrl+A انتخاب همه | Ctrl+C کپی",
            font=self.fonts["small"],
            text_color="#7F95AE",
            anchor="e",
        ).grid(row=0, column=1, sticky="e")

    # ---------------- Behavior ----------------
    def _bind_shortcuts(self):
        self.bind_all("<Control-Return>", lambda e: self._run_shortcut(self.process_text))
        self.bind_all("<Control-v>", self._on_ctrl_v)
        self.bind_all("<Control-V>", self._on_ctrl_v)
        self.bind_all("<Control-a>", self._on_ctrl_a)
        self.bind_all("<Control-A>", self._on_ctrl_a)
        self.bind_all("<Control-KeyPress>", self._on_ctrl_keypress_fallback)

        # Count updates on key release in both boxes
        for box in (self.input_textbox, self.output_textbox):
            box.bind("<KeyRelease>", lambda e: self._refresh_counts(), add="+")
            box.bind("<<Paste>>", lambda e: self.after(30, self._after_paste_event), add="+")
            # Ensure standard shortcuts work consistently in Tk Text on Windows.
            try:
                box._textbox.bind("<Control-a>", self._select_all_event, add="+")
                box._textbox.bind("<Control-A>", self._select_all_event, add="+")
            except Exception:
                pass

    @property
    def input_textbox(self):
        return self.input_panel["textbox"]

    @property
    def output_textbox(self):
        return self.output_panel["textbox"]

    def _run_shortcut(self, fn):
        fn()
        return "break"

    def _focus_input(self):
        try:
            self.input_textbox.focus_set()
        except Exception:
            pass

    def _on_ctrl_v(self, event=None):
        # If a text widget already has focus, let native paste occur.
        widget = self.focus_get()
        if self._is_text_widget(widget):
            return None
        self.paste_from_clipboard()
        return "break"

    def _on_ctrl_keypress_fallback(self, event=None):
        # Persian/other layouts: physical keys on Windows (V=86, A=65).
        if event is None:
            return None
        keycode = getattr(event, "keycode", None)
        ctrl = bool(getattr(event, "state", 0) & 0x4)
        if not ctrl:
            return None

        if keycode == 86:  # V
            widget = self.focus_get()
            if self._is_text_widget(widget):
                return None  # let native paste happen
            self.paste_from_clipboard()
            return "break"

        if keycode == 65:  # A
            widget = self.focus_get()
            if self._is_text_widget(widget):
                try:
                    widget.tag_add("sel", "1.0", "end-1c")
                    widget.mark_set("insert", "end-1c")
                    widget.see("insert")
                    return "break"
                except Exception:
                    return None
        return None

    def _is_text_widget(self, widget):
        try:
            return widget is self.input_textbox._textbox or widget is self.output_textbox._textbox
        except Exception:
            return False

    def _select_all_event(self, event=None):
        widget = event.widget if event is not None else None
        try:
            if widget is None:
                return "break"
            widget.tag_add("sel", "1.0", "end-1c")
            widget.mark_set("insert", "1.0")
            widget.see("insert")
        except Exception:
            pass
        return "break"

    def _on_ctrl_a(self, event=None):
        widget = self.focus_get()
        try:
            if self._is_text_widget(widget):
                widget.tag_add("sel", "1.0", "end-1c")
                widget.mark_set("insert", "1.0")
                widget.see("insert")
                return "break"
        except Exception:
            pass
        return None

    def _after_paste_event(self):
        self._refresh_counts()
        # Auto-process after paste for smoother UX.
        try:
            focused = self.focus_get()
            if self._is_text_widget(focused) and focused == self.input_textbox._textbox:
                self.process_text(auto=True)
            elif self._is_text_widget(focused) and focused == self.output_textbox._textbox:
                # no-op for output paste
                pass
            else:
                # Fallback: if input has content, process (handles global paste cases)
                pass
        except Exception:
            pass

    def _get_input_text(self):
        return self.input_textbox.get("1.0", "end-1c")

    def _set_output_text(self, text):
        self.output_textbox.delete("1.0", "end")
        self.output_textbox.insert("1.0", text)

    def _set_status(self, message, kind="info"):
        colors = {
            "info": ("#93C5FD", "#13243D"),
            "success": ("#86EFAC", "#132B1F"),
            "warning": ("#FCD34D", "#2A2412"),
            "error": ("#FCA5A5", "#3A1D24"),
            "busy": ("#93C5FD", "#172A42"),
        }
        fg, bg = colors.get(kind, colors["info"])
        prefix = {
            "info": "●",
            "success": "✓",
            "warning": "!",
            "error": "×",
            "busy": "◌",
        }.get(kind, "●")
        self.status_chip.configure(text=f"{prefix} {kind_to_fa(kind)}", text_color=fg, fg_color=bg)
        self.status_label.configure(text=message, text_color=self.colors["muted"] if kind != "error" else "#FCA5A5")

    def _refresh_counts(self):
        in_text = self._get_input_text()
        out_text = self.output_textbox.get("1.0", "end-1c")
        in_info = detect_content(in_text)
        out_info = detect_content(out_text)
        self.input_panel["count"].configure(text=f"{in_info['chars']:,} کاراکتر | {in_info['lines']:,} خط")
        self.output_panel["count"].configure(text=f"{out_info['chars']:,} کاراکتر | {out_info['lines']:,} خط")

    def paste_from_clipboard(self):
        try:
            text = self.clipboard_get()
        except Exception:
            self._set_status("کلیپ‌بورد خالی است یا متن قابل خواندن نیست.", "warning")
            return
        if text is None:
            return
        self.input_textbox.focus_set()
        # Replace current content for predictable paste behavior.
        self.input_textbox.delete("1.0", "end")
        self.input_textbox.insert("1.0", text)
        self._refresh_counts()
        self.process_text(auto=True)
        self._set_status("متن از کلیپ‌بورد پیست شد و پردازش انجام شد.", "success")

    def process_text(self, auto=False):
        source = self._get_input_text()
        if not source.strip():
            if not auto:
                self._set_status("ورودی خالی است. ابتدا متن یا کد HTML/Markdown را پیست کنید.", "warning")
            self._set_output_text("")
            self._refresh_counts()
            return

        try:
            self._set_busy(True)
            result = clean_text(
                source,
                remove_attributes=self.remove_attrs_var.get(),
                convert_markdown=self.convert_md_var.get(),
                remove_links=self.remove_links_var.get(),
                preserve_structure=self.preserve_structure_var.get(),
            )
            self._set_output_text(result)
            self._refresh_counts()

            info = detect_content(source)
            parts = []
            if info["has_markdown"] and self.convert_md_var.get():
                parts.append("Markdown به HTML تبدیل شد")
            if info["has_html"]:
                parts.append("HTML پردازش شد")
            if self.remove_attrs_var.get():
                parts.append("Attributeها حذف شدند")
            if self.remove_links_var.get():
                parts.append("لینک‌ها حذف شدند")
            if not parts:
                parts.append("پردازش انجام شد")
            self._set_status("؛ ".join(parts) + ".", "success")
        except Exception as exc:
            if not auto:
                messagebox.showerror("خطا در پردازش", f"پردازش متن انجام نشد:\n{exc}")
            self._set_status(f"خطا در پردازش: {exc}", "error")
        finally:
            self._set_busy(False)

    def copy_output(self):
        text = self.output_textbox.get("1.0", "end-1c")
        if not text:
            self._set_status("خروجی خالی است. چیزی برای کپی وجود ندارد.", "warning")
            return
        self.clipboard_clear()
        self.clipboard_append(text)
        self.update()
        self._set_status("خروجی با موفقیت در کلیپ‌بورد کپی شد.", "success")

    def save_output(self):
        text = self.output_textbox.get("1.0", "end-1c")
        if not text:
            self._set_status("خروجی خالی است. ابتدا پردازش کنید.", "warning")
            return
        path = filedialog.asksaveasfilename(
            title="ذخیره خروجی",
            defaultextension=".html",
            filetypes=[("HTML file", "*.html"), ("Text file", "*.txt"), ("All files", "*.*")],
            initialfile="cleaned-output.html",
        )
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
            self._set_status(f"فایل ذخیره شد: {os.path.basename(path)}", "success")
        except Exception as exc:
            messagebox.showerror("خطا در ذخیره", f"ذخیره فایل انجام نشد:\n{exc}")
            self._set_status("خطا در ذخیره فایل.", "error")

    def clear_input(self):
        self.input_textbox.delete("1.0", "end")
        self._refresh_counts()
        self._focus_input()
        self._set_status("ورودی پاک شد.", "info")

    def clear_output(self):
        self.output_textbox.delete("1.0", "end")
        self._refresh_counts()
        self._set_status("خروجی پاک شد.", "info")

    def _set_busy(self, busy: bool):
        self._busy = busy
        state = "disabled" if busy else "normal"
        try:
            self.process_btn.configure(state=state, text="در حال پردازش..." if busy else "پردازش (Ctrl+Enter)")
            self.copy_btn.configure(state=state)
            self.save_btn.configure(state=state)
        except Exception:
            pass
        if busy:
            self._set_status("در حال پردازش متن...", "busy")
            self.update_idletasks()


def kind_to_fa(kind: str) -> str:
    return {
        "info": "آماده",
        "success": "انجام شد",
        "warning": "توجه",
        "error": "خطا",
        "busy": "در حال پردازش",
    }.get(kind, "وضعیت")


def main():
    app = HTMLCleanerApp()
    app.mainloop()


if __name__ == "__main__":
    main()
