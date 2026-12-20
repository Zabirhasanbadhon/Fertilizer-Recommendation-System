"""Colour palette, fonts and ttk styling (green / white / dark-green theme)."""
from tkinter import ttk

COLORS = {
    "sidebar": "#12381A", "sidebar_hover": "#1D5226", "sidebar_active": "#2E7D32",
    "sidebar_text": "#E8F5E9", "sidebar_muted": "#A5C8A8",
    "bg": "#F2F6F1", "card": "#FFFFFF", "border": "#D5E2D2",
    "primary": "#1B5E20", "primary_hover": "#2E7D32", "accent": "#66BB6A",
    "text": "#1F2D1F", "muted": "#6B7C6B",
    "danger": "#C62828", "danger_hover": "#E53935",
    "warn_bg": "#FFF4D6", "warn_text": "#7A5B00",
    "ok_bg": "#E6F4E6", "ok_text": "#1B5E20",
}

FONT = "Segoe UI"
FONTS = {
    "title": (FONT, 20, "bold"), "subtitle": (FONT, 10), "heading": (FONT, 13, "bold"),
    "body": (FONT, 10), "bold": (FONT, 10, "bold"), "muted": (FONT, 9),
    "stat": (FONT, 22, "bold"), "big": (FONT, 24, "bold"), "nav": (FONT, 11),
}


def apply_styles(root) -> None:
    c = COLORS
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except Exception:
        pass
    root.configure(bg=c["bg"])
    style.configure("TFrame", background=c["bg"])
    style.configure("TLabel", background=c["bg"], foreground=c["text"], font=FONTS["body"])
    style.configure("TEntry", padding=6, fieldbackground="white", bordercolor=c["border"])
    style.configure("TCombobox", padding=5, fieldbackground="white", bordercolor=c["border"])
    style.map("TCombobox", fieldbackground=[("readonly", "white")])

    for name, bg, hover, fg in (
        ("Accent.TButton", c["primary"], c["primary_hover"], "white"),
        ("Danger.TButton", c["danger"], c["danger_hover"], "white"),
        ("Secondary.TButton", "#E3EEE1", "#D2E4CF", c["primary"]),
    ):
        style.configure(name, background=bg, foreground=fg, font=FONTS["bold"],
                        padding=(14, 8), borderwidth=0, focusthickness=0)
        style.map(name, background=[("active", hover), ("disabled", "#B9C7B7")],
                  foreground=[("disabled", "#F2F2F2")])

    style.configure("Treeview", background="white", fieldbackground="white", rowheight=28,
                    font=FONTS["body"], bordercolor=c["border"], borderwidth=0)
    style.configure("Treeview.Heading", background=c["primary"], foreground="white",
                    font=FONTS["bold"], padding=6, relief="flat")
    style.map("Treeview.Heading", background=[("active", c["primary_hover"])])
    style.map("Treeview", background=[("selected", "#C8E6C9")], foreground=[("selected", c["text"])])
