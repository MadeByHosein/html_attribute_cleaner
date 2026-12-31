import tkinter as tk
from tkinter import ttk, messagebox
from html.parser import HTMLParser
import re
import markdown

# Only enter HTML-cleaning mode when actual HTML tags are present.
# Markdown headings (##), bold (**text**), lists (- item) and tables (|...|)
# are not HTML tags and must remain exactly as they are.
HTML_TAG_RE = re.compile(r"</?[A-Za-z][A-Za-z0-9:_-]*(?:\s[^<>]*|/?)>")

class AttributeStripper(HTMLParser):
    """Remove attributes only; preserve tags, text, comments and order."""
    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.parts = []

    def handle_starttag(self, tag, attrs):
        raw = self.get_starttag_text() or ""
        match = re.match(r"<\s*([^\s/>]+)", raw)
        name = match.group(1) if match else tag
        self_closing = raw.rstrip().endswith("/>")
        self.parts.append(f"<{name}{' /' if self_closing else ''}>")

    def handle_startendtag(self, tag, attrs):
        raw = self.get_starttag_text() or ""
        match = re.match(r"<\s*([^\s/>]+)", raw)
        name = match.group(1) if match else tag
        self.parts.append(f"<{name}/>")

    def handle_endtag(self, tag):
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


def clean_html(source: str) -> str:
    if not source:
        return ""

    # Convert Markdown to HTML first. This also supports Markdown tables,
    # fenced code blocks, headings, bold text and lists.
    html = markdown.markdown(
        source,
        extensions=["tables", "fenced_code", "sane_lists"]
    )

    # Then remove attributes only, keeping all HTML tags and their content.
    parser = AttributeStripper()
    parser.feed(html)
    parser.close()
    return parser.result()


class HTMLCleanerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("پاک‌کننده پراپرتی‌های HTML")
        self.root.geometry("1120x780")
        self.root.minsize(820, 580)
        self.root.configure(bg="#101827")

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
        header.pack(fill="x", padx=22, pady=(18, 8))
        tk.Label(header, text="پاک‌کننده پراپرتی‌های HTML", bg=self.bg, fg=self.text,
                 font=("Segoe UI", 20, "bold"), anchor="e").pack(fill="x")
        tk.Label(header, text="فقط ویژگی‌های داخل تگ HTML حذف می‌شوند؛ Markdown و متن عادی دست‌نخورده می‌مانند.",
                 bg=self.bg, fg=self.muted, font=("Segoe UI", 10), anchor="e").pack(fill="x", pady=(4, 0))

        controls = tk.Frame(root, bg=self.bg)
        controls.pack(fill="x", padx=22, pady=10)
        ttk.Button(controls, text="Paste از کلیپ‌بورد", command=self.paste_input).pack(side="right", padx=(6, 0))
        ttk.Button(controls, text="پاک‌سازی  (Ctrl + Enter)", style="Accent.TButton",
                   command=self.clean).pack(side="right", padx=6)
        ttk.Button(controls, text="کپی خروجی", style="Green.TButton",
                   command=self.copy_output).pack(side="right", padx=6)
        ttk.Button(controls, text="پاک کردن همه", command=self.clear).pack(side="left")

        body = tk.Frame(root, bg=self.bg)
        body.pack(fill="both", expand=True, padx=22, pady=(4, 8))
        body.columnconfigure((0, 1), weight=1)
        body.rowconfigure(1, weight=1)
        tk.Label(body, text="متن ورودی", bg=self.bg, fg=self.text, font=("Segoe UI", 11, "bold"),
                 anchor="e").grid(row=0, column=0, sticky="ew", padx=(0, 8), pady=(0, 7))
        tk.Label(body, text="خروجی", bg=self.bg, fg=self.text, font=("Segoe UI", 11, "bold"),
                 anchor="e").grid(row=0, column=1, sticky="ew", padx=(8, 0), pady=(0, 7))
        self.input_text = self.make_text(body, 0)
        self.output_text = self.make_text(body, 1)

        footer = tk.Frame(root, bg=self.bg)
        footer.pack(fill="x", padx=22, pady=(4, 16))
        self.status = tk.Label(footer, text="آماده", bg=self.bg, fg=self.muted,
                               font=("Segoe UI", 9), anchor="e")
        self.status.pack(fill="x")
        self.counts = tk.Label(footer, text="", bg=self.bg, fg=self.muted,
                               font=("Segoe UI", 9), anchor="e")
        self.counts.pack(fill="x", pady=(4, 0))
        self.root.bind("<Control-Return>", lambda e: self.clean())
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

    def paste_input(self):
        try:
            value = self.root.clipboard_get()
        except tk.TclError:
            self.status.config(text="کلیپ‌بورد خالی است یا متن قابل خواندن نیست.")
            return
        self.input_text.delete("1.0", "end")
        self.input_text.insert("1.0", value)
        self.clean()

    def clean(self):
        source = self.input_text.get("1.0", "end-1c")
        if not source:
            messagebox.showinfo("متن ورودی", "ابتدا متن را وارد یا Paste کنید.")
            return
        try:
            result = clean_html(source)
            self.output_text.delete("1.0", "end")
            self.output_text.insert("1.0", result)
            msg = "Markdown به HTML تبدیل شد و Attributeها حذف شدند؛ تگ‌ها حفظ شدند."
            self.status.config(text=msg)
            self.update_counts()
        except Exception as exc:
            messagebox.showerror("خطا", f"پاک‌سازی انجام نشد:\n{exc}")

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
