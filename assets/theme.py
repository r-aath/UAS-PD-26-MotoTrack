import customtkinter as _ctk
from tkinter import ttk as _ttk
from PIL import Image
from pathlib import Path

def apply_theme():
    _ctk.set_appearance_mode("light")  

# ── Warna ────────────────────────────────────────────────────────────
BG, CARD = "#EDEEF0", "#FFFFFF"
TEXT, MUTE = "#1A1A1A", "#6F737A"          # MUTE digelapkan biar terbaca di card putih
LINE, BORDER = "#E4E5E8", "#D3D5D9"        # LINE: pemisah, BORDER: garis tombol outline

ACC, ACC_H, ACC_P, ACC_DARK = "#D9482B", "#C23E23", "#A83319", "#A83A22"
ACC_SOFT = "#FBE4DE"                       # baris terpilih di tabel

# danger = outline merah (bukan solid), supaya beda jelas dari primary oranye
DANGER, DANGER_H, DANGER_BG = "#C2303A", "#FDECEC", "#FDECEC"
DANGER_BORDER = "#E9A0A5"

TINT, TINT_H, TINT_BORDER = "#FBE9E3", "#F6D8CE", "#F0C4B5"

OK, OFF = "#2E9E6B", "#C5C8CD"             # OFF digelapkan: knob putih tidak lagi menyatu

# warna teks status (tabel) dan badge (fg, bg)
STATUS = {
    "Dikerjakan": "#B8650A",
    "Terdaftar":  "#3F72A8",
    "Selesai":    "#1F8A58",
    "Diambil":    "#1F8A58",
    "Dibatalkan": MUTE,
}

# Dark, high-contrast variant for the public waiting-room display.
PUBLIC_BG, PUBLIC_CARD = "#111111", "#1A1A1A"
PUBLIC_TEXT, PUBLIC_MUTED = "#FFFFFF", "#A5A5A5"
PUBLIC_OK, PUBLIC_WARN, PUBLIC_CLOSED = "#4ADE80", "#FACC15", "#A41A08"

# ── Font: ukuran dalam pt ────────────────────────────────────────────
FAMILY = "Segoe UI"
TICKET = "Consolas"
FONTS = {
    "button":    (11, "normal"),
    "button_sm": (10, "normal"),
    "kpi":       (20, "bold"),
    "panel":     (13, "bold"),
    "th":        (12, "normal"),
    "td":        (16, "normal"),
    "td_kode":   (12, "bold"),
    "badge":     (10, "bold"),
    "bay_kode":  (42, "bold"),
    "bay_idle":  (26, "normal"),
    "bay_info":  (10, "normal"),
    "time":      (8, "normal"),
    "log":       (10, "normal"),
    "ticket":    (10, "normal"),
    "public_title": (28, "bold"),
    "public_bay":   (32, "normal"),
    "public_number": (60, "bold"),
    "public_eta":   (14, "bold"),
    "public_queue": (22, "normal"),
}
def tkfont(name):                
    size, w = FONTS[name]
    return (FAMILY, size, w)

def cfont(name):         
    if name == "ticket":
        size, w = FONTS[name]
        return _ctk.CTkFont(family=TICKET, size=round(size*4/3), weight=w)
    size, w = FONTS[name]
    return _ctk.CTkFont(family=FAMILY, size=round(size*4/3), weight=w)


# ── Tombol ctk ───────────────────────────────────────────────────────
RADIUS_CARD, RADIUS_BTN = 18, 10
BTN_H, ROW_H, PAD = 40, 40, 16

_base = dict(corner_radius=RADIUS_BTN, height=BTN_H, border_width=0)

BTN = {
    "primary": dict(_base, fg_color=ACC, hover_color=ACC_H, text_color="#FFFFFF"),
    "outline": dict(_base, fg_color=CARD, hover_color="#F3F4F5",
                    border_width=1, border_color=BORDER, text_color=TEXT),
    "danger":  dict(_base, fg_color=CARD, hover_color=DANGER_BG,
                    border_width=1, border_color=DANGER_BORDER, text_color=DANGER),
    "tint":    dict(_base, fg_color=TINT, hover_color=TINT_H,
                    border_width=1, border_color=TINT_BORDER, text_color=ACC_DARK),
}
SMALL = dict(height=32, corner_radius=8)    

SWITCH = dict(switch_width=46, switch_height=26, border_width=3,
              progress_color=OK, fg_color=OFF,
              button_color=LINE, button_hover_color=LINE,
              onvalue=True, offvalue=False)

BTN_OFF = dict(fg_color="#ECEDEF", hover_color="#ECEDEF",
               border_color="#ECEDEF", text_color_disabled="#A9ACB1")

ENTRY = dict(corner_radius=8, border_width=1, border_color=BORDER,
             fg_color=CARD, text_color=TEXT)
COMBO = dict(corner_radius=8, border_width=1, border_color=BORDER,
             fg_color=CARD, text_color=TEXT, button_color=ACC,
             button_hover_color=ACC_H, dropdown_fg_color=CARD,
             dropdown_hover_color=ACC_SOFT, dropdown_text_color=TEXT)
CHECKBOX = dict(corner_radius=6, border_width=2, fg_color=ACC,
                hover_color=ACC_H, border_color=BORDER,
                checkmark_color=CARD, text_color=TEXT)
TEXTBOX = dict(corner_radius=12, border_width=1, border_color=BORDER,
               fg_color=CARD, text_color=TEXT)

def set_btn_enabled(btn, kind, enabled):
    """Aktif/nonaktifkan tombol sekaligus ganti tampilannya."""
    if enabled:
        s = BTN[kind]
        btn.configure(state="normal", fg_color=s["fg_color"], hover_color=s["hover_color"],
                      border_color=s.get("border_color", s["fg_color"]),
                      text_color=s["text_color"])
    else:
        btn.configure(state="disabled", **BTN_OFF)

# ── ttk (Treeview) ───────────────────────────────────────────────────
def setup_ttk(root):
    st = _ttk.Style(root)
    st.theme_use("clam")                  
    st.configure("Treeview", font=tkfont("td"), rowheight=ROW_H,
                 background=CARD, fieldbackground=CARD, foreground=TEXT, borderwidth=0)
    st.configure("Treeview.Heading", font=tkfont("th"), background=CARD,
                 foreground=MUTE, relief="flat", borderwidth=0, padding=(8, 8))
    st.map("Treeview", background=[("selected", ACC_SOFT)],
           foreground=[("selected", TEXT)])
    st.map("Treeview.Heading", background=[("active", CARD)],
           foreground=[("active", TEXT)])
    st.layout("Treeview", [("Treeview.treearea", {"sticky": "nswe"})])
    return st


def style_tree(tree):
    """Warna teks per status. Saat insert: tags=(status,)"""
    for status, fg in STATUS.items():
        tree.tag_configure(status, foreground=fg)

# ── logo (CTkImage) ───────────────────────────────────────────────────
BASE = Path(__file__).resolve().parents[1]
ASSETS = BASE / "assets"
ICON_ICO = ASSETS / "MotoTrack_Icon.ico"

def load_logo(name="MotoTrack.png", height=32):
    path = ASSETS / name
    if not path.exists():
        return None
    img = Image.open(path)
    w, h = img.size
    return _ctk.CTkImage(light_image=img, dark_image=img,
                        size=(round(w * height / h), height))

def set_window_icon(win, delay=300):
    if not ICON_ICO.exists():
        return
    def apply():
        try:
            if win.winfo_exists():
                win.iconbitmap(str(ICON_ICO))
        except Exception:
            pass          
    win.after(delay, apply)