import tkinter as tk
from tkinter import ttk, messagebox
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import networkx as nx
import numpy as np
from slr1 import Grammar


# ─── Color Palette ─────────────────────────────────────────────────────────────
BG_DARK      = "#0d1117"
BG_PANEL     = "#161b22"
BG_CARD      = "#1c2128"
ACCENT_BLUE  = "#388bfd"
ACCENT_CYAN  = "#39d0d8"
ACCENT_GREEN = "#3fb950"
ACCENT_RED   = "#f85149"
ACCENT_GOLD  = "#e3b341"
TEXT_PRIMARY = "#e6edf3"
TEXT_DIM     = "#8b949e"
BORDER       = "#30363d"
STATE_FILL   = "#1a2332"
STATE_EDGE   = "#388bfd"
ARROW_COLOR  = "#58a6ff"
FONT_MONO    = "Consolas"


# ─── Dark Theme ────────────────────────────────────────────────────────────────
def apply_dark_theme(root):
    style = ttk.Style(root)
    style.theme_use("clam")

    style.configure(".",
        background=BG_DARK, foreground=TEXT_PRIMARY,
        font=(FONT_MONO, 10), bordercolor=BORDER,
        troughcolor=BG_PANEL, focuscolor=ACCENT_BLUE,
    )
    style.configure("TFrame",      background=BG_DARK)
    style.configure("Card.TFrame", background=BG_CARD, relief="flat")

    style.configure("TLabel",
        background=BG_DARK, foreground=TEXT_PRIMARY, font=(FONT_MONO, 10))
    style.configure("Heading.TLabel",
        background=BG_DARK, foreground=ACCENT_CYAN, font=(FONT_MONO, 13, "bold"))
    style.configure("Dim.TLabel",
        background=BG_DARK, foreground=TEXT_DIM, font=(FONT_MONO, 9))

    style.configure("TButton",
        background=ACCENT_BLUE, foreground="#ffffff", relief="flat",
        borderwidth=0, padding=(14, 7), font=(FONT_MONO, 10, "bold"))
    style.map("TButton",
        background=[("active", ACCENT_CYAN), ("pressed", "#1f6feb")],
        foreground=[("active", "#0d1117")])

    style.configure("Danger.TButton",
        background=ACCENT_RED, foreground="#ffffff")
    style.map("Danger.TButton",
        background=[("active", "#ff6b63"), ("pressed", "#c93c37")])

    style.configure("TNotebook",
        background=BG_PANEL, bordercolor=BORDER, tabmargins=[0, 0, 0, 0])
    style.configure("TNotebook.Tab",
        background=BG_PANEL, foreground=TEXT_DIM,
        padding=(16, 8), font=(FONT_MONO, 10, "bold"), borderwidth=0)
    style.map("TNotebook.Tab",
        background=[("selected", BG_DARK), ("active", BG_CARD)],
        foreground=[("selected", ACCENT_CYAN), ("active", TEXT_PRIMARY)])

    style.configure("TEntry",
        fieldbackground=BG_CARD, foreground=TEXT_PRIMARY,
        insertcolor=ACCENT_BLUE, bordercolor=BORDER,
        relief="flat", padding=6)

    style.configure("Parsing.Treeview",
        background=BG_CARD, foreground=TEXT_PRIMARY,
        fieldbackground=BG_CARD, rowheight=28,
        font=(FONT_MONO, 9), borderwidth=0)
    style.configure("Parsing.Treeview.Heading",
        background=BG_PANEL, foreground=ACCENT_CYAN,
        font=(FONT_MONO, 10, "bold"), relief="flat", borderwidth=0)
    style.map("Parsing.Treeview",
        background=[("selected", ACCENT_BLUE)],
        foreground=[("selected", "#ffffff")])

    style.configure("TScrollbar",
        background=BG_PANEL, troughcolor=BG_DARK,
        bordercolor=BORDER, arrowcolor=TEXT_DIM)


# ─── Main Application ───────────────────────────────────────────────────────────
class SLR1GUI:
    def __init__(self, root):
        self.root = root
        self.root.title("SLR(1) Parser  ·  Compiler Design Tool")
        self.root.geometry("1200x780")
        self.root.configure(bg=BG_DARK)
        self.root.minsize(900, 500)

        apply_dark_theme(root)

        self.grammar          = None
        self.first            = None
        self.follow           = None
        self.states           = None
        self.transitions      = None
        self.state_map        = None
        self.action           = None
        self.goto_table       = None
        self.productions_list = None

        self._build_layout()

    # ── Layout ──────────────────────────────────────────────────────────────────
    def _build_layout(self):
        header = tk.Frame(self.root, bg=BG_PANEL, height=52)
        header.pack(fill=tk.X, side=tk.TOP)
        header.pack_propagate(False)

        tk.Label(header, text="  ⬡  SLR(1) Parser",
                 bg=BG_PANEL, fg=ACCENT_CYAN,
                 font=(FONT_MONO, 14, "bold")).pack(side=tk.LEFT, padx=16, pady=10)

        self._status_var = tk.StringVar(value="No grammar loaded")
        tk.Label(header, textvariable=self._status_var,
                 bg=BG_PANEL, fg=TEXT_DIM,
                 font=(FONT_MONO, 9)).pack(side=tk.LEFT, padx=16)

        ttk.Button(header, text="✕  Exit",
                   style="Danger.TButton",
                   command=self.root.quit).pack(side=tk.RIGHT, padx=12, pady=8)

        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True)
        self._create_input_tab()

    # ── Input Tab ───────────────────────────────────────────────────────────────
    def _create_input_tab(self):
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="  ✎  Grammar  ")

        inner = ttk.Frame(frame, padding=24)
        inner.pack(fill=tk.BOTH, expand=True)

        ttk.Label(inner, text="Context-Free Grammar",
                  style="Heading.TLabel").pack(anchor="w")
        ttk.Label(inner,
                  text="Enter production rules — one per line.  "
                       "Use  ->  and  |  for alternatives.",
                  style="Dim.TLabel").pack(anchor="w", pady=(2, 14))

        border = tk.Frame(inner, bg=ACCENT_BLUE, padx=1, pady=1)
        border.pack(fill=tk.BOTH, expand=True)

        self.grammar_text = tk.Text(
            border, height=14, wrap=tk.WORD, font=(FONT_MONO, 11),
            bg=BG_CARD, fg=TEXT_PRIMARY,
            insertbackground=ACCENT_BLUE,
            selectbackground=ACCENT_BLUE, selectforeground="#ffffff",
            relief="flat", padx=14, pady=12)
        self.grammar_text.pack(fill=tk.BOTH, expand=True)
        self.grammar_text.insert(
            tk.END, "E -> E + T | T\nT -> T * F | F\nF -> ( E ) | id")

        btn_row = ttk.Frame(inner)
        btn_row.pack(fill=tk.X, pady=(14, 0))

        ttk.Button(btn_row, text="⚙  Load Grammar",
                   command=self._load_grammar).pack(side=tk.LEFT)

        self._load_status = tk.StringVar()
        tk.Label(btn_row, textvariable=self._load_status,
                 bg=BG_DARK, fg=ACCENT_GREEN,
                 font=(FONT_MONO, 9)).pack(side=tk.RIGHT)

    # ── Load grammar ────────────────────────────────────────────────────────────
    def _load_grammar(self):
        text = self.grammar_text.get("1.0", tk.END).strip()
        if not text:
            messagebox.showerror("Error", "Please enter a grammar.")
            return
        try:
            self.grammar = Grammar(text)
            self.first   = self.grammar.compute_first()
            self.follow  = self.grammar.compute_follow(self.first)
            self.states, self.transitions, self.state_map = \
                self.grammar.build_lr0_automaton(self.first)
            self.action, self.goto_table, self.productions_list = \
                self.grammar.build_slr1_table(
                    self.states, self.transitions, self.state_map, self.follow)

            for tab in list(self.notebook.tabs()):
                if "Grammar" not in self.notebook.tab(tab, "text"):
                    self.notebook.forget(tab)

            self._create_dfa_tab()
            self._create_first_follow_tab()
            self._create_table_tab()
            self._create_simulation_tab()

            self._load_status.set("✓  Grammar loaded successfully")
            self._status_var.set(
                f"{len(self.states)} states  ·  "
                f"{len(self.transitions)} transitions  ·  "
                f"{sum(len(v) for v in self.grammar.productions.values())} productions"
            )
        except Exception as exc:
            import traceback
            messagebox.showerror("Parse Error",
                                 f"{exc}\n\n{traceback.format_exc()}")
            self._load_status.set("✗  Failed to load grammar")

    # ── DFA Tab ─────────────────────────────────────────────────────────────────
    def _create_dfa_tab(self):
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="  ◈  Automaton  ")

        # Toolbar
        toolbar = tk.Frame(frame, bg=BG_PANEL, height=38)
        toolbar.pack(fill=tk.X)
        toolbar.pack_propagate(False)

        tk.Label(toolbar, text="  LR(0) Automaton",
                 bg=BG_PANEL, fg=ACCENT_CYAN,
                 font=(FONT_MONO, 12, "bold")).pack(side=tk.LEFT)
        tk.Label(toolbar,
                 text="Drag nodes  ·  Scroll to zoom  ·  Right-click to reset view",
                 bg=BG_PANEL, fg=TEXT_DIM,
                 font=(FONT_MONO, 10)).pack(side=tk.LEFT, padx=16)

        reset_btn = tk.Button(toolbar, text="⟳  Reset Layout",
                              bg=BG_CARD, fg=ACCENT_CYAN,
                              font=(FONT_MONO, 9, "bold"),
                              relief="flat", padx=10, cursor="hand2")
        reset_btn.pack(side=tk.RIGHT, padx=8, pady=4)

        # Figure & axes
        plt.style.use("dark_background")
        fig = plt.Figure(figsize=(14, 10), facecolor=BG_DARK)
        ax  = fig.add_subplot(111, facecolor=BG_DARK)
        fig.subplots_adjust(left=0, right=1, top=1, bottom=0)

        # Graph
        G        = nx.DiGraph()
        n_states = len(self.states)
        for i in range(n_states):
            G.add_node(i)
        for (s, sym), ns in self.transitions.items():
            G.add_edge(s, ns, label=sym)

        # Layout
        try:
            pos_raw = nx.nx_agraph.graphviz_layout(G, prog="dot")
            xs = [v[0] for v in pos_raw.values()]
            ys = [v[1] for v in pos_raw.values()]
            xr = max(xs) - min(xs) or 1
            yr = max(ys) - min(ys) or 1
            pos_raw = {
                k: ((v[0] - min(xs)) / xr * 2 - 1,
                    (v[1] - min(ys)) / yr * 2 - 1)
                for k, v in pos_raw.items()
            }
        except Exception:
            pos_raw = nx.spring_layout(G, k=2.8, iterations=120, seed=7)

        node_pos = {i: list(pos_raw[i]) for i in range(n_states)}

        BW = 0.28   # box width
        BH = 0.20   # box height

        # ── IMPORTANT: create canvas BEFORE defining _draw ───────────────────
        canvas = FigureCanvasTkAgg(fig, master=frame)
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        canvas.get_tk_widget().configure(bg=BG_DARK, highlightthickness=0)

        # ── Draw function (canvas is already defined above) ───────────────────
        def _draw():
            ax.cla()
            ax.set_facecolor(BG_DARK)
            ax.set_aspect("equal")

            # Collect multi-symbol edges
            edge_labels = {}
            for (s, sym), ns in self.transitions.items():
                edge_labels.setdefault((s, ns), []).append(sym)

            # Draw edges
            for (s, ns), syms in edge_labels.items():
                x1, y1 = node_pos[s]
                x2, y2 = node_pos[ns]
                label  = " / ".join(sorted(syms))

                if s == ns:
                    conn = "arc3,rad=0.55"
                elif (ns, s) in edge_labels and s < ns:
                    conn = "arc3,rad=0.22"
                else:
                    conn = "arc3,rad=0.12"

                ax.add_patch(FancyArrowPatch(
                    (x1, y1), (x2, y2),
                    arrowstyle=mpatches.ArrowStyle.Simple(
                        head_width=10, head_length=8, tail_width=1.8),
                    color=ARROW_COLOR, linewidth=1.6,
                    connectionstyle=conn, zorder=3, alpha=0.85))

                # Label position with perpendicular offset
                if s == ns:
                    mx, my = x1 + 0.22, y1 + 0.22
                else:
                    mx = (x1 + x2) / 2
                    my = (y1 + y2) / 2
                    dx, dy = x2 - x1, y2 - y1
                    dist = (dx**2 + dy**2) ** 0.5 or 1
                    mx  += (-dy / dist) * 0.11
                    my  += ( dx / dist) * 0.11

                ax.text(mx, my, label,
                        ha="center", va="center",
                        fontsize=10.5, fontweight="bold",
                        fontfamily=FONT_MONO, color=ACCENT_GOLD, zorder=8,
                        bbox=dict(boxstyle="round,pad=0.35",
                                  facecolor="#1a2a1a", edgecolor=ACCENT_GOLD,
                                  linewidth=0.5, alpha=0.92))

            # Draw nodes
            for idx in range(n_states):
                cx, cy    = node_pos[idx]
                items     = list(self.states[idx])
                is_start  = (idx == 0)
                body_clr  = "#0e2040" if is_start else STATE_FILL
                edge_clr  = ACCENT_CYAN if is_start else STATE_EDGE
                lw        = 2.0 if is_start else 1.3

                # Drop shadow
                ax.add_patch(FancyBboxPatch(
                    (cx - BW/2 + 0.007, cy - BH/2 - 0.011), BW, BH,
                    boxstyle="round,pad=0.018",
                    edgecolor="none", facecolor="#06090f",
                    linewidth=0, zorder=4, alpha=0.7))

                # Main body
                ax.add_patch(FancyBboxPatch(
                    (cx - BW/2, cy - BH/2), BW, BH,
                    boxstyle="round,pad=0.018",
                    edgecolor=edge_clr, facecolor=body_clr,
                    linewidth=lw, zorder=5))

                # Header strip
                hdr_h = BH * 0.28
                ax.add_patch(FancyBboxPatch(
                    (cx - BW/2, cy + BH/2 - hdr_h), BW, hdr_h,
                    boxstyle="round,pad=0.01",
                    edgecolor="none", facecolor=edge_clr,
                    linewidth=0, zorder=6, alpha=0.22))

                # "State N" label in header
                ax.text(cx, cy + BH/2 - hdr_h / 2,
                        f"State {idx}",
                        ha="center", va="center",
                        fontsize=7, fontweight="bold",
                        fontfamily=FONT_MONO,
                        color=ACCENT_CYAN if is_start else ACCENT_BLUE,
                        zorder=7)

                # Divider line below header
                ax.plot([cx - BW/2 + 0.012, cx + BW/2 - 0.012],
                        [cy + BH/2 - hdr_h,  cy + BH/2 - hdr_h],
                        color=edge_clr, linewidth=0.6, alpha=0.5, zorder=7)

                # Production items
                body_top  = cy + BH/2 - hdr_h - 0.006
                body_bot  = cy - BH/2 + 0.010
                line_h    = 0.030
                max_lines = max(1, int((body_top - body_bot) / line_h))

                lines = []
                for item in items:
                    s = str(item)
                    s = (s.replace(" . ", "·")
                          .replace(". ", "·")
                          .replace(" .", "·"))
                    if len(s) > 17:
                        s = s[:14] + "…"
                    lines.append(s)

                hidden        = len(lines) - max_lines
                display_lines = lines[:max_lines]
                if hidden > 0:
                    display_lines[-1] = f"  +{hidden} more…"

                for li, line in enumerate(display_lines):
                    y_pos = body_top - line_h / 2 - li * line_h
                    if y_pos < body_bot:
                        break
                    ax.text(cx, y_pos, line,
                            ha="center", va="center",
                            fontsize=5.8, fontfamily=FONT_MONO,
                            color=TEXT_PRIMARY, zorder=7, clip_on=True)

            ax.axis("off")
            canvas.draw_idle()   # canvas is defined in the enclosing scope above

        # Auto-fit view
        def _fit_view():
            if not node_pos:
                ax.set_xlim(-1.5, 1.5)
                ax.set_ylim(-1.3, 1.3)
                return
            xs = [p[0] for p in node_pos.values()]
            ys = [p[1] for p in node_pos.values()]
            px = max((max(xs) - min(xs)) * 0.22, 0.5)
            py = max((max(ys) - min(ys)) * 0.22, 0.5)
            ax.set_xlim(min(xs) - px, max(xs) + px)
            ax.set_ylim(min(ys) - py, max(ys) + py)

        _fit_view()
        _draw()

        # Drag / zoom interaction
        drag = {"node": None, "last": None}

        def _hit_node(xd, yd):
            for i in range(n_states):
                cx, cy = node_pos[i]
                if abs(xd - cx) < BW/2 + 0.02 and abs(yd - cy) < BH/2 + 0.02:
                    return i
            return None

        def _on_press(event):
            if event.inaxes != ax:
                return
            if event.button == 3:       # right-click → reset view
                _fit_view()
                _draw()
                return
            drag["node"] = _hit_node(event.xdata, event.ydata)
            drag["last"] = (event.xdata, event.ydata)

        def _on_release(event):
            drag["node"] = None
            drag["last"] = None

        def _on_motion(event):
            if drag["node"] is None or event.inaxes != ax or drag["last"] is None:
                return
            dx = event.xdata - drag["last"][0]
            dy = event.ydata - drag["last"][1]
            node_pos[drag["node"]][0] += dx
            node_pos[drag["node"]][1] += dy
            drag["last"] = (event.xdata, event.ydata)
            _draw()

        def _on_scroll(event):
            if event.inaxes != ax:
                return
            factor = 0.75 if event.button == "up" else 1.33
            xl, xr_ = ax.get_xlim()
            yl, yr_ = ax.get_ylim()
            xc, yc  = event.xdata, event.ydata
            ax.set_xlim(xc + (xl  - xc) * factor, xc + (xr_ - xc) * factor)
            ax.set_ylim(yc + (yl  - yc) * factor, yc + (yr_ - yc) * factor)
            canvas.draw_idle()

        def _reset_layout():
            new_pos = nx.spring_layout(
                G, k=2.8, iterations=120,
                seed=int(np.random.randint(0, 9999)))
            for i, p in new_pos.items():
                node_pos[i] = list(p)
            _fit_view()
            _draw()

        reset_btn.configure(command=_reset_layout)

        canvas.mpl_connect("button_press_event",   _on_press)
        canvas.mpl_connect("button_release_event", _on_release)
        canvas.mpl_connect("motion_notify_event",  _on_motion)
        canvas.mpl_connect("scroll_event",         _on_scroll)

    # ── First / Follow Tab ───────────────────────────────────────────────────────
    def _create_first_follow_tab(self):
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="  ∑  First/Follow  ")

        inner = ttk.Frame(frame, padding=20)
        inner.pack(fill=tk.BOTH, expand=True)

        ttk.Label(inner, text="First & Follow Sets",
                  style="Heading.TLabel").pack(anchor="w", pady=(0, 10))

        text = tk.Text(inner, wrap=tk.WORD, font=(FONT_MONO, 10),
                       bg=BG_CARD, fg=TEXT_PRIMARY,
                       insertbackground=ACCENT_BLUE,
                       selectbackground=ACCENT_BLUE,
                       relief="flat", padx=16, pady=12)
        scroll = ttk.Scrollbar(inner, command=text.yview)
        text.configure(yscrollcommand=scroll.set)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        text.pack(fill=tk.BOTH, expand=True)

        text.tag_configure("nt",      foreground=ACCENT_GOLD,  font=(FONT_MONO, 10, "bold"))
        text.tag_configure("set_val", foreground=ACCENT_GREEN, font=(FONT_MONO, 10))
        text.tag_configure("rule",    foreground=TEXT_DIM,     font=(FONT_MONO, 10))
        text.tag_configure("sep",     foreground=BORDER,       font=(FONT_MONO, 9))

        def ins(txt, tag=None):
            text.insert(tk.END, txt, tag) if tag else text.insert(tk.END, txt)

        ins("─── Grammar Productions ──────────────────────────────────────────\n", "sep")
        for nt, prods in self.grammar.productions.items():
            if nt != self.grammar.augmented_start:
                for prod in prods:
                    ins(f"  {nt}", "nt")
                    ins("  ->  ")
                    ins(" ".join(prod) + "\n", "rule")

        ins("\n─── First Sets ───────────────────────────────────────────────────\n", "sep")
        for nt, fs in self.first.items():
            if nt != self.grammar.augmented_start:
                ins(f"  First({nt})", "nt")
                ins("  =  ")
                ins(str(sorted(fs)) + "\n", "set_val")

        ins("\n─── Follow Sets ──────────────────────────────────────────────────\n", "sep")
        for nt, fs in self.follow.items():
            if nt != self.grammar.augmented_start:
                ins(f"  Follow({nt})", "nt")
                ins("  =  ")
                ins(str(sorted(fs)) + "\n", "set_val")

        text.config(state=tk.DISABLED)

    # ── Parsing Table Tab ────────────────────────────────────────────────────────
    def _create_table_tab(self):
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="  ⊞  Parsing Table  ")

        hdr = tk.Frame(frame, bg=BG_PANEL, height=36)
        hdr.pack(fill=tk.X)
        hdr.pack_propagate(False)
        tk.Label(hdr, text="  ACTION  |  GOTO",
                 bg=BG_PANEL, fg=ACCENT_CYAN,
                 font=(FONT_MONO, 10, "bold")).pack(side=tk.LEFT, pady=8)

        tbl = ttk.Frame(frame, padding=10)
        tbl.pack(fill=tk.BOTH, expand=True)

        all_terms = [t for t in self.grammar.terminals if t != "$"] + ["$"]
        columns   = ["State"] + all_terms + self.grammar.non_terminals

        tree = ttk.Treeview(tbl, columns=columns,
                            show="headings", style="Parsing.Treeview")
        vsb  = ttk.Scrollbar(tbl, orient="vertical",   command=tree.yview)
        hsb  = ttk.Scrollbar(tbl, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        tree.grid(row=0, column=0, sticky="nswe")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        tbl.grid_rowconfigure(0, weight=1)
        tbl.grid_columnconfigure(0, weight=1)

        for col in columns:
            tree.heading(col, text=col)
            tree.column(col,
                        width=60 if col == "State" else 55,
                        anchor="center", stretch=False)

        tree.tag_configure("even", background="#141c27")
        tree.tag_configure("odd",  background=BG_CARD)

        for si in range(len(self.states)):
            row = [si]
            for term in all_terms:
                if (si, term) in self.action:
                    act, val = self.action[(si, term)]
                    if act == "shift":
                        row.append(f"s{val}")
                    elif act == "reduce":
                        row.append(f"r{val}")
                    elif act == "accept":
                        row.append("acc")
                    else:
                        row.append("")
                else:
                    row.append("")
            for nt in self.grammar.non_terminals:
                row.append(str(self.goto_table[(si, nt)])
                           if (si, nt) in self.goto_table else "")
            tree.insert("", tk.END, values=row,
                        tags=("even" if si % 2 == 0 else "odd",))

    # ── Simulation Tab ───────────────────────────────────────────────────────────
    def _create_simulation_tab(self):
        frame = ttk.Frame(self.notebook)
        self.notebook.add(frame, text="  ▷  Simulate  ")

        top = ttk.Frame(frame, padding=(16, 12))
        top.pack(fill=tk.X)

        ttk.Label(top, text="Input String:",
                  font=(FONT_MONO, 10, "bold")).pack(side=tk.LEFT)

        self._sim_input = ttk.Entry(top, font=(FONT_MONO, 11), width=38)
        self._sim_input.pack(side=tk.LEFT, padx=(8, 0), ipady=4)
        self._sim_input.bind("<Return>", lambda e: self._run_parse())

        ttk.Button(top, text="▷  Parse",
                   command=self._run_parse).pack(side=tk.LEFT, padx=10)

        self._sim_result_var = tk.StringVar()
        self._sim_result_lbl = tk.Label(top, textvariable=self._sim_result_var,
                                        bg=BG_DARK, font=(FONT_MONO, 10, "bold"))
        self._sim_result_lbl.pack(side=tk.RIGHT, padx=10)

        out_wrap = tk.Frame(frame, bg=BG_CARD)
        out_wrap.pack(fill=tk.BOTH, expand=True)

        self._sim_text = tk.Text(
            out_wrap, wrap=tk.NONE, font=(FONT_MONO, 9),
            bg=BG_CARD, fg=TEXT_PRIMARY,
            insertbackground=ACCENT_BLUE,
            selectbackground=ACCENT_BLUE,
            relief="flat", padx=12, pady=8)

        vsb = ttk.Scrollbar(out_wrap, command=self._sim_text.yview)
        hsb = ttk.Scrollbar(out_wrap, orient="horizontal",
                            command=self._sim_text.xview)
        self._sim_text.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        vsb.pack(side=tk.RIGHT,  fill=tk.Y)
        hsb.pack(side=tk.BOTTOM, fill=tk.X)
        self._sim_text.pack(fill=tk.BOTH, expand=True)

        self._sim_text.tag_configure("ok",  foreground=ACCENT_GREEN)
        self._sim_text.tag_configure("err", foreground=ACCENT_RED)
        self._sim_text.tag_configure("hdr", foreground=ACCENT_CYAN,
                                     font=(FONT_MONO, 9, "bold"))

    def _run_parse(self):
        s = self._sim_input.get()
        success, steps = self.grammar.parse(
            s, self.action, self.goto_table, self.productions_list)

        self._sim_text.config(state=tk.NORMAL)
        self._sim_text.delete("1.0", tk.END)

        result_text = "✓  ACCEPTED" if success else "✗  REJECTED"
        self._sim_result_var.set(result_text)
        self._sim_result_lbl.config(
            fg=ACCENT_GREEN if success else ACCENT_RED)

        tag = "ok" if success else "err"
        self._sim_text.insert(
            tk.END,
            f"{'─'*70}\n  Result: {result_text}\n{'─'*70}\n\n", tag)

        for step in steps:
            line_tag = ("ok"
                        if any(k in step.lower()
                               for k in ("shift", "reduce", "accept"))
                        else "err" if "error" in step.lower()
                        else None)
            self._sim_text.insert(tk.END, step + "\n", line_tag)

        self._sim_text.config(state=tk.DISABLED)


# ─── Entry Point ────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    root = tk.Tk()
    app  = SLR1GUI(root)
    root.mainloop()