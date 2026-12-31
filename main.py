import tkinter as tk
from tkinter import ttk, messagebox
from html.parser import HTMLParser
import re
import markdown

# Detect actual HTML tags (so we can clean attributes without mangling plain text).
HTML_TAG_RE = re.compile(r"</?[A-Za-z][A-Za-z0-9:_-]*(?:\s[^<>]*|/?)>")

# Detect common Markdown markers (headings, lists, tables, fenced code, inline styles/links).
MD_MARKER_RE = re.compile(
    r"(?m)(^\s{0,3}#{1,6}\s|^\s*[-*+]\s+|^\s*\d+\.\s+|^\s*>\s+|^\s*```|^\s*~~~|^\s*\|.+\|\s*$|"
    r"\*\*[^*\n]+\*\*|__[^_\n]+__|~~[^~\n]+~~|!\[[^\]]*\]\([^)]+\)|\[[^\]]+\]\([^)]+\))"
)

class AttributeStripper(HTMLParser):
    """Remove attributes only; preserve tags, text, comments and order."""
    def __init__(self, remove_links=False):
        super().__init__(convert_charrefs=False)
        self.parts = []
        self.remove_links = remove_links
        self._a_depth = 0

    def _is_link(self, tag):
        return tag.lower() == "a"

    def handle_starttag(self, tag, attrs):
        if self.remove_links and self._is_link(tag):
            self._a_depth += 1
            return
        raw = self.get_starttag_text() or ""
        match = re.match(r"<\s*([^\s/>]+)", raw)
        name = match.group(1) if match else tag
        self_closing = raw.rstrip().endswith("/>")
        self.parts.append(f"<{name}{' /' if self_closing else ''}>")

    def handle_startendtag(self, tag, attrs):
        if self.remove_links and self._is_link(tag):
            return
        raw = self.get_starttag_text() or ""
        match = re.match(r"<\s*([^\s/>]+)", raw)
        name = match.group(1) if match else tag
        self.parts.append(f"<{name}/>")

    def handle_endtag(self, tag):
        if self.remove_links and self._is_link(tag) and self._a_depth > 0:
            self._a_depth -= 1
            return
        self.parts.append(f"</{tag}>")

    def handle_data(self, data):
        self.parts.append(data)

    def handle_entityref(self, name):
        self.parts.append(f"&{name};")

    def handle_charref(self, name):
        self.parts.append(f"&#{name};")

    def handle_comment(self, data):
        self.parts.append(f"<!--{data}-->")

    def handle_decl(self, decl):
        self.parts.append(f"<!{decl}>")

    def handle_pi(self, data):
        self.parts.append(f"<?{data}>")

    def unknown_decl(self, data):
        self.parts.append(f"<![{data}]>")

    def result(self):
        return "".join(self.parts)


def strip_html_attributes(source: str, remove_links: bool = False) -> str:
    """Remove attributes from HTML tags, keeping tags and content intact."""
    parser = AttributeStripper(remove_links=remove_links)
    parser.feed(source)
    parser.close()
    return parser.result()


def clean_html(source: str, remove_links: bool = False) -> str:
    if not source:
        return ""

    has_html = bool(HTML_TAG_RE.search(source))
    has_md = bool(MD_MARKER_RE.search(source))

    # Markdown (or mixed Markdown+HTML): convert Markdown to HTML first so
    # headings/tables/lists become real HTML tags, then strip attributes.
    if has_md:
        html = markdown.markdown(
            source,
            extensions=["tables", "fenced_code", "sane_lists"]
        )
        return strip_html_attributes(html, remove_links=remove_links)

    # Pure HTML: strip attributes only, keep structure exactly as-is.
    if has_html:
        return strip_html_attributes(source, remove_links=remove_links)

    # Plain text: leave untouched.
    return source


class HTMLCleanerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("پاک‌کننده پراپرتی‌های HTML")
        self.root.geometry("1120x780")
        self.root.minsize(820, 580)
        self.root.configure(bg="#101827")
        self._handling_paste = False

        self.bg, self.panel = "#101827", "#182438"
        self.text, self.muted = "#e8eef7", "#9fb0c7"
        self.accent, self.green = "#38bdf8", "#22c55e"

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TButton", font=("Segoe UI", 10), padding=8)
        style.configure("Accent.TButton", background=self.accent, foreground="#071522")
        style.map("Accent.TButton", background=[("active", "#7dd3fc")])
        style.configure("Green.TButton", background=self.green, foreground="#06210f")
        style.map("Green.TButton", background=[("active", "#86efac")])

        header = tk.Frame(root, bg=self.bg)
        header.pack(fill="x", padx=22, pady=(18, 10))
        tk.Label(header, text="پاک‌کننده کد HTML", bg=self.bg, fg=self.text,
                 font=("Segoe UI", 22, "bold"), anchor="e").pack(fill="x")
        tk.Label(
            header,
            text="کد/متن خود را با Ctrl+V پیست کنید. Attributeهای تگ‌ها حذف می‌شوند و ساختار (H1..H6، جدول، لیست و ...) باقی می‌ماند.",
            bg=self.bg, fg=self.muted, font=("Segoe UI", 10), anchor="e", justify="right"
        ).pack(fill="x", pady=(6, 0))

        controls = tk.Frame(root, bg=self.bg)
        controls.pack(fill="x", padx=22, pady=(4, 10))
        ttk.Button(controls, text="پاک کردن لینک‌ها", style="Accent.TButton",
                   command=self.clean_remove_links).pack(side="right", padx=(6, 0))
        ttk.Button(controls, text="کپی خروجی", style="Green.TButton",
                   command=self.copy_output).pack(side="right", padx=6)
        ttk.Button(controls, text="پاک کردن همه", command=self.clear).pack(side="left")

        body = tk.Frame(root, bg=self.bg)
        body.pack(fill="both", expand=True, padx=22, pady=(4, 8))
        body.columnconfigure((0, 1), weight=1)
        body.rowconfigure(1, weight=1)
        # Input on the RIGHT, Output on the LEFT (Persian/RTL layout)
        tk.Label(body, text="متن ورودی (راست)", bg=self.bg, fg=self.text, font=("Segoe UI", 11, "bold"),
                 anchor="e").grid(row=0, column=1, sticky="ew", padx=(8, 0), pady=(0, 7))
        tk.Label(body, text="خروجی (چپ)", bg=self.bg, fg=self.text, font=("Segoe UI", 11, "bold"),
                 anchor="e").grid(row=0, column=0, sticky="ew", padx=(0, 8), pady=(0, 7))
        self.output_text = self.make_text(body, 0)
        self.input_text = self.make_text(body, 1)

        footer = tk.Frame(root, bg=self.bg)
        footer.pack(fill="x", padx=22, pady=(4, 16))
        self.status = tk.Label(footer, text="آماده — می‌توانید مستقیم Ctrl+V کنید", bg=self.bg, fg=self.muted,
                               font=("Segoe UI", 9), anchor="e")
        self.status.pack(fill="x")
        self.counts = tk.Label(footer, text="", bg=self.bg, fg=self.muted,
                               font=("Segoe UI", 9), anchor="e")
        self.counts.pack(fill="x", pady=(4, 0))

        # Keyboard shortcuts: paste/copy
        self.root.bind("<Control-v>", self._on_paste_shortcut)
        self.root.bind("<Control-V>", self._on_paste_shortcut)
        self.root.bind("<Control-Return>", lambda e: self.clean_remove_links())
        # When user pastes directly into the input box via normal OS paste, auto-clean after paste is applied.
        self.input_text.bind("<<Paste>>", self._on_input_paste_event)

        self.update_counts()

    def make_text(self, parent, col):
        frame = tk.Frame(parent, bg=self.panel, highlightthickness=1, highlightbackground="#30445f")
        frame.grid(row=1, column=col, sticky="nsew", padx=(0, 8) if col == 0 else (8, 0))
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)
        box = tk.Text(frame, wrap="none", undo=True, bg=self.panel, fg=self.text,
                      insertbackground=self.text, selectbackground="#285b80",
                      relief="flat", borderwidth=0, padx=12, pady=12, font=("Consolas", 10))
        ys = ttk.Scrollbar(frame, orient="vertical", command=box.yview)
        xs = ttk.Scrollbar(frame, orient="horizontal", command=box.xview)
        box.configure(yscrollcommand=ys.set, xscrollcommand=xs.set)
        box.grid(row=0, column=0, sticky="nsew")
        ys.grid(row=0, column=1, sticky="ns")
        xs.grid(row=1, column=0, sticky="ew")
        return box

    def _get_clipboard_text(self):
        """Prefer HTML clipboard content when available (so headings/tables copied from web/WordPress are preserved)."""
        # Try HTML formats first (Windows provides 'HTML Format'; some Tk builds expose 'text/html').
        for fmt in ("text/html", "HTML Format"):
            try:
                html = self.root.clipboard_get(type=fmt)
            except Exception:
                continue
            if not html:
                continue
            # Windows CF_HTML often includes a header like "Version:0.9..." and markers.
            # Extract the fragment if markers exist, otherwise use as-is.
            if "StartFragment:" in html and "EndFragment:" in html:
                try:
                    start = html.index("<!--StartFragment-->") + len("<!--StartFragment-->")
                    end = html.index("<!--EndFragment-->")
                    frag = html[start:end]
                    if frag.strip():
                        return frag
                except Exception:
                    pass
            # Fallback: strip CF_HTML header (lines before first '<')
            if html.lstrip().startswith("Version:"):
                idx = html.find("<")
                if idx != -1:
                    html = html[idx:]
            if HTML_TAG_RE.search(html):
                return html

        # Fall back to plain text.
        return self.root.clipboard_get()

    def _on_paste_shortcut(self, event=None):
        """Allow Ctrl+V anywhere: paste into input and auto-clean."""
        # Always handle paste ourselves so Ctrl+V works consistently across the app.
        if self._handling_paste:
            return "break"
        self._handling_paste = True
        try:
            replace_all = self.root.focus_get() != self.input_text
            self._paste_into_input(prefer_html=True, replace_all=replace_all)
        finally:
            self._handling_paste = False
        return "break"

    def _on_input_paste_event(self, event=None):
        # Let the Ctrl+V binding handle it consistently; block default to avoid double paste.
        return "break"

    def _paste_into_input(self, prefer_html=True, replace_all=True):
        try:
            value = self._get_clipboard_text() if prefer_html else self.root.clipboard_get()
        except tk.TclError:
            self.status.config(text="کلیپ‌بورد خالی است یا متن قابل خواندن نیست.")
            return
        # Make paste feel reliable: focus input, then insert.
        self.input_text.focus_set()
        if replace_all:
            self.input_text.delete("1.0", "end")
            self.input_text.insert("1.0", value)
            self.input_text.mark_set("insert", "end")
        else:
            # Replace selection (if any) or insert at cursor.
            try:
                self.input_text.delete("sel.first", "sel.last")
            except tk.TclError:
                pass
            self.input_text.insert("insert", value)
        self.clean()

    def paste_input(self):
        # Manual button: replace input with clipboard content (prefer HTML) and clean.
        try:
            value = self._get_clipboard_text()
        except tk.TclError:
            self.status.config(text="کلیپ‌بورد خالی است یا متن قابل خواندن نیست.")
            return
        self.input_text.delete("1.0", "end")
        self.input_text.insert("1.0", value)
        self.clean()

    def clean(self, remove_links=False):
        source = self.input_text.get("1.0", "end-1c")
        if not source:
            self.status.config(text="ورودی خالی است.")
            self.output_text.delete("1.0", "end")
            self.update_counts()
            return
        try:
            has_html = bool(HTML_TAG_RE.search(source))
            has_md = bool(MD_MARKER_RE.search(source))
            result = clean_html(source, remove_links=remove_links)
            self.output_text.delete("1.0", "end")
            self.output_text.insert("1.0", result)

            if has_md:
                msg = "Markdown تشخیص داده شد و به HTML تبدیل شد؛ Attributeها حذف شدند (H1..H6/جدول/لیست حفظ شدند)."
            elif has_html:
                msg = "تگ‌های HTML تشخیص داده شدند؛ Attributeها حذف شدند و ساختار تگ‌ها حفظ شد."
            else:
                msg = "تگ HTML/Markdown پیدا نشد؛ متن بدون تغییر باقی ماند."

            if remove_links:
                msg += " لینک‌ها حذف شدند."
            self.status.config(text=msg)
            self.update_counts()
        except Exception as exc:
            messagebox.showerror("خطا", f"پردازش انجام نشد:\n{exc}")

    def clean_remove_links(self):
        self.clean(remove_links=True)

    def copy_output(self):
        result = self.output_text.get("1.0", "end-1c")
        if not result:
            self.status.config(text="خروجی خالی است.")
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(result)
        self.root.update()
        self.status.config(text="خروجی کپی شد.")

    def clear(self):
        self.input_text.delete("1.0", "end")
        self.output_text.delete("1.0", "end")
        self.status.config(text="محتوا پاک شد.")
        self.update_counts()

    def update_counts(self):
        a = self.input_text.get("1.0", "end-1c")
        b = self.output_text.get("1.0", "end-1c")
        self.counts.config(text=f"ورودی: {len(a):,} کاراکتر  |  خروجی: {len(b):,} کاراکتر")


if __name__ == "__main__":
    root = tk.Tk()
    HTMLCleanerApp(root)
    root.mainloop()
