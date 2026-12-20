from src.config import APP_NAME, APP_VERSION, DISCLAIMER
from src.fertilizer_info import REFERENCES
from .styles import COLORS, FONTS
from .widgets import BasePage, Card, WrapLabel, heading


class AboutPage(BasePage):
    title = "About"
    subtitle = f"{APP_NAME} - version {APP_VERSION}"
    needs_model = False

    def build(self):
        card = Card(self.body)
        card.grid(row=0, column=0, sticky="ew", pady=(4, 8))
        heading(card, "What this application does", COLORS["card"]).pack(anchor="w")
        WrapLabel(card, bg=COLORS["card"], text=(
            "A desktop decision-support tool that predicts a fertilizer class from soil nutrients (N, P, K), "
            "temperature, humidity, soil moisture, soil type and crop type. Seven scikit-learn classifiers are "
            "trained on a public dataset and compared; the best by cross-validated macro F1 is used. "
            "The prediction is separate from the general fertilizer reference information shown beside it.")
        ).pack(fill="x", pady=4)
        d = Card(self.body)
        d.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        heading(d, "Disclaimer", COLORS["card"]).pack(anchor="w")
        WrapLabel(d, bg=COLORS["card"], text=DISCLAIMER).pack(fill="x", pady=4)
        r = Card(self.body)
        r.grid(row=2, column=0, sticky="ew")
        heading(r, "Agricultural references", COLORS["card"]).pack(anchor="w")
        refs = "\n".join(f"  • {ref}" for ref in REFERENCES)
        WrapLabel(r, bg=COLORS["card"], text=refs).pack(fill="x", pady=4)
