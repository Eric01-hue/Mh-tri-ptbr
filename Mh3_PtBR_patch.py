                       
"""MhTri-Pt_BR Patch — aplicador da tradução PT-BR de Monster Hunter Tri.

Estrutura esperada ao lado do programa:
    data/
        Strap_English.tpl      (arquivo solto: aviso da alça do Wii Remote)
        00/  data00_eng.bin, data10_eng.bin, data11_eng.bin, data20_eng.bin,
             net_err_msg_eng.bin
        05/  quest00_eng.bin, quest01_eng.bin, quest03_eng.bin
    Dependencia/  (WIT)
    fundo_mh3.png
"""

import hashlib, io, math, os, random, re, shutil, subprocess, sys, tempfile, zipfile
import threading, queue, time, webbrowser
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from tkinter import font as tkfont
from PIL import Image, ImageTk

APP_TITLE = "MhTri-Pt_BR Patch"
IS_FROZEN = bool(getattr(sys, "frozen", False))
BASE_DIR = Path(sys.executable).resolve().parent if IS_FROZEN else Path(__file__).resolve().parent
RESOURCE_DIR = Path(getattr(sys, "_MEIPASS", BASE_DIR))
DEPENDENCY_DIR = BASE_DIR / "Dependencia"
BG_FILE = "fundo_mh3.png"                                                                      

                                                                                  
GROUPS = [
    ("data", "Telas do sistema", "Arquivos soltos da pasta data", "#22d3ee"),
    ("00", "Textos principais", "Itens, diálogos e rede (pasta data/00)", "#3ddc97"),
    ("05", "Missões", "Missões da aldeia, de Loc Lac e da Arena (pasta data/05)", "#b14cff"),
]
DEFAULT_NAMES = {
    "Strap_English.tpl": "Aviso da alça do Wii Remote",
    "data00_eng.bin": "Itens, armas e armaduras",
    "data10_eng.bin": "Diálogos da aldeia",
    "data11_eng.bin": "Diálogos de Loc Lac (online)",
    "data20_eng.bin": "Falas do Cha-Cha",
    "net_err_msg_eng.bin": "Erros de rede e chat de voz",
    "quest00_eng.bin": "Missões da aldeia (offline)",
    "quest01_eng.bin": "Missões de Loc Lac (online)",
    "quest03_eng.bin": "Missões da Arena",
}
                                                 
DEFAULT_CHECKED = set(DEFAULT_NAMES)
IGNORED_FILES = {"desktop.ini", "thumbs.db", ".ds_store"}

THEME = {
    "bg": "#0a0c14", "card": "#121627", "card2": "#1a2038", "field": "#0c1020",
    "border": "#2a3152", "text": "#eef1ff", "muted": "#a9b1d6", "dim": "#7a83aa",
    "off": "#2a3152", "accent": "#ff5c8a", "accent2": "#b14cff",
    "cyan": "#22d3ee", "ok": "#3ddc97", "warn": "#ffb020", "bad": "#ff5d6c",
}
PANEL = "#05070f"                                                                      
PANEL_LINE = "#4a5584"                        
FONT, MONO = "Segoe UI", "Consolas"

TUTORIAL_TEXT = """GUIA RÁPIDO
Aplicando a tradução de Monster Hunter Tri para Português Brasileiro

1. ESCOLHA A ISO
Em "ISO original", selecione a imagem do jogo que deseja traduzir.
Em "ISO de saída", escolha onde salvar a cópia traduzida.
(O sufixo "_PtBR" no nome da ISO de saída é sugerido para facilitar
a identificação)

VERSÃO RECOMENDADA
Monster Hunter Tri (Europe) (En,Fr,De,Es,It)

IMPORTANTE: IDIOMA DO JOGO
A TRADUÇÃO SÓ IRÁ APARECER SE SEU JOGO ESTIVER EM INGLÊS!

2. ESCOLHA O CONTEÚDO
SELECIONE O CONTEÚDO QUE QUER APLICAR, MANTENHA TUDO
PARA UMA TRADUÇÃO MAIS COMPLETA.

3. APLIQUE A TRADUÇÃO
Clique em "Aplicar Tradução" e aguarde o processo terminar.


LIMITAÇÕES
- TEXTOS FIXOS EM IMAGENS E CONECTADOS A SCRIPTS NÃO TIVERAM
  PRIORIDADE NA TRADUÇÃO.

TESTES
• Testado no emulador Dolphin e no projeto OceanTriRecomp.
• O funcionamento em um console Wii real não foi testado. O uso nessa
  plataforma fica por conta e risco do usuário.

VERSÃO FINAL
• Esta é a versão final da tradução. A vila de Moga foi rejogada
  inteira pra revisão, sem erro ou bug que atrapalhe o jogo.
• Não haverá correções, atualizações nem suporte. A tradução foi
  feita por fã, pra fã, e compartilhada do jeito que
  está. Boa caçada!"""

ABOUT_WIT_TEXT = """O WIT (Wiimms ISO Tools) é uma ferramenta externa utilizada pelo patch para extrair os arquivos da ISO do jogo e reconstruir a ISO traduzida.

Site oficial do programa: https://wit.wiimm.de/

O WIT é distribuído sob a licença GPL-2."""


                                                                            
                                                                     
                                                                       
                                                                      
                               
_DAT_MAGIC = b"MHTRIDAT1"
_DAT_KEY = b"Eric01-DragonC-MHTri-PtBR"

def _dat_xor(data):
    out = bytearray(len(data)); pos = 0; counter = 0
    while pos < len(data):
        block = hashlib.sha256(_DAT_KEY + counter.to_bytes(4, "little")).digest()
        for b in block:
            if pos >= len(data): break
            out[pos] = data[pos] ^ b; pos += 1
        counter += 1
    return bytes(out)

_DAT_CACHE = None
def unpack_data_dat():
    """Procura data.dat ao lado do programa ou dentro do exe e extrai
    pra uma pasta temporária. Retorna a pasta data/ extraída ou None."""
    global _DAT_CACHE
    if _DAT_CACHE is not None:
        return _DAT_CACHE
    for base in (BASE_DIR, RESOURCE_DIR):
        dat = base / "data.dat"
        if dat.is_file():
            try:
                raw = dat.read_bytes()
                assert raw[:len(_DAT_MAGIC)] == _DAT_MAGIC
                blob = _dat_xor(raw[len(_DAT_MAGIC):])
                tmp = Path(tempfile.mkdtemp(prefix="mhtri_ptbr_"))
                with zipfile.ZipFile(io.BytesIO(blob)) as z:
                    z.extractall(tmp)
                _DAT_CACHE = tmp / "data"
                return _DAT_CACHE
            except Exception:
                return None
    return None

                                                                              
       
                                                                              

def scan_folder(folder):
    if not folder or not folder.is_dir(): return []
    return sorted([p.name for p in folder.iterdir() if p.is_file()
                   and not p.name.startswith(".")
                   and p.name.casefold() not in IGNORED_FILES], key=str.casefold)

def ensure_dependency_folder():
    try:
        DEPENDENCY_DIR.mkdir(parents=True, exist_ok=True)
        return True
    except Exception as exc:
        messagebox.showerror("Erro", f"Não foi possível criar a pasta Dependencia.\n\n{exc}")
        return False

def wit_missing_message(folder_missing=False):
    if folder_missing:
        return ("Pasta Dependencia não encontrada. Se você apagou, baixe o WIT "
                "no site: https://wit.wiimm.de/ e coloque os arquivos na pasta Dependencia.")
    return ("WIT não encontrado. Se você apagou, baixe o WIT no site: "
            "https://wit.wiimm.de/ e coloque os arquivos na pasta Dependencia.")

def open_folder(path):
    folder = str(Path(path).parent)
    try:
        if sys.platform.startswith("win"): os.startfile(folder)
        elif sys.platform == "darwin": subprocess.Popen(["open", folder])
        else: subprocess.Popen(["xdg-open", folder])
    except Exception:
        pass


def open_dependency_folder():
    try:
        DEPENDENCY_DIR.mkdir(parents=True, exist_ok=True)
        if sys.platform.startswith("win"): os.startfile(str(DEPENDENCY_DIR))
        elif sys.platform == "darwin": subprocess.Popen(["open", str(DEPENDENCY_DIR)])
        else: subprocess.Popen(["xdg-open", str(DEPENDENCY_DIR)])
    except Exception:
        pass


FIRE = ["#ff7a18", "#ff3d71", "#b14cff", "#22d3ee"]
                                                                                       
SPARK_HEAD, SPARK_MID, SPARK_TAIL = "#7d9be8", "#3354b0", "#1c2f7d"

def mix(c1, c2, t):
    t = max(0.0, min(1.0, t))
    a = tuple(int(c1.lstrip("#")[i:i+2], 16) for i in (0, 2, 4))
    b = tuple(int(c2.lstrip("#")[i:i+2], 16) for i in (0, 2, 4))
    return "#%02x%02x%02x" % tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

def palette_at(pos):
    pos = pos % 1.0
    n = len(FIRE)
    x = pos * n
    i = int(x) % n
    f = x - int(x)
    return mix(FIRE[i], FIRE[(i + 1) % n], f)

def rr(x1, y1, x2, y2, r):
    r = max(0, min(r, (x2 - x1) / 2.0, (y2 - y1) / 2.0))
    return [x1+r, y1, x1+r, y1, x2-r, y1, x2-r, y1, x2, y1, x2, y1+r, x2, y1+r,
            x2, y2-r, x2, y2-r, x2, y2, x2-r, y2, x2-r, y2, x1+r, y2, x1+r, y2,
            x1, y2, x1, y2-r, x1, y2-r, x1, y1+r, x1, y1+r, x1, y1]


def find_background():
    for base in (RESOURCE_DIR, BASE_DIR, RESOURCE_DIR / "files", BASE_DIR / "files"):
        p = base / BG_FILE
        if p.is_file():
            return p
    return None


def load_background():
    """Carrega a imagem de fundo como imagem PIL para permitir escala livre."""
    p = find_background()
    if not p:
        return None
    try:
        with Image.open(p) as image:
            return image.convert("RGB")
    except (OSError, ValueError):
        return None


def resize_background(img, w, h):
    """Redimensiona a imagem para preencher exatamente a área disponível."""
    w, h = max(1, int(w)), max(1, int(h))
    resampling = getattr(Image, "Resampling", Image).LANCZOS
    return ImageTk.PhotoImage(img.resize((w, h), resampling))


                                                                              
                                                                    
                                                                              

class Sparks:
    """Faíscas subindo. Poucos itens e um único relógio: bem leve."""
    N = 26

    def __init__(self, cv):
        self.cv, self.w, self.h = cv, 800, 600
        self.items = []
        self.frame = 0
        for _ in range(self.N):
            self.items.append({
                "id": cv.create_oval(0, 0, 1, 1, width=0, fill=SPARK_HEAD, tags=("spark",)),
                "x": random.uniform(0, 800), "y": random.uniform(0, 600),
                "v": random.uniform(28, 78), "ph": random.uniform(0, 6.28),
                "s": random.uniform(1.3, 3.2),
            })

    def resize(self, w, h):
        self.w, self.h = w, h

    def show(self, visible):
        self.cv.itemconfigure("spark", state="normal" if visible else "hidden")

    def step(self, t, dt):
        h, cv = self.h, self.cv
        self.frame += 1
        recolor = (self.frame % 3 == 0)
        for it in self.items:
            it["y"] -= it["v"] * dt
            it["x"] += math.sin(t * 1.6 + it["ph"]) * 12 * dt
            if it["y"] < -8:
                it["y"] = h + random.uniform(0, 30)
                it["x"] = random.uniform(0, self.w)
            frac = max(0.0, min(1.0, (h - it["y"]) / float(max(1, h))))
            s = it["s"] * (1.0 - 0.55 * frac)
            cv.coords(it["id"], it["x"] - s, it["y"] - s, it["x"] + s, it["y"] + s)
            if recolor:
                col = mix(mix(SPARK_HEAD, SPARK_MID, min(1.0, frac * 2)),
                          SPARK_TAIL, max(0.0, frac * 2 - 1))
                cv.itemconfigure(it["id"], fill=col)


class CButton:
    """Botão desenhado no canvas (arredondado, com hover e clique)."""

    def __init__(self, cv, text, command, primary=False, font=(FONT, 9, "bold")):
        self.cv, self.command, self.primary = cv, command, primary
        self.text, self.enabled, self.hover, self.pressed = text, True, False, False
        self.x = self.y = 0
        self.w, self.h = 100, 30
        self.tag = "btn%d" % id(self)
        self.poly = cv.create_polygon(rr(0, 0, 10, 10, 4), smooth=True, width=1, tags=(self.tag,))
        self.label = cv.create_text(0, 0, text=text, font=font, tags=(self.tag,))
        cv.tag_bind(self.tag, "<Enter>", self._enter)
        cv.tag_bind(self.tag, "<Leave>", self._leave)
        cv.tag_bind(self.tag, "<ButtonPress-1>", self._press)
        cv.tag_bind(self.tag, "<ButtonRelease-1>", self._release)
        self.paint()

    def place(self, x, y, w, h):
        self.x, self.y, self.w, self.h = x, y, w, h
        self.cv.coords(self.poly, *rr(x, y + (1 if self.pressed else 0), x + w,
                                      y + h + (1 if self.pressed else 0), 9))
        self.cv.coords(self.label, x + w / 2.0, y + h / 2.0 + (1 if self.pressed else 0))

    def set_text(self, text):
        self.text = text
        self.cv.itemconfigure(self.label, text=text)

    def set_enabled(self, enabled):
        self.enabled = bool(enabled)
        if not self.enabled:
            self.hover = self.pressed = False
        self.paint()

    def set_visible(self, visible):
        self.cv.itemconfigure(self.tag, state="normal" if visible else "hidden")

    def paint(self):
        if not self.enabled:
            fill, line, txt = "#151a2e", "#2a3152", THEME["dim"]
        elif self.primary:
            fill = THEME["accent"] if not self.hover else "#ff7aa2"
            line, txt = "#ffd0de", "#ffffff"
        else:
            fill = "#1d2545" if not self.hover else "#2e3a6b"
            line = PANEL_LINE if not self.hover else "#9fb0ff"
            txt = THEME["text"]
        self.cv.itemconfigure(self.poly, fill=fill, outline=line)
        self.cv.itemconfigure(self.label, fill=txt)
        self.place(self.x, self.y, self.w, self.h)

    def _enter(self, _e):
        if self.enabled:
            self.hover = True
            self.cv.configure(cursor="hand2")
            self.paint()

    def _leave(self, _e):
        self.hover = self.pressed = False
        self.cv.configure(cursor="")
        self.paint()

    def _press(self, _e):
        if self.enabled:
            self.pressed = True
            self.paint()

    def _release(self, _e):
        was = self.pressed
        self.pressed = False
        self.paint()
        if was and self.enabled and self.hover and self.command:
            self.command()


class Stepper:
    """Os 4 passos do patch; só muda quando o estado muda."""
    STEPS = ["Extrair", "Textos principais", "Missões e telas", "Reconstruir"]

    def __init__(self, app):
        self.app = app
        self.states = ["pending"] * 4

    def _refresh(self):
        self.app._render_stepper()

    def reset(self):
        self.states = ["pending"] * 4; self._refresh()

    def activate(self, index):
        self.states = ["done" if i < index else ("active" if i == index else "pending")
                       for i in range(4)]
        self._refresh()

    def finish(self):
        self.states = ["done"] * 4; self._refresh()

    def fail(self):
        self.states = ["error" if s == "active" else s for s in self.states]; self._refresh()


class SuccessDialog(tk.Toplevel):
    W, H = 520, 330
    N_CONFETTI = 45

    def __init__(self, app, output):
        tk.Toplevel.__init__(self, app.root)
        self.app, self.output = app, output
        self.t0, self._last, self._closed = time.monotonic(), time.monotonic(), False
        self.title("Tradução concluída")
        self.configure(bg=THEME["bg"])
        self.resizable(False, False)
        self.transient(app.root)
        try:
            rx = app.root.winfo_rootx() + (app.root.winfo_width() - self.W) // 2
            ry = app.root.winfo_rooty() + (app.root.winfo_height() - self.H) // 2
            self.geometry(f"{self.W}x{self.H}+{max(0, rx)}+{max(0, ry)}")
        except tk.TclError:
            self.geometry(f"{self.W}x{self.H}")

        self.cv = tk.Canvas(self, width=self.W, height=self.H, bg=THEME["bg"],
                            highlightthickness=0, bd=0)
        self.cv.pack(fill="both", expand=True)
        cx, cy = self.W // 2, 96
        self.cx, self.cy = cx, cy

        self.halo = self.cv.create_oval(cx - 56, cy - 56, cx + 56, cy + 56,
                                        outline=THEME["ok"], width=1)
        self.arc = self.cv.create_arc(cx - 42, cy - 42, cx + 42, cy + 42, start=90,
                                      extent=0, style="arc", width=5, outline=THEME["ok"])
        self.check = self.cv.create_line(cx - 18, cy + 2, cx - 5, cy + 14, cx + 20, cy - 12,
                                         width=6, fill="#ffffff", capstyle="round",
                                         joinstyle="round", state="hidden")
        self.title_id = self.cv.create_text(cx, 180, text="Tradução concluída!",
                                            fill="#ffffff", font=(FONT, 20, "bold"))
        self.cv.create_text(cx, 212, text="A ISO traduzida foi criada com sucesso.",
                            fill=THEME["text"], font=(FONT, 10))
        self.cv.create_text(cx, 244, text=str(output), fill=THEME["muted"],
                            font=(FONT, 8), width=self.W - 70, justify="center")

        self.pieces = [self._new_piece(initial=True) for _ in range(self.N_CONFETTI)]
        self._build_buttons()
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.after(120, self._grab)
        self.after(45, self._tick)

    def _build_buttons(self):
        cx = self.W // 2
        b1 = tk.Button(self.cv, text="Abrir pasta", command=self._open,
                       bg=THEME["accent"], fg="#ffffff", relief="flat",
                       font=(FONT, 9, "bold"), cursor="hand2", padx=14, pady=6,
                       bd=0, highlightthickness=0)
        b2 = tk.Button(self.cv, text="Fechar", command=self.close,
                       bg=THEME["card2"], fg=THEME["text"], relief="flat",
                       font=(FONT, 9, "bold"), cursor="hand2", padx=14, pady=6,
                       bd=0, highlightthickness=0)
        self.cv.create_window(cx - 70, self.H - 40, window=b1)
        self.cv.create_window(cx + 70, self.H - 40, window=b2)

    def _grab(self):
        try: self.grab_set(); self.focus_set()
        except tk.TclError: pass

    def _open(self):
        open_folder(self.output)

    def close(self):
        if self._closed: return
        self._closed = True
        try: self.grab_release()
        except tk.TclError: pass
        self.destroy()

    def _new_piece(self, initial=False):
        color = random.choice(FIRE + [THEME["ok"], THEME["warn"], "#ffffff"])
        x = random.uniform(0, self.W)
        y = random.uniform(-self.H, 0) if initial else random.uniform(-40, -6)
        return {
            "id": self.cv.create_polygon(0, 0, 1, 1, 2, 2, fill=color, width=0),
            "x": x, "y": y,
            "vx": random.uniform(-25, 25), "vy": random.uniform(90, 190),
            "rot": random.uniform(0, 6.28), "vr": random.uniform(-5, 5),
            "w": random.uniform(4, 7), "h": random.uniform(6, 11),
            "ph": random.uniform(0, 6.28),
        }

    def _tick(self):
        if self._closed:
            try: self.winfo_exists()
            except tk.TclError: return
            if not self.winfo_exists(): return
        now = time.monotonic()
        e = now - self.t0
        dt = min(0.1, max(0.001, now - self._last))
        self._last = now

        p = min(1.0, e / 0.9)
        self.cv.itemconfigure(self.arc, extent=-359.9 * (p * p * (3 - 2 * p)))
        if e > 0.8:
            q = min(1.0, (e - 0.8) / 0.35)
            q = q * q * (3 - 2 * q)
            cx, cy = self.cx, self.cy
            if q < 0.5:
                u = q / 0.5
                pts = [cx - 18, cy + 2, cx - 18 + 13 * u, cy + 2 + 12 * u]
            else:
                u = (q - 0.5) / 0.5
                pts = [cx - 18, cy + 2, cx - 5, cy + 14,
                       cx - 5 + 25 * u, cy + 14 - 26 * u]
            self.cv.coords(self.check, *pts)
            self.cv.itemconfigure(self.check, state="normal")

        emitting = e < 4.0
        for pc in self.pieces:
            if not emitting and pc["y"] > self.H + 20:
                self.cv.itemconfigure(pc["id"], state="hidden")
                continue
            pc["y"] += pc["vy"] * dt
            pc["x"] += (pc["vx"] + math.sin(now * 2 + pc["ph"]) * 20) * dt
            pc["rot"] += pc["vr"] * dt
            if pc["y"] > self.H + 20:
                if emitting:
                    pc["y"] = random.uniform(-40, -6)
                    pc["x"] = random.uniform(0, self.W)
                else:
                    self.cv.itemconfigure(pc["id"], state="hidden")
                    continue
            c, s = math.cos(pc["rot"]), math.sin(pc["rot"])
            hw, hh = pc["w"] / 2.0, pc["h"] / 2.0
            pts = []
            for ox, oy in ((-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)):
                pts.append(pc["x"] + ox * c - oy * s)
                pts.append(pc["y"] + ox * s + oy * c)
            self.cv.coords(pc["id"], *pts)
            self.cv.tag_lower(pc["id"])

        if emitting or any(pc["y"] <= self.H + 20 for pc in self.pieces):
            try: self.after(45, self._tick)
            except tk.TclError: pass

                                                                              
             
                                                                              

ROW_H = 30


class PatchApp:
    def __init__(self, root):
        self.root = root
        root.title(APP_TITLE); root.geometry("800x600"); root.minsize(800, 600)
        root.configure(bg=THEME["bg"])
        configure_styles(root)
        self.iso_path, self.output_path = tk.StringVar(), tk.StringVar()
        self.status = tk.StringVar(value="Pronto para aplicar a tradução.")
        self.progress_value = tk.DoubleVar(value=0)
        self.vars, self.entries = {}, []
        self.processing, self._selected = False, []
        self._lockable_entries = []
        self._worker_events = queue.Queue()
        self.fx_enabled = True
        self.W, self.H = 800, 600
        self.list_rows, self.list_top, self.list_rect = [], 0, (0, 0, 0, 0)
        self._layout_job = None
        self._bg_job, self._bg_key = None, None
        self._shown, self._progress_job = 0.0, None
        self._pulse_on, self._pulse_job = False, None
        self._win_tutorial = self._win_wit = None
        self.stepper = Stepper(self)
        self.bg_image = load_background()

        self._build_ui()
        self.refresh_sources()
        self.root.after(40, self._process_worker_events)
        self.root.after(300, self._spark_loop)
        self._layout()
        self._apply_background(force=True)

                                                                              
    def _build_ui(self):
        cv = self.cv = tk.Canvas(self.root, bg=THEME["bg"], highlightthickness=0, bd=0)
        cv.pack(fill="both", expand=True)
        self.bg_item = None
        self.bg_rendered = None
        if self.bg_image is not None:
            self.bg_item = cv.create_image(0, 0, anchor="nw")
        else:                                                   
            self._fallback = [cv.create_rectangle(0, 0, 1, 1, width=0, fill=mix("#1b2a5a", THEME["bg"], i / 15.0))
                              for i in range(16)]

        self.p_files = self._panel()
        self.p_content = self._panel()
        self.p_bottom = self._panel()
        self.sparks = Sparks(cv)

                   
        self.f_title = tkfont.Font(family=FONT, size=22, weight="bold")
        self.t_title_sh = cv.create_text(26, 40, text="Monster Hunter Tri", anchor="w",
                                         font=self.f_title, fill="#03040a")
        self.t_title = cv.create_text(24, 38, text="Monster Hunter Tri", anchor="w",
                                      font=self.f_title, fill="#ffffff")
        bx = 24 + self.f_title.measure("Monster Hunter Tri") + 14
        self.t_badge_poly = cv.create_polygon(rr(bx, 26, bx + 58, 50, 11), smooth=True,
                                              fill="#05070f", outline="#ffffff", width=1)
        self.t_badge = cv.create_text(bx + 29, 38, text="PT-BR", fill="#ffffff",
                                      font=(FONT, 9, "bold"))
        self.t_sub_sh = cv.create_text(25, 71, text="Aplicador da tradução PT-BR", anchor="w",
                                       font=(FONT, 10), fill="#03040a")
        self.t_sub = cv.create_text(24, 70, text="Aplicador da tradução PT-BR", anchor="w",
                                    font=(FONT, 10), fill="#e8ecff")
        self.b_fx = CButton(cv, "✦ Efeitos: ON", self._toggle_fx, font=(FONT, 8, "bold"))
        self.b_help = CButton(cv, "Tutorial", self.show_tutorial, font=(FONT, 9, "bold"))

                             
        self._badge(1)
        self.t_files_title = cv.create_text(0, 0, text="Arquivos", anchor="w", fill="#ffffff",
                                            font=(FONT, 12, "bold"))
        self.t_files_sub = cv.create_text(0, 0, anchor="w", fill=THEME["muted"], font=(FONT, 9),
                                          text="Selecione a ISO original e o destino da ISO traduzida.")
        self.t_iso = cv.create_text(0, 0, text="ISO original", anchor="w", fill=THEME["text"],
                                    font=(FONT, 9, "bold"))
        self.t_out = cv.create_text(0, 0, text="ISO de saída", anchor="w", fill=THEME["text"],
                                    font=(FONT, 9, "bold"))
        self.iso_entry = self._make_entry(self.iso_path)
        self.output_entry = self._make_entry(self.output_path)
        self.w_iso = cv.create_window(0, 0, window=self.iso_entry, anchor="nw")
        self.w_out = cv.create_window(0, 0, window=self.output_entry, anchor="nw")
        self._lockable_entries += [self.iso_entry, self.output_entry]
        self.btn_iso = CButton(cv, "Escolher…", self.select_iso)
        self.btn_out = CButton(cv, "Salvar como…", self.select_output)
        self.t_hint = cv.create_text(0, 0, anchor="w", fill=THEME["muted"], font=(FONT, 8, "italic"),
                                     text="✓ Você pode tentar usar outra ISO, mas a compatibilidade não é garantida.")

                             
        self._badge(2)
        self.t_cont_title = cv.create_text(0, 0, text="Conteúdo da tradução", anchor="w",
                                           fill="#ffffff", font=(FONT, 12, "bold"))
        self.t_cont_sub = cv.create_text(0, 0, text="Escolha as partes que deseja aplicar.",
                                         anchor="w", fill=THEME["muted"], font=(FONT, 9))
        self.btn_all = CButton(cv, "Marcar tudo", lambda: self.set_all(True), font=(FONT, 8, "bold"))
        self.btn_clear = CButton(cv, "Limpar", lambda: self.set_all(False), font=(FONT, 8, "bold"))
        self.list_track = cv.create_rectangle(0, 0, 0, 0, width=0, fill="#2a3152", state="hidden")
        self.list_thumb = cv.create_rectangle(0, 0, 0, 0, width=0, fill="#8d9be0", state="hidden",
                                              tags=("thumb",))
        cv.tag_bind("thumb", "<ButtonPress-1>", self._thumb_press)
        cv.tag_bind("thumb", "<B1-Motion>", self._thumb_drag)
        self._thumb_drag_state = None

                                   
        self.t_status = cv.create_text(0, 0, text=self.status.get(), anchor="w", fill="#ffffff",
                                       font=(FONT, 9, "bold"))
        self.status.trace_add("write", lambda *_: cv.itemconfigure(self.t_status, text=self.status.get()))
        self.f_group = tkfont.Font(family=FONT, size=10, weight="bold")
        self.btn_test = CButton(cv, "Testar WIT", self.test_wit)
        self.btn_start = CButton(cv, "Aplicar Tradução", self.start_patch, primary=True,
                                 font=(FONT, 10, "bold"))
        self.pg_trough = cv.create_rectangle(0, 0, 0, 0, fill=THEME["field"], outline=PANEL_LINE)
        self.pg_fill = cv.create_rectangle(0, 0, 0, 0, width=0, fill=THEME["accent"], state="hidden")
        self.pg_text = cv.create_text(0, 0, text="0%", fill="#ffffff", font=(FONT, 8, "bold"))
        self.st_items = []
        for i, name in enumerate(Stepper.STEPS):
            ring = cv.create_oval(0, 0, 1, 1, outline=THEME["border"], width=2, fill=THEME["card2"])
            glyph = cv.create_text(0, 0, text=str(i + 1), fill=THEME["dim"], font=(FONT, 8, "bold"))
            label = cv.create_text(0, 0, text=name, anchor="w", fill=THEME["dim"], font=(FONT, 9))
            self.st_items.append((ring, glyph, label))
        self.st_links = [cv.create_line(0, 0, 1, 1, fill=THEME["border"], width=2) for _ in range(3)]
        self.f_step = tkfont.Font(family=FONT, size=9)

        self.progress_value.trace_add("write", lambda *_: self._progress_kick())
        cv.bind("<Configure>", self._on_configure)
        self.root.bind_all("<MouseWheel>", self._on_wheel)
        self.root.bind_all("<Button-4>", self._on_wheel_linux)
        self.root.bind_all("<Button-5>", self._on_wheel_linux)

    def _panel(self):
        fill = self.cv.create_rectangle(0, 0, 0, 0, width=0, fill=PANEL, stipple="gray25")
        line = self.cv.create_rectangle(0, 0, 0, 0, fill="", outline=PANEL_LINE)
        return (fill, line)

    def _badge(self, n):
        oval = self.cv.create_oval(0, 0, 1, 1, fill=THEME["accent"], outline="#ffd0de", width=1)
        txt = self.cv.create_text(0, 0, text=str(n), fill="#ffffff", font=(FONT, 10, "bold"))
        if not hasattr(self, "_badges"): self._badges = {}
        self._badges[n] = (oval, txt)

    def _make_entry(self, var):
        return tk.Entry(self.cv, textvariable=var, bg=THEME["field"], fg=THEME["text"],
                        insertbackground=THEME["accent"], relief="flat", bd=0,
                        highlightthickness=2, highlightbackground=PANEL_LINE,
                        highlightcolor=THEME["accent"], font=(FONT, 10),
                        disabledbackground="#0a0e1a", disabledforeground=THEME["dim"],
                        selectbackground=THEME["accent2"], selectforeground="#ffffff")

                                                                              
    def _on_configure(self, e):
        if e.width < 50 or e.height < 50: return
        self.W, self.H = e.width, e.height
        if self._layout_job is not None:
            try: self.root.after_cancel(self._layout_job)
            except tk.TclError: pass
        self._layout_job = self.root.after(16, self._layout)

    def _schedule_background(self):
        """Redimensiona o fundo só depois que a janela para de mudar de tamanho."""
        if (self.W, self.H) == self._bg_key:
            return
        if self._bg_job is not None:
            try: self.root.after_cancel(self._bg_job)
            except tk.TclError: pass
        self._bg_job = self.root.after(140, self._apply_background)

    def _apply_background(self, force=False):
        self._bg_job = None
        if self.bg_item is None: return
        key = (self.W, self.H)
        if not force and key == self._bg_key: return
        self._bg_key = key
        self.bg_rendered = resize_background(self.bg_image, self.W, self.H)
        self.cv.itemconfigure(self.bg_item, image=self.bg_rendered)

    def _set_panel(self, panel, x1, y1, x2, y2):
        self.cv.coords(panel[0], x1, y1, x2, y2)
        self.cv.coords(panel[1], x1, y1, x2, y2)

    def _layout(self):
        self._layout_job = None
        cv, W, H, M = self.cv, self.W, self.H, 16
        if self.bg_item is not None:
            cv.coords(self.bg_item, 0, 0)
            self._schedule_background()
        else:
            for i, rid in enumerate(self._fallback):
                cv.coords(rid, 0, i * 7, W, i * 7 + 7)
        self.sparks.resize(W, H)

                   
        self.b_fx.place(W - M - 108, 24, 108, 26)
        self.b_help.place(W - M - 108 - 8 - 84, 24, 84, 26)

        fp = (M, 96, W - M, 96 + 154)
        bp = (M, H - 12 - 112, W - M, H - 12)
        cp = (M, fp[3] + 10, W - M, bp[1] - 10)
        self._set_panel(self.p_files, *fp)
        self._set_panel(self.p_bottom, *bp)
        self._set_panel(self.p_content, *cp)

                            
        x1, y1, x2, y2 = fp
        self._place_badge(1, x1 + 28, y1 + 28)
        cv.coords(self.t_files_title, x1 + 48, y1 + 20)
        cv.coords(self.t_files_sub, x1 + 48, y1 + 38)
        ex, bw = x1 + 118, 116
        ew = (x2 - 18 - bw - 10) - ex
        for ty, entry_win, label, btn, ry in ((self.t_iso, self.w_iso, None, self.btn_iso, y1 + 62),
                                              (self.t_out, self.w_out, None, self.btn_out, y1 + 98)):
            cv.coords(ty, x1 + 18, ry + 14)
            cv.coords(entry_win, ex, ry)
            cv.itemconfigure(entry_win, width=ew, height=28)
            btn.place(x2 - 18 - bw, ry, bw, 28)
        cv.coords(self.t_hint, x1 + 18, y1 + 138)

                            
        x1, y1, x2, y2 = cp
        self._place_badge(2, x1 + 28, y1 + 28)
        cv.coords(self.t_cont_title, x1 + 48, y1 + 20)
        cv.coords(self.t_cont_sub, x1 + 48, y1 + 38)
        self.btn_all.place(x2 - 16 - 96, y1 + 12, 96, 26)
        self.btn_clear.place(x2 - 16 - 96 - 6 - 70, y1 + 12, 70, 26)
        self.list_rect = (x1 + 12, y1 + 58, x2 - 12, y2 - 8)
        self._render_list()

                        
        x1, y1, x2, y2 = bp
        cv.coords(self.t_status, x1 + 16, y1 + 26)
        cv.itemconfigure(self.t_status, width=max(120, (x2 - 16 - 170 - 8 - 104) - (x1 + 16) - 12))
        self.btn_start.place(x2 - 16 - 170, y1 + 9, 170, 36)
        self.btn_test.place(x2 - 16 - 170 - 8 - 104, y1 + 9, 104, 36)
        self.pg_box = (x1 + 16, y1 + 56, x2 - 16, y1 + 74)
        self._draw_progress()
        col = (x2 - x1 - 32) / 4.0
        cy = y1 + 94
        for i, (ring, glyph, label) in enumerate(self.st_items):
            cx = x1 + 16 + int(i * col) + 11
            cv.coords(ring, cx - 10, cy - 10, cx + 10, cy + 10)
            cv.coords(glyph, cx, cy)
            cv.coords(label, cx + 16, cy)
        for i, lid in enumerate(self.st_links):
            lx1 = x1 + 16 + int(i * col) + 11 + 16 + self.f_step.measure(Stepper.STEPS[i]) + 8
            lx2 = x1 + 16 + int((i + 1) * col) + 11 - 14
            cv.coords(lid, lx1, cy, max(lx1, lx2), cy)
        self._render_stepper()

    def _place_badge(self, n, cx, cy):
        oval, txt = self._badges[n]
        self.cv.coords(oval, cx - 12, cy - 12, cx + 12, cy + 12)
        self.cv.coords(txt, cx, cy)

                                                                              
    def _build_list(self):
        self.list_rows = []
        for gid, title, subtitle, color in GROUPS:
            self.list_rows.append(("group", title, subtitle, color))
            items = [e for e in self.entries if e["group"] == gid]
            if not items:
                self.list_rows.append(("empty", "Nenhum arquivo encontrado em data/." if gid == "data"
                                       else f"Nenhum arquivo encontrado em data/{gid}/."))
            for e in items:
                self.list_rows.append(("item", e, color))
        self._render_list()

    def _visible_count(self):
        lx1, ly1, lx2, ly2 = self.list_rect
        return max(1, int((ly2 - ly1) // ROW_H))

    def _render_list(self):
        cv = self.cv
        cv.delete("row")
        lx1, ly1, lx2, ly2 = self.list_rect
        if lx2 <= lx1 or ly2 <= ly1:
            return
        total, vis = len(self.list_rows), self._visible_count()
        self.list_top = max(0, min(self.list_top, max(0, total - vis)))
        for i in range(vis):
            idx = self.list_top + i
            if idx >= total: break
            row, y = self.list_rows[idx], ly1 + i * ROW_H
            if row[0] == "group":
                cv.create_text(lx1 + 8, y + ROW_H / 2, text="◆", fill=row[3], font=(FONT, 9),
                               anchor="w", tags=("row",))
                cv.create_text(lx1 + 26, y + ROW_H / 2, text=row[1], fill="#ffffff",
                               font=(FONT, 10, "bold"), anchor="w", tags=("row",))
                w = self.f_group.measure(row[1])
                cv.create_text(lx1 + 26 + w + 10, y + ROW_H / 2, text=row[2], fill=THEME["muted"],
                               font=(FONT, 9), anchor="w", tags=("row",))
            elif row[0] == "empty":
                cv.create_text(lx1 + 26, y + ROW_H / 2, text=row[1], fill=THEME["dim"],
                               font=(FONT, 9, "italic"), anchor="w", tags=("row",))
            else:
                self._draw_item_row(idx, row[1], row[2], lx1, lx2, y)
                          
        if total > vis:
            th = ROW_H * vis
            thumb_h = max(24, th * vis / float(total))
            ty = ly1 + (th - thumb_h) * (self.list_top / float(total - vis))
            cv.coords(self.list_track, lx2 - 4, ly1, lx2, ly1 + th)
            cv.coords(self.list_thumb, lx2 - 5, ty, lx2 + 1, ty + thumb_h)
            cv.itemconfigure(self.list_track, state="normal")
            cv.itemconfigure(self.list_thumb, state="normal")
            cv.tag_raise(self.list_track); cv.tag_raise(self.list_thumb)
        else:
            cv.itemconfigure(self.list_track, state="hidden")
            cv.itemconfigure(self.list_thumb, state="hidden")

    def _draw_item_row(self, idx, entry, color, lx1, lx2, y):
        cv, var = self.cv, self.vars[entry["key"]]
        tag, locked = "r%d" % idx, self.processing
        hit = cv.create_rectangle(lx1, y + 1, lx2 - 10, y + ROW_H - 1, width=0, fill=PANEL,
                                  stipple="gray12", tags=("row", tag))
        on = var.get()
        bx, by = lx1 + 12, y + ROW_H / 2 - 9
        box_line = THEME["dim"] if locked else color
        cv.create_polygon(rr(bx, by, bx + 18, by + 18, 5), smooth=True,
                          fill=mix(THEME["field"], color, 0.55) if on and not locked else THEME["field"],
                          outline=box_line, width=2, tags=("row", tag))
        if on:
            cv.create_line(bx + 4, by + 9, bx + 8, by + 13, bx + 14, by + 5, width=2.4,
                           fill=THEME["dim"] if locked else "#ffffff", capstyle="round",
                           joinstyle="round", tags=("row", tag))
        name = DEFAULT_NAMES.get(entry["name"], Path(entry["name"]).stem)
        cv.create_text(lx1 + 44, y + ROW_H / 2, text=name, anchor="w", font=(FONT, 10),
                       fill=THEME["dim"] if locked else THEME["text"], tags=("row", tag))
        cv.create_text(lx2 - 22, y + ROW_H / 2, text=entry["name"], anchor="e", font=(MONO, 8),
                       fill=THEME["dim"], tags=("row", tag))
        cv.tag_bind(tag, "<Button-1>", lambda e, v=var: self._toggle_row(v))
        cv.tag_bind(tag, "<Enter>", lambda e, h=hit: self._row_hover(h, True))
        cv.tag_bind(tag, "<Leave>", lambda e, h=hit: self._row_hover(h, False))

    def _row_hover(self, hit, on):
        if self.processing: return
        try:
            self.cv.itemconfigure(hit, fill="#8d9be0" if on else PANEL,
                                  stipple="gray12" if on else "gray12")
            self.cv.configure(cursor="hand2" if on else "")
        except tk.TclError:
            pass

    def _toggle_row(self, var):
        if self.processing: return
        var.set(not var.get())
        self._render_list()

    def _scroll(self, step):
        self.list_top += step
        self._render_list()

    def _in_list(self, x, y):
        lx1, ly1, lx2, ly2 = self.list_rect
        return lx1 <= x <= lx2 and ly1 <= y <= ly2

    def _pointer_in_list(self):
        try:
            x = self.cv.winfo_pointerx() - self.cv.winfo_rootx()
            y = self.cv.winfo_pointery() - self.cv.winfo_rooty()
        except tk.TclError:
            return False
        return self._in_list(x, y)

    def _on_wheel(self, e):
        if self._pointer_in_list():
            self._scroll(-1 if e.delta > 0 else 1)

    def _on_wheel_linux(self, e):
        if self._pointer_in_list():
            self._scroll(-1 if e.num == 4 else 1)

    def _thumb_press(self, e):
        self._thumb_drag_state = (e.y, self.list_top)

    def _thumb_drag(self, e):
        if not self._thumb_drag_state: return
        y0, top0 = self._thumb_drag_state
        total, vis = len(self.list_rows), self._visible_count()
        if total <= vis: return
        span = ROW_H * vis
        rows = int(round((e.y - y0) / float(span) * total))
        new = max(0, min(total - vis, top0 + rows))
        if new != self.list_top:
            self.list_top = new
            self._render_list()

                                                                              
    def _progress_kick(self):
        if self._progress_job is None:
            self._progress_job = self.root.after(16, self._progress_step)

    def _progress_step(self):
        self._progress_job = None
        try: target = max(0.0, min(100.0, float(self.progress_value.get())))
        except (tk.TclError, ValueError): target = 0.0
        diff = target - self._shown
        self._shown = target if abs(diff) < 0.25 else self._shown + diff * 0.25
        self._draw_progress()
        if self._shown != target:
            self._progress_job = self.root.after(16, self._progress_step)

    def _draw_progress(self):
        if not hasattr(self, "pg_box"): return
        x1, y1, x2, y2 = self.pg_box
        cv = self.cv
        cv.coords(self.pg_trough, x1, y1, x2, y2)
        fx2 = x1 + 2 + (x2 - x1 - 4) * self._shown / 100.0
        if self._shown >= 0.5:
            cv.coords(self.pg_fill, x1 + 2, y1 + 2, max(x1 + 4, fx2), y2 - 2)
            cv.itemconfigure(self.pg_fill, state="normal",
                             fill="#ff86a8" if (self.processing and self._pulse_on) else THEME["accent"])
        else:
            cv.itemconfigure(self.pg_fill, state="hidden")
        cv.coords(self.pg_text, (x1 + x2) / 2.0, (y1 + y2) / 2.0)
        cv.itemconfigure(self.pg_text, text="%d%%" % int(round(self._shown)))

    def _render_stepper(self):
        cv = self.cv
        for i, (ring, glyph, label) in enumerate(self.st_items):
            st = self.stepper.states[i]
            if st == "done":
                cv.itemconfigure(ring, outline=THEME["ok"], fill=mix(THEME["card2"], THEME["ok"], 0.35))
                cv.itemconfigure(glyph, text="✓", fill="#ffffff")
                cv.itemconfigure(label, fill=THEME["text"])
            elif st == "active":
                c = THEME["accent"] if not self._pulse_on else "#ff9bb8"
                cv.itemconfigure(ring, outline=c, fill=mix(THEME["card2"], c, 0.35))
                cv.itemconfigure(glyph, text=str(i + 1), fill="#ffffff")
                cv.itemconfigure(label, fill="#ffffff")
            elif st == "error":
                cv.itemconfigure(ring, outline=THEME["bad"], fill=mix(THEME["card2"], THEME["bad"], 0.35))
                cv.itemconfigure(glyph, text="!", fill="#ffffff")
                cv.itemconfigure(label, fill=THEME["bad"])
            else:
                cv.itemconfigure(ring, outline=THEME["border"], fill=THEME["card2"])
                cv.itemconfigure(glyph, text=str(i + 1), fill=THEME["dim"])
                cv.itemconfigure(label, fill=THEME["dim"])
        for i, lid in enumerate(self.st_links):
            cv.itemconfigure(lid, fill=THEME["ok"] if self.stepper.states[i] == "done" else THEME["border"])

    def _pulse(self):
        self._pulse_job = None
        if not self.processing:
            self._pulse_on = False
            self._draw_progress(); self._render_stepper()
            return
        self._pulse_on = not self._pulse_on
        self._draw_progress(); self._render_stepper()
        self._pulse_job = self.root.after(450, self._pulse)

                                                                              
    def _spark_loop(self):
        try:
            iconic = self.root.state() == "iconic"
        except tk.TclError:
            return
        now = time.monotonic()
        dt = min(0.1, max(0.001, now - getattr(self, "_spark_last", now)))
        self._spark_last = now
        delay = 300
        if self.fx_enabled and not iconic:
            self.sparks.step(now, dt)
            delay = 50
        try: self.root.after(delay, self._spark_loop)
        except tk.TclError: pass

    def _toggle_fx(self):
        self.fx_enabled = not self.fx_enabled
        self.sparks.show(self.fx_enabled)
        self.b_fx.set_text("✦ Efeitos: ON" if self.fx_enabled else "✦ Efeitos: OFF")
        self.status.set("Efeitos ligados." if self.fx_enabled else "Efeitos desligados (modo econômico).")

                                                                              
    def refresh_sources(self):
        folders = self.source_dirs()
        self.entries = []
        for gid, _t, _s, _c in GROUPS:
            for name in scan_folder(folders[gid]):
                key = f"{gid}/{name}"
                if key not in self.vars:
                    self.vars[key] = tk.BooleanVar(value=(name in DEFAULT_CHECKED))
                self.entries.append({"group": gid, "name": name, "key": key})
        self._build_list()

    def set_all(self, value):
        if self.processing: return
        for var in self.vars.values(): var.set(value)
        self._render_list()

    def _set_busy(self, busy):
        self.processing = bool(busy)
        for b in (self.btn_start, self.btn_test, self.btn_iso, self.btn_out, self.btn_all, self.btn_clear):
            b.set_enabled(not busy)
        for entry in self._lockable_entries:
            entry.configure(state="disabled" if busy else "normal")
        self.btn_start.set_text("Aplicando…" if busy else "Aplicar Tradução")
        self._render_list()
        if busy and self._pulse_job is None:
            self._pulse_job = self.root.after(450, self._pulse)
        elif not busy:
            self._pulse_on = False
            self._draw_progress(); self._render_stepper()

    def selected_files(self):
        return [e for e in self.entries if self.vars[e["key"]].get()]

    def source_dirs(self):
        """Pastas dos arquivos traduzidos, na estrutura nova:

            data/            <- arquivos soltos (ex.: Strap_English.tpl)
            data/00/         <- textos principais
            data/05/         <- missões

        Aceita a pasta data ao lado do programa ou dentro do executável
        (PyInstaller). Se não houver pasta data, cai para a estrutura
        antiga (00/ e 05/ soltas), só por compatibilidade.
        """
        data = unpack_data_dat()
        if data is not None and data.is_dir():
            return {"data": data, "00": data / "00", "04": data / "04", "05": data / "05"}
        for base in (BASE_DIR, RESOURCE_DIR):
            data = base / "data"
            if data.is_dir():
                return {"data": data, "00": data / "00", "04": data / "04", "05": data / "05"}
        return {"data": RESOURCE_DIR / "data",
                "00": RESOURCE_DIR / "00", "04": RESOURCE_DIR / "04", "05": RESOURCE_DIR / "05"}

    def select_iso(self):
        if self.processing: return
        path = filedialog.askopenfilename(
            title="Selecione a ISO original de Monster Hunter Tri",
            filetypes=[("Imagens de disco", "*.iso"), ("Todos os arquivos", "*.*")])
        if not path: return
        self.iso_path.set(path)
        if not self.output_path.get().strip():
            source = Path(path)
            self.output_path.set(str(source.with_name(f"{source.stem}_PtBR.iso")))

    def select_output(self):
        if self.processing: return
        path = filedialog.asksaveasfilename(
            title="Salvar ISO traduzida como", defaultextension=".iso",
            filetypes=[("Imagem de disco", "*.iso"), ("Todos os arquivos", "*.*")])
        if path: self.output_path.set(path)

    def find_wit(self):
        candidates = ([p for p in DEPENDENCY_DIR.rglob("wit.exe") if p.is_file()]
                      if DEPENDENCY_DIR.exists() else [])
        candidates.sort(key=lambda p: (0 if p.parent.name.lower() == "bin" else 1, len(str(p))))
        return candidates[0] if candidates else None

    def wit_path(self, path):
        p = str(Path(path).resolve())
        if len(p) >= 2 and p[1] == ":":
            return f"/cygdrive/{p[0].lower()}{p[2:].replace(chr(92), '/')}"
        return p.replace("\\", "/")

    def run_wit(self, wit, args):
        proc = subprocess.run([str(wit)] + args, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, text=True,
                              encoding="utf-8", errors="replace")
        if proc.returncode != 0:
            details = proc.stdout.strip()
            raise RuntimeError(f"WIT terminou com código {proc.returncode}."
                               + (f"\n\n{details[-1200:]}" if details else ""))

    def test_wit(self):
        if self.processing: return
        wit = self.find_wit()
        if not wit:
            messagebox.showerror("WIT não encontrado", wit_missing_message()); return
        try:
            proc = subprocess.run([str(wit), "--version"], stdout=subprocess.PIPE,
                                  stderr=subprocess.STDOUT, text=True,
                                  encoding="utf-8", errors="replace")
            result = proc.stdout.strip() or "WIT respondeu ao teste."
            if proc.returncode != 0:
                raise RuntimeError(f"WIT retornou código {proc.returncode}.\n\n{result}")
            messagebox.showinfo("Teste do WIT concluído", result)
        except Exception as exc:
            messagebox.showerror("Erro ao executar WIT", str(exc))

    def _flash_entry(self, entry, n=6):
        base = THEME["border"]
        def step(i):
            try: entry.configure(highlightbackground=THEME["bad"] if i % 2 == 0 else base)
            except tk.TclError: return
            if i < n: self.root.after(110, lambda: step(i + 1))
            else:
                try: entry.configure(highlightbackground=base)
                except tk.TclError: pass
        step(0)

    def start_patch(self):
        if self.processing: return
        self.refresh_sources()
        iso_text, output_text = self.iso_path.get().strip(), self.output_path.get().strip()
        if not iso_text:
            self._flash_entry(self.iso_entry)
            messagebox.showwarning("Falta a ISO", "Selecione a ISO original."); return
        if not output_text:
            self._flash_entry(self.output_entry)
            messagebox.showwarning("Falta a saída", "Escolha onde salvar a ISO traduzida."); return
        iso, output = Path(iso_text).expanduser(), Path(output_text).expanduser()
        if not iso.is_file():
            self._flash_entry(self.iso_entry)
            messagebox.showerror("ISO não encontrada", "O arquivo não existe ou não está acessível."); return
        if iso.suffix.casefold() != ".iso":
            if not messagebox.askyesno("Arquivo sem extensão .iso",
                                       "O arquivo escolhido não termina em .iso.\n\nContinuar?"): return
        selected = self.selected_files(); self._selected = selected
        if not selected:
            messagebox.showwarning("Nada selecionado", "Marque pelo menos um arquivo."); return
        try: same = iso.resolve() == output.resolve()
        except OSError: same = str(iso).casefold() == str(output).casefold()
        if same:
            self._flash_entry(self.output_entry)
            messagebox.showerror("Saída inválida", "A ISO de saída não pode ser a ISO original."); return
        if output.exists():
            if not messagebox.askyesno("Arquivo já existe", "Sobrescrever a ISO de saída?"): return
        if not messagebox.askyesno("Aplicar tradução",
                                   "A ISO original não será modificada.\n\nO Patch irá:\n"
                                   "• extrair a ISO;\n• substituir os arquivos selecionados;\n"
                                   "• reconstruir uma nova ISO.\n\nContinuar?"): return
        self._set_busy(True); self.progress_value.set(0)
        self.stepper.reset()
        self.status.set("Iniciando…")
        threading.Thread(target=self.patch_worker,
                         args=(iso.resolve(), output.resolve(), selected), daemon=True).start()

    def build_target_index(self, root):
        index = {}
        for p in Path(root).rglob("*"):
            if p.is_file(): index.setdefault(p.name.casefold(), []).append(p)
        return index

    def apply_selected(self, source_folder, extracted_root, names):
        index = self.build_target_index(extracted_root); count = 0
        for name in names:
            source = source_folder / name
            if not source.is_file():
                raise RuntimeError(f"Arquivo de tradução '{name}' não encontrado no patch.")
            matches = index.get(name.casefold(), [])
            if not matches: raise RuntimeError(f"Arquivo '{name}' não encontrado na ISO.")
            if len(matches) > 1: raise RuntimeError(f"Há mais de um '{name}' na ISO.")
            shutil.copy2(source, matches[0]); count += 1
        return count

    def set_status(self, text, progress=None):
        self._worker_events.put(("status", text, progress))

    def _process_worker_events(self):
        try:
            while True:
                event = self._worker_events.get_nowait()
                kind = event[0]
                if kind == "status":
                    _, text, progress = event
                    self.status.set(text)
                    if progress is not None: self.progress_value.set(progress)
                    m = re.match(r"\s*(\d)/4", text)
                    if m:
                        self.stepper.activate(int(m.group(1)) - 1)
                elif kind == "success": self._finish_success_ui(event[1])
                elif kind == "error": self._finish_error_ui(event[1])
        except queue.Empty: pass
        except tk.TclError: return
        try: self.root.after(40, self._process_worker_events)
        except tk.TclError: pass

    def patch_worker(self, iso, out_iso, selected):
        folders = self.source_dirs()
        wit = self.find_wit()
        if not wit: self.finish_error(wit_missing_message()); return
        try:
            if not iso.is_file(): raise RuntimeError(f"ISO não encontrada:\n{iso}")
            with tempfile.TemporaryDirectory(prefix="MH3_PTBR_") as temp:
                temp_root = Path(temp); extracted = temp_root / "game"
                self.set_status("1/4 — Extraindo a ISO…", 10)
                self.run_wit(wit, ["extract", self.wit_path(iso), self.wit_path(extracted)])
                self.set_status("2/4 — Aplicando textos principais…", 40)
                main_sel = [e["name"] for e in selected if e["group"] == "00"]
                if main_sel:
                    if not folders["00"].is_dir():
                        raise RuntimeError("Você marcou textos principais, mas a pasta data/00 não foi encontrada.")
                    self.apply_selected(folders["00"], extracted, main_sel)
                                                                                       
                rest_sel = [(e["group"], e["name"]) for e in selected if e["group"] != "00"]
                if rest_sel:
                    self.set_status("3/4 — Aplicando missões e telas do sistema…", 60)
                    for gid in ("04", "05", "data"):
                        names = [name for g, name in rest_sel if g == gid]
                        if not names:
                            continue
                        if not folders[gid].is_dir():
                            where = "data" if gid == "data" else f"data/{gid}"
                            raise RuntimeError(f"Você marcou arquivos de {where}, mas a pasta {where} não foi encontrada.")
                        self.apply_selected(folders[gid], extracted, names)
                else:
                    self.set_status("3/4 — Missões e telas não selecionadas…", 60)
                self.set_status("4/4 — Reconstruindo a ISO…", 75)
                out_iso.parent.mkdir(parents=True, exist_ok=True)
                fd, tmp_name = tempfile.mkstemp(prefix=f".{out_iso.stem}_",
                                                suffix=".iso", dir=str(out_iso.parent))
                os.close(fd); temp_output = Path(tmp_name); temp_output.unlink(missing_ok=True)
                try:
                    self.run_wit(wit, ["copy", "-I", self.wit_path(extracted),
                                       "--dest", self.wit_path(temp_output)])
                    if not temp_output.is_file() or temp_output.stat().st_size == 0:
                        raise RuntimeError("O WIT terminou sem gerar uma ISO válida.")
                    os.replace(temp_output, out_iso)
                finally:
                    try: temp_output.unlink(missing_ok=True)
                    except OSError: pass
            self.set_status("Concluído!", 100)
            self.finish_success(str(out_iso))
        except Exception as exc:
            self.finish_error(str(exc))

    def finish_success(self, output):
        self._worker_events.put(("success", output))

    def _finish_success_ui(self, output):
        self._set_busy(False); self.progress_value.set(100)
        self.stepper.finish()
        try:
            SuccessDialog(self, output)
        except Exception:
            messagebox.showinfo("Tradução concluída",
                                f"A ISO traduzida foi criada com sucesso.\n\n{output}")

    def finish_error(self, error):
        self._worker_events.put(("error", error))

    def _finish_error_ui(self, error):
        self._set_busy(False); self.stepper.fail()
        self.status.set("Não foi possível concluir.")
        messagebox.showerror("Falha ao aplicar a tradução", error)

                                                                              
    def _art_window(self, title, w, h, minw, minh):
        win = tk.Toplevel(self.root)
        win.title(title); win.geometry(f"{w}x{h}"); win.minsize(minw, minh)
        win.configure(bg=THEME["bg"]); win.transient(self.root)
        cv = tk.Canvas(win, bg=THEME["bg"], highlightthickness=0, bd=0)
        cv.pack(fill="both", expand=True)
        bg = None
        if self.bg_image is not None:
            rendered = resize_background(self.bg_image, w, h)
            cv._bg_rendered = rendered                                      
            bg = cv.create_image(0, 0, image=rendered, anchor="nw")
        veil = cv.create_rectangle(0, 0, 0, 0, width=0, fill=PANEL, stipple="gray25")
        return win, cv, bg, veil

    def _art_resize(self, cv, bg, w, h):
        if bg is not None:
            rendered = resize_background(self.bg_image, w, h)
            cv._bg_rendered = rendered                                      
            cv.itemconfigure(bg, image=rendered)
            cv.coords(bg, 0, 0)

    def show_tutorial(self):
        if self._win_tutorial is not None:
            try:
                if self._win_tutorial.winfo_exists():
                    self._win_tutorial.lift(); self._win_tutorial.focus_force(); return
            except tk.TclError:
                pass
        win, cv, bg, veil = self._art_window("Tutorial — MhTri-Pt_BR Patch", 780, 640, 620, 500)
        self._win_tutorial = win
        cv.create_text(26, 34, text="Tutorial", anchor="w", font=(FONT, 20, "bold"), fill="#03040a")
        cv.create_text(24, 32, text="Tutorial", anchor="w", font=(FONT, 20, "bold"), fill="#ffffff")
        b_wit = CButton(cv, "SOBRE O WIT", self.show_about_wit)
        b_close = CButton(cv, "Fechar", win.destroy, primary=True)
        frame = tk.Frame(cv, bg=THEME["field"], highlightthickness=1, highlightbackground=PANEL_LINE)
        text = tk.Text(frame, wrap="word", font=(FONT, 10), bg="#080b16", fg=THEME["text"],
                       relief="flat", bd=0, padx=18, pady=14, insertwidth=0, highlightthickness=0,
                       spacing1=1, spacing3=2, selectbackground=THEME["accent2"],
                       selectforeground="#ffffff")
        scroll = ttk.Scrollbar(frame, orient="vertical", command=text.yview,
                               style="Neon.Vertical.TScrollbar")
        text.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y"); text.pack(side="left", fill="both", expand=True)
        text.tag_configure("title", foreground="#ffffff", font=(FONT, 14, "bold"))
        text.tag_configure("subtitle", foreground=THEME["muted"], font=(FONT, 10, "bold"))
        text.tag_configure("step", foreground=THEME["ok"], font=(FONT, 11, "bold"), spacing1=8)
        text.tag_configure("warn", foreground=THEME["warn"], font=(FONT, 9, "bold"), spacing1=6)
        text.tag_configure("body", foreground=THEME["text"])
        for i, line in enumerate(TUTORIAL_TEXT.split("\n")):
            s = line.strip()
            if i == 0: tag = "title"
            elif s == "GUIA RÁPIDO": tag = "subtitle"
            elif re.match(r"^\d+\. ", s): tag = "step"
            elif s in {"LIMITAÇÕES", "TESTES", "IMPORTANTE", "VERSÃO RECOMENDADA"}: tag = "warn"
            else: tag = "body"
            text.insert("end", line + "\n", tag)
        text.configure(state="disabled")
        fw = cv.create_window(0, 0, window=frame, anchor="nw")

        def relayout(_e=None):
            w, h = max(300, cv.winfo_width()), max(300, cv.winfo_height())
            self._art_resize(cv, bg, w, h)
            cv.coords(veil, 14, 70, w - 14, h - 62)
            cv.coords(fw, 22, 78)
            cv.itemconfigure(fw, width=w - 44, height=h - 62 - 78 - 8)
            b_wit.place(w - 22 - 130 - 8 - 104, 22, 130, 30)
            b_close.place(w - 22 - 104, h - 54, 104, 32)
            b_wit.place(w - 22 - 130, 24, 130, 30)
        cv.bind("<Configure>", relayout)
        win.after(30, relayout)

    def show_about_wit(self):
        if self._win_wit is not None:
            try:
                if self._win_wit.winfo_exists():
                    self._win_wit.lift(); self._win_wit.focus_force(); return
            except tk.TclError:
                pass
        win, cv, bg, veil = self._art_window("SOBRE O WIT", 580, 400, 500, 360)
        self._win_wit = win
        cv.create_text(26, 34, text="SOBRE O WIT", anchor="w", font=(FONT, 18, "bold"), fill="#03040a")
        cv.create_text(24, 32, text="SOBRE O WIT", anchor="w", font=(FONT, 18, "bold"), fill="#ffffff")
        url = "https://wit.wiimm.de/"
        found = self.find_wit()
        state = ("✓ WIT encontrado na pasta Dependencia." if found
                 else "⚠ WIT ainda não encontrado na pasta Dependencia.")
        t_state = cv.create_text(24, 0, text=state, anchor="w", font=(FONT, 9, "bold"),
                                 fill=THEME["ok"] if found else THEME["warn"])
        frame = tk.Frame(cv, bg=THEME["field"], highlightthickness=1, highlightbackground=PANEL_LINE)
        text = tk.Text(frame, wrap="word", font=(FONT, 10), bg="#080b16", fg=THEME["text"],
                       relief="flat", bd=0, padx=16, pady=12, insertwidth=0,
                       highlightthickness=0, spacing3=2)
        text.pack(fill="both", expand=True)
        text.tag_configure("link", foreground=THEME["cyan"], underline=True)
        text.tag_bind("link", "<Button-1>", lambda e: webbrowser.open(url))
        text.tag_bind("link", "<Enter>", lambda e: text.configure(cursor="hand2"))
        text.tag_bind("link", "<Leave>", lambda e: text.configure(cursor=""))
        before, after = ABOUT_WIT_TEXT.split(url, 1)
        text.insert("end", before); text.insert("end", url, "link"); text.insert("end", after)
        text.configure(state="disabled")
        fw = cv.create_window(0, 0, window=frame, anchor="nw")
        b_site = CButton(cv, "Abrir site", lambda: webbrowser.open(url))
        b_dir = CButton(cv, "Abrir pasta Dependencia", open_dependency_folder)
        b_close = CButton(cv, "Fechar", win.destroy, primary=True)

        def relayout(_e=None):
            w, h = max(300, cv.winfo_width()), max(250, cv.winfo_height())
            self._art_resize(cv, bg, w, h)
            cv.coords(veil, 14, 62, w - 14, h - 62)
            cv.coords(t_state, 24, 78)
            cv.coords(fw, 22, 96)
            cv.itemconfigure(fw, width=w - 44, height=h - 62 - 96 - 10)
            b_site.place(22, h - 52, 104, 32)
            b_dir.place(22 + 104 + 8, h - 52, 188, 32)
            b_close.place(w - 22 - 96, h - 52, 96, 32)
        cv.bind("<Configure>", relayout)
        win.after(30, relayout)


def configure_styles(root):
    style = ttk.Style(root)
    try: style.theme_use("clam")
    except tk.TclError: pass
    style.configure("Neon.Vertical.TScrollbar", background="#2a3358", troughcolor="#080b16",
                    bordercolor="#080b16", lightcolor="#2a3358", darkcolor="#2a3358",
                    arrowcolor=THEME["muted"], relief="flat", width=10)
    style.map("Neon.Vertical.TScrollbar",
              background=[("active", THEME["accent"]), ("pressed", THEME["accent2"])])


def main():
    root = tk.Tk()
    dep_missing = not DEPENDENCY_DIR.is_dir()
    if not ensure_dependency_folder():
        root.destroy(); return
    app = PatchApp(root)
    def check_wit():
        if dep_missing:
            messagebox.showwarning("Pasta Dependencia não encontrada",
                                   wit_missing_message(folder_missing=True), parent=root)
        elif not app.find_wit():
            messagebox.showwarning("WIT não encontrado", wit_missing_message(), parent=root)
    root.after(350, check_wit)
    root.mainloop()

if __name__ == "__main__":
    main()
