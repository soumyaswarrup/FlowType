"""FlowType settings window (tkinter). Opened from the tray menu on the UI thread."""
import os
import tkinter as tk
from tkinter import messagebox, ttk

import platform_support as ps

_open = {}

RESTART_KEYS = ("hotkey_hold", "hotkey_toggle", "hotkey_learn", "hotkey_paste_last",
                "hotkey_read_aloud", "mouse_button", "device")

MODELS = [("base.en", "Fast - base.en"), ("small.en", "Balanced - small.en"),
          ("large-v3-turbo", "Most accurate - large-v3-turbo")]
TONES = [("auto", "Auto (by app)"), ("casual", "Casual"), ("professional", "Professional"),
         ("code", "Code"), ("plain", "Plain")]
GRAMMAR = [("off", "Off"), ("online", "Online (LanguageTool)"), ("offline", "Offline (needs Java 17+)")]
MOUSE = [("", "Off"), ("middle", "Middle button"), ("x1", "Back side button"), ("x2", "Forward side button")]


INK = "#282334"
DIM = "#696862"
ACCENT = "#39253c"
NAV = "#faf8f4"
LINE = "#dde0ec"


def _theme(w):
    style = ttk.Style(w)
    if "flowtype" not in style.theme_names():
        style.theme_create("flowtype", parent="clam")
    style.theme_use("flowtype")
    w.configure(bg="white")
    style.configure(".", background="white", foreground=INK, font=(ps.UI_FONT, 10))
    style.configure("Heading.TLabel", font=(ps.UI_FONT, 19, "bold"))
    style.configure("Muted.TLabel", foreground=DIM)
    style.configure("TButton", padding=(13, 8), background="#f6f1ec", borderwidth=0)
    style.map("TButton", background=[("active", "#ffebe2")])
    style.configure("Primary.TButton", foreground="white", background=ACCENT)
    style.map("Primary.TButton", background=[("disabled", "#a6a4bf"), ("active", "#96351e")])
    style.configure("Danger.TButton", foreground="#ab2544", background="#fff1f3")
    style.configure("TCheckbutton", padding=(0, 4), indicatorbackground="white")
    style.map("TCheckbutton", background=[("active", "white")])
    for name in ("TEntry", "TCombobox"):
        style.configure(name, padding=7, bordercolor=LINE, lightcolor="white", darkcolor="white")
        style.map(name, bordercolor=[("focus", ACCENT)], fieldbackground=[("readonly", "#f6f6fc")],
                  foreground=[("readonly", INK)])
    style.configure("Treeview", rowheight=max(34, int(w.winfo_fpixels("22p"))),
                    bordercolor=LINE, fieldbackground="white")
    style.map("Treeview", background=[("selected", "#ffebe2")], foreground=[("selected", "#96351e")])
    style.configure("Treeview.Heading", background="#f3f4fa", padding=7, foreground=DIM)


def open_pad(root, app):
    """Use an isolated reply queue so focus changes can never redirect a draft."""
    import queue
    import time
    from tkinter.scrolledtext import ScrolledText

    old = _open.get("pad")
    if old and old.winfo_exists():
        old.deiconify()
        old.lift()
        return
    w = _open["pad"] = tk.Toplevel(root)
    w.title("FlowType · Dictation pad")
    _theme(w)
    w.geometry("620x455")
    w.minsize(460, 340)
    box = ttk.Frame(w, padding=22)
    box.pack(fill="both", expand=True)
    ttk.Label(box, text="Dictation pad", style="Heading.TLabel").pack(anchor="w")
    ttk.Label(box, text="Local draft only. Copy the text you want to keep.",
              style="Muted.TLabel").pack(anchor="w", pady=(4, 15))
    bar = ttk.Frame(box)
    bar.pack(fill="x")
    level = ttk.Progressbar(box, maximum=100, style="Voice.Horizontal.TProgressbar")
    ttk.Style(w).configure("Voice.Horizontal.TProgressbar", background="#ed6039",
                           troughcolor="#f6eee7", thickness=5)
    level.pack(fill="x", pady=(12, 0))
    preview = ttk.Label(box, text="Press the button to record here. Global shortcuts still type in other apps.",
                        style="Muted.TLabel", width=1)
    preview.pack(fill="x", pady=(7, 0))
    draft = ScrolledText(box, font=(ps.UI_FONT, 12), height=8, width=30, undo=True,
                         bg="#faf8f4", fg=INK, padx=14, pady=14, wrap="word", relief="flat")
    draft.pack(fill="both", expand=True, pady=12)
    foot = ttk.Frame(box)
    foot.pack(fill="x")
    count = ttk.Label(foot, style="Muted.TLabel")
    count.pack(side="left")
    status = ttk.Label(bar, style="Muted.TLabel")
    status.pack(side="right")
    replies = queue.Queue()
    pending = False

    def toggle():
        nonlocal pending
        if app.recording and app.rec_source is replies:
            app._request_stop()
            return
        if pending or app.recording or app.busy or app.model is None:
            return
        app.start_recording(replies)
        pending = app.recording and app.rec_source is replies
        if not pending:
            status.configure(text="Check microphone permissions")

    def copy():
        try:
            app.pc.copy(draft.get("1.0", "end-1c"))
            status.configure(text="Copied")
        except Exception:
            status.configure(text="Clipboard unavailable")

    def tick():
        nonlocal pending
        try:
            text = replies.get_nowait()
        except queue.Empty:
            pass
        else:
            pending = False
            preview.configure(text="Record again to add another paragraph.")
            if text:
                draft.edit_separator()
                draft.insert("end", ("\n" if draft.get("1.0", "end-1c") else "") + text)
                draft.edit_separator()
                draft.see("end")
            status.configure(text="Draft ready" if text else "No transcript. Try again.")
        live = app.recording and app.rec_source is replies
        level.configure(value=min(100, app.level * 1200) if live else 0)
        if live:
            preview.configure(text=(app.preview_text or "Listening…")[-64:])
            elapsed = int(time.time() - app.rec_started)
            status.configure(text=f"Recording   {elapsed // 60:02}:{elapsed % 60:02}")
        elif pending:
            status.configure(text="Transcribing…")
            preview.configure(text="Finishing your draft on this computer…")
        elif app.model is None:
            status.configure(text=app.status)
        elif status.cget("text") in ("", "Loading speech model..."):
            status.configure(text="Ready")
        ready = not pending and not app.recording and not app.busy and app.model is not None
        button.configure(text="Stop recording" if live else "Start dictation",
                         state="normal" if live or ready else "disabled")
        words = len(draft.get("1.0", "end-1c").split())
        count.configure(text=f"{words} word" + ("" if words == 1 else "s"))
        copy_btn.configure(state="normal" if words else "disabled")
        w.after(250, tick)

    def close():
        if pending:
            if app.recording and app.rec_source is replies:
                app._request_stop()
            status.configure(text="Finishing recording…")
            return
        if draft.get("1.0", "end-1c").strip() and not messagebox.askyesno(
                "Close draft", "Discard this draft? It won't be saved in history.", parent=w):
            return
        _open.pop("pad", None)
        w.destroy()

    button = ttk.Button(bar, text="Start dictation", style="Primary.TButton", command=toggle)
    button.pack(side="left")
    copy_btn = ttk.Button(foot, text="Copy draft", command=copy)
    copy_btn.pack(side="right")
    w.protocol("WM_DELETE_WINDOW", close)
    w.bind("<Escape>", lambda _: close())
    tick()


def _home(parent, app, path):
    import datetime
    import textproc

    stats = ttk.Frame(parent)
    stats.pack(fill="x", pady=(0, 20))
    values = []
    for i, title in enumerate(("Words", "Dictations", "Words / min", "Est. time saved")):
        stats.columnconfigure(i, weight=1, uniform="stats")
        if i:
            tk.Frame(stats, bg=LINE, width=1).grid(row=0, column=i, rowspan=2, sticky="nsw")
        value = ttk.Label(stats, font=(ps.UI_FONT, 17, "bold"))
        value.grid(row=0, column=i, sticky="w", padx=(12 if i else 0, 0))
        ttk.Label(stats, text=title, style="Muted.TLabel").grid(row=1, column=i, sticky="w", padx=(12 if i else 0, 0))
        values.append(value)

    tint = "#fff0dd"
    banner = tk.Frame(parent, bg=tint, padx=18, pady=15)
    banner.pack(fill="x")
    wave = tk.Canvas(banner, width=92, height=56, bg=tint, highlightthickness=0)
    wave.pack(side="right")
    for i, height in enumerate((3, 6, 11, 6, 14, 23, 16, 8, 13, 19, 10, 5, 3)):
        x = 4 + i * 7
        wave.create_line(x, 28-height, x, 28+height, width=4, capstyle="round", fill="#eb553a")
    hotkey = app.cfg.get("hotkey_hold", "ctrl+alt").title().replace("+", " + ")
    if ps.IS_MAC:
        hotkey = hotkey.replace("Alt", "Option").replace("Ctrl", "Control")
    tk.Label(banner, text=f"Hold {hotkey} to talk", font=(ps.UI_FONT, 13, "bold"),
             bg=tint, fg=INK).pack(anchor="w")
    tk.Label(banner, text="Click a text field, speak, then release to insert.",
             font=(ps.UI_FONT, 10), bg=tint, fg="#504669").pack(anchor="w", pady=(5, 0))
    actions = ttk.Frame(parent)
    actions.pack(fill="x", pady=(14, 0))
    ttk.Button(actions, text="Open dictation pad", style="Primary.TButton",
               command=lambda: open_pad(parent.winfo_toplevel().master, app)).pack(side="left")
    ttk.Button(actions, text="Transcribe file", command=app.transcribe_file).pack(side="left", padx=8)
    engine = ttk.Label(actions, style="Muted.TLabel")
    engine.pack(side="right")

    def show_engine():
        if parent.winfo_ismapped():
            label = "Recording" if app.recording else "Transcribing" if app.busy else (
                "Ready" if app.model is not None else "Check model" if app.model_ready.is_set() else "Loading model…")
            engine.configure(text=label)
        parent.after(800, show_engine)

    show_engine()
    header = ttk.Frame(parent)
    header.pack(fill="x", pady=(22, 6))
    ttk.Label(header, text="Recent dictations", font=(ps.UI_FONT, 12, "bold")).pack(side="left")
    ttk.Button(header, text="Search history", command=lambda: open_history(parent.winfo_toplevel().master, app, path)).pack(side="right")
    feed = ttk.Frame(parent)
    feed.pack(fill="both", expand=True)

    def copy(button, text):
        try:
            app.pc.copy(text)
            button.configure(text="Copied")
        except Exception:
            button.configure(text="Retry")
        parent.after(1600, lambda: button.configure(text="Copy") if button.winfo_exists() else None)

    def refresh():
        for child in feed.winfo_children():
            child.destroy()
        try:
            data = textproc.compute_stats(path)
            rows = recent_history(path, 3)
        except OSError:
            for value in values:
                value.configure(text="—")
            ttk.Label(feed, text="Could not read local history.").pack(anchor="w")
            return
        for label, value in zip(values, (f"{data['words']:,}", str(data["sessions"]),
                                         str(data["wpm"]) if data["wpm"] is not None else "—",
                                         f"{data['saved_min']:.0f} min")):
            label.configure(text=value)
        if not rows:
            prompt = "Your first saved dictation will appear here." if app.cfg.get("save_history", True) else "History is off. You can change this in Privacy."
            ttk.Label(feed, text=prompt, style="Muted.TLabel").pack(anchor="w", pady=16)
        for row in rows:
            tk.Frame(feed, height=1, bg=LINE).pack(fill="x")
            item = ttk.Frame(feed, padding=(0, 10))
            item.pack(fill="x")
            stamp = row["time"][:10]
            if stamp == datetime.date.today().isoformat():
                stamp = row["time"][11:16]
            ttk.Label(item, text=stamp, width=11, style="Muted.TLabel").pack(side="left")
            button = ttk.Button(item, text="Copy", width=6)
            button.configure(command=lambda b=button, v=row["text"]: copy(b, v))
            button.pack(side="right")
            text = " ".join(row["text"].split())
            ttk.Label(item, text=text[:44] + ("…" if len(text) > 44 else ""), width=1).pack(
                side="left", fill="x", expand=True, padx=(0, 8))

    parent.bind("<Map>", lambda _: refresh())
    parent.winfo_toplevel().bind("<<RefreshHome>>", lambda _: refresh() if parent.winfo_ismapped() else None)


def _sidebar(w, app, path, version):
    rail = tk.Frame(w, bg=NAV, padx=14, pady=22)
    rail.pack(side="left", fill="y")
    brand = tk.Frame(rail, bg=NAV)
    brand.pack(anchor="w", padx=10, pady=(0, 26))
    from PIL import ImageTk
    import branding
    brand.icon = ImageTk.PhotoImage(branding.mark(36), master=w)
    tk.Label(brand, image=brand.icon, bg=NAV).pack(side="left")
    if ps.IS_WIN:
        w.iconphoto(False, brand.icon)
    tk.Label(brand, text="FlowType", bg=NAV, fg=INK,
             font=(ps.UI_FONT, 14, "bold")).pack(side="left", padx=7)
    tk.Label(rail, text=f"v{version}", bg=NAV, fg="#716e66",
             font=(ps.UI_FONT, 9)).pack(side="bottom", anchor="w", padx=14)
    main = ttk.Frame(w)
    main.pack(fill="both", expand=True)
    stack = ttk.Frame(main, padding=(28, 24, 28, 8))
    stack.pack(fill="both", expand=True)
    stack.columnconfigure(0, weight=1)
    stack.rowconfigure(0, weight=1)
    sections = {}

    def nav(label, action):
        btn = tk.Button(rail, text=label, command=action, anchor="w", width=15, padx=14, pady=10,
                        font=(ps.UI_FONT, 10), bg=NAV, fg="#575550", activebackground="#e9e7e1",
                        activeforeground=INK, relief="flat", borderwidth=0, highlightthickness=1,
                        highlightbackground=NAV, highlightcolor="#ff653b", cursor="hand2")
        btn.pack(fill="x", pady=2)
        return btn

    def select(name):
        if hasattr(main, "footer"):
            if name == "Home":
                main.footer.pack_forget()
            else:
                main.footer.pack(side="bottom", fill="x", before=stack)
        for key, (button, frame) in sections.items():
            button.configure(bg="#ffded0" if key == name else NAV, fg=INK if key == name else "#575550")
            if key == name:
                frame.grid()
            else:
                frame.grid_remove()

    def page(name, description):
        frame = ttk.Frame(stack)
        frame.grid(row=0, column=0, sticky="nsew")
        ttk.Label(frame, text=name, style="Heading.TLabel").pack(anchor="w")
        ttk.Label(frame, text=description, style="Muted.TLabel", wraplength=490).pack(anchor="w", pady=(5, 20))
        content = ttk.Frame(frame)
        content.pack(fill="both", expand=True)
        sections[name] = (nav(name, lambda: select(name)), frame)
        return content

    home = page("Home", "Your last 7 days of saved dictation")
    _home(home, app, path)
    pages = [page(*item) for item in (
        ("Dictation", "Choose how FlowType listens, formats and inserts your words."),
        ("Styles", "Preview local tone changes before grammar or email formatting."),
        ("Shortcuts", "Use + between keys. Restart FlowType to apply shortcut changes."),
        ("Snippets", "Create reusable replies. Apply edits, then choose Save changes."),
        ("Dictionary", "Teach FlowType your names, acronyms and preferred spellings."),
        ("Privacy", "Control where dictation pauses and what stays on this device."),
        ("About", "Your version, activity and speech engine status."))]
    tk.Frame(rail, height=1, bg="#dedbd4").pack(fill="x", pady=12, padx=10)
    nav("Open history", lambda: open_history(w.master, app, path))
    select("Home")
    return main, pages


def _combo(parent, choices, current):
    labels = [lbl for _, lbl in choices]
    var = tk.StringVar(value=next((lbl for val, lbl in choices if val == current), labels[0]))
    box = ttk.Combobox(parent, textvariable=var, values=labels, state="readonly", width=34)
    return box, lambda: next(val for val, lbl in choices if lbl == var.get())


def _text(parent, value, height=10):
    frame = ttk.Frame(parent)
    t = tk.Text(frame, height=height, width=44, wrap="char", bg="#f8f9fd", fg=INK, relief="flat", padx=12, pady=10,
                highlightthickness=1, highlightbackground=LINE, highlightcolor=ACCENT, font=(ps.UI_FONT, 10), undo=True)
    sb = ttk.Scrollbar(frame, command=t.yview)
    t.configure(yscrollcommand=sb.set)
    t.pack(side="left", fill="both", expand=True)
    sb.pack(side="right", fill="y")
    t.insert("1.0", value)
    return frame, lambda: t.get("1.0", "end").strip()


def _styles(parent, cfg, tone):
    import textproc as tp

    choices = [("professional", "Formal"), ("casual", "Casual"), ("plain", "Plain")]
    saved = cfg.get("app_styles") or {}
    sample = tk.StringVar(parent, value="Hey I'm gonna send you the report.")
    ttk.Label(parent, text="Try a sentence", font=(ps.UI_FONT, 11, "bold")).pack(anchor="w")
    ttk.Entry(parent, textvariable=sample).pack(fill="x", pady=(6, 14))
    rows = {}
    for key, label in (("chat", "Personal chats"), ("work", "Work chats"), ("email", "Email"),
                       ("doc", "Documents"), ("other", "Other apps")):
        tk.Frame(parent, bg=LINE, height=1).pack(fill="x")
        row = ttk.Frame(parent, padding=(0, 7))
        row.pack(fill="x")
        box, get = _combo(row, choices, saved.get(key, tp.STYLE_DEFAULTS[key]))
        box.configure(width=12)
        box.pack(side="right", padx=(10, 0))
        ttk.Label(row, text=label, font=(ps.UI_FONT, 10, "bold")).pack(anchor="w")
        preview = ttk.Label(row, style="Muted.TLabel", width=1)
        preview.pack(fill="x")
        rows[key] = (box, get, preview)

    notice = ttk.Label(parent, style="Muted.TLabel", wraplength=475)
    notice.pack(anchor="w", pady=10)

    def render(*_):
        for box, get, preview in rows.values():
            preview.configure(text=tp.style_text(sample.get()[:240], get()))
        notice.configure(text="Auto tone uses these styles. Code editors keep code formatting."
                         if tone() == "auto" else "To use these styles, choose Auto under Dictation → Tone.")

    for box, _, _ in rows.values():
        box.bind("<<ComboboxSelected>>", render)
    sample.trace_add("write", render)
    parent.bind("<Map>", render)
    return lambda: {key: get() for key, (_, get, _) in rows.items()}


def _snippets(parent, saved):
    import textproc as tp
    from tkinter.scrolledtext import ScrolledText

    items = dict(saved or {})
    search = tk.StringVar(parent)
    bar = ttk.Frame(parent)
    bar.pack(fill="x")
    ttk.Button(bar, text="+ New snippet", style="Primary.TButton",
               command=lambda: edit(None)).pack(side="right", padx=(10, 0))
    ttk.Label(bar, text="Search").pack(side="left", padx=(0, 8))
    ttk.Entry(bar, textvariable=search).pack(fill="x", expand=True)
    footer = ttk.Frame(parent)
    footer.pack(side="bottom", fill="x")
    listing = ttk.Frame(parent)
    listing.pack(fill="both", expand=True, pady=12)
    table = ttk.Treeview(listing, columns=("trigger", "body"), show="headings", selectmode="browse")
    table.heading("trigger", text="Say “insert…”")
    table.heading("body", text="Expansion")
    table.column("trigger", width=155, stretch=False)
    table.column("body", width=210)
    scroll = ttk.Scrollbar(listing, command=table.yview)
    scroll.pack(side="right", fill="y")
    table.configure(yscrollcommand=scroll.set)
    table.pack(fill="both", expand=True)
    count = ttk.Label(footer, style="Muted.TLabel")
    count.pack(side="left")
    names = []

    def refresh(*_):
        query = search.get().strip().casefold()
        table.delete(*table.get_children())
        names[:] = [k for k in sorted(items, key=str.casefold)
                    if query in k.casefold() or query in items[k].casefold()]
        for i, key in enumerate(names):
            table.insert("", "end", iid=str(i), values=(key, " ".join(items[key].split())))
        count.configure(text=f"{len(names)} of {len(items)} snippets")
        for btn in (remove, change):
            btn.configure(state="normal" if names else "disabled")
        if names:
            table.selection_set("0")

    def selected():
        return names[int(table.selection()[0])] if table.selection() else None

    def delete():
        key = selected()
        if key and messagebox.askyesno("Delete snippet", f'Remove “{key}”?', parent=parent):
            del items[key]
            refresh()

    def edit(key):
        dialog = tk.Toplevel(parent)
        dialog.title("Edit snippet" if key else "New snippet")
        dialog.transient(parent.winfo_toplevel())
        dialog.grab_set()
        panel = ttk.Frame(dialog, padding=22)
        panel.pack(fill="both", expand=True)
        ttk.Label(panel, text="Spoken name", font=(ps.UI_FONT, 11, "bold")).pack(anchor="w")
        name = tk.StringVar(dialog, value=key or "")
        entry = ttk.Entry(panel, textvariable=name)
        entry.pack(fill="x", pady=6)
        entry.focus_set()
        hint = ttk.Label(panel, style="Muted.TLabel", wraplength=390)
        hint.pack(anchor="w", pady=(0, 12))

        def example(*_):
            hint.configure(text="Say “insert " + (name.get().strip() or "my signature") + "”")

        name.trace_add("write", example)
        example()
        ttk.Label(panel, text="Text to insert", font=(ps.UI_FONT, 11, "bold")).pack(anchor="w")
        body = ScrolledText(panel, width=46, height=8, wrap="word", font=(ps.UI_FONT, 11),
                            bg="#f7f6f2", fg=INK, padx=10, pady=10, relief="flat", undo=True)
        body.pack(fill="both", expand=True, pady=10)
        body.insert("1.0", items.get(key, ""))

        def apply():
            trigger = name.get().strip()
            value = body.get("1.0", "end-1c")
            if not tp._norm(trigger) or not value.strip():
                messagebox.showerror("Snippet", "Enter a spoken name and some text.", parent=dialog)
                return
            if any(k != key and tp._norm(k) == tp._norm(trigger) for k in items):
                messagebox.showerror("Snippet", "That spoken name is already in use.", parent=dialog)
                return
            items.pop(key, None)
            items[trigger] = value
            search.set("")
            index = str(names.index(trigger))
            table.selection_set(index)
            table.see(index)
            dialog.destroy()

        ttk.Button(panel, text="Apply", style="Primary.TButton", command=apply).pack(side="right")
        ttk.Button(panel, text="Cancel", command=dialog.destroy).pack(side="right", padx=8)
        dialog.bind("<Escape>", lambda _: dialog.destroy())

    change = ttk.Button(footer, text="Edit", command=lambda: edit(selected()))
    change.pack(side="right")
    remove = ttk.Button(footer, text="Delete", style="Danger.TButton", command=delete)
    remove.pack(side="right", padx=8)
    table.bind("<Double-1>", lambda e: edit(selected()) if table.identify_row(e.y) else None)
    search.trace_add("write", refresh)
    refresh()
    return lambda: dict(items)


def open_settings(root, app, save_settings, history_path, privacy_path, version):
    if _open.get("w") is not None:
        try:
            _open["w"].deiconify()
            _open["w"].lift()
            _open["w"].focus_force()
            return
        except tk.TclError:
            pass
    cfg = app.cfg
    w = tk.Toplevel(root)
    _open["w"] = w
    w.title("FlowType")
    w.attributes("-topmost", True)
    w.after(400, lambda: w.attributes("-topmost", False))
    _theme(w)
    scale = max(1, w.winfo_fpixels("1i") / 96)
    width = min(int(910 * scale), w.winfo_screenwidth() - 30)
    height = min(int(715 * scale), w.winfo_screenheight() - 70)
    w.geometry(f"{width}x{height}")
    w.minsize(min(width, 780), min(height, 610))
    try:
        ico = os.path.join(os.path.dirname(os.path.abspath(__file__)), "flowtype.ico")
        if ps.IS_WIN and os.path.exists(ico):
            w.iconbitmap(ico)
    except Exception:
        pass

    main, (g, styles, shortcuts, s, wd, pv, ab) = _sidebar(w, app, history_path, version)
    getters = {}
    row = 0

    def label(parent, text, r, **kw):
        ttk.Label(parent, text=text).grid(row=r, column=0, sticky="w", pady=4, padx=(0, 12), **kw)

    for key, text, default in (("hotkey_hold", "Hold to talk", "ctrl+alt"),
                               ("hotkey_toggle", "Hands-free on / off", "ctrl+shift+space"),
                               ("hotkey_paste_last", "Paste last dictation", "ctrl+alt+v"),
                               ("hotkey_read_aloud", "Read selection aloud", "ctrl+alt+r"),
                               ("hotkey_learn", "Learn selected word", "ctrl+alt+d")):
        label(shortcuts, text, row)
        var = tk.StringVar(value=cfg.get(key, default))
        ttk.Entry(shortcuts, textvariable=var, width=36).grid(row=row, column=1, sticky="w")
        getters[key] = (lambda v=var: v.get().strip().lower())
        row += 1

    row = 0
    for key, text, choices, current in (
            ("model", "Speed vs accuracy", MODELS + ([(cfg.get("model"), cfg.get("model"))]
                                                     if cfg.get("model") not in dict(MODELS) else []), cfg.get("model")),
            ("tone", "Tone", TONES, app.tone_setting()),
            ("_grammar", "Grammar check", GRAMMAR, app.grammar_state()),
            ("mouse_button", "Mouse / foot pedal (hold)", MOUSE, cfg.get("mouse_button") or "")):
        label(g, text, row)
        box, get = _combo(g, choices, current)
        box.grid(row=row, column=1, sticky="w")
        getters[key] = get
        row += 1

    checks = ttk.Frame(g)
    checks.grid(row=row, column=0, columnspan=2, sticky="w", pady=(10, 0))
    for i, (key, text, default) in enumerate((
            ("voice_commands", "Voice commands for lists, line breaks and literal text", True),
            ("spoken_punctuation", 'Spoken punctuation ("comma", "new line")', False),
            ("live_preview", "Live preview while talking", True),
            ("email_format", "Email formatting in Gmail / Outlook", True),
            ("auto_send", "Auto-send (press Enter after each message)", False),
            ("sounds", "Start / stop sounds", True),
            ("show_overlay", "Show the floating pill", True))):
        var = tk.BooleanVar(value=bool(cfg.get(key, default)))
        ttk.Checkbutton(checks, text=text, variable=var).grid(row=i, column=0, sticky="w", padx=(0, 18), pady=2)
        getters[key] = (lambda v=var: bool(v.get()))

    getters["app_styles"] = _styles(styles, cfg, getters["tone"])
    getters["snippets"] = _snippets(s, cfg.get("snippets"))

    # ---------------------------------------------------------- Words
    ttk.Label(wd, text="Names and terms FlowType should know (one per line):").pack(anchor="w")
    f, get_dict = _text(wd, "\n".join(cfg.get("dictionary") or []), 6)
    f.pack(fill="both", expand=True, pady=(2, 10))
    ttk.Label(wd, text="Always replace (one per line):  heard -> wanted").pack(anchor="w")
    f, get_repl = _text(wd, "\n".join(f"{k} -> {v}" for k, v in (cfg.get("replacements") or {}).items()), 6)
    f.pack(fill="both", expand=True, pady=(2, 0))
    getters["dictionary"] = lambda: [x.strip() for x in get_dict().splitlines() if x.strip()]

    def parse_repl():
        out = {}
        for line in get_repl().splitlines():
            if "->" in line:
                a, b = line.split("->", 1)
                if a.strip() and b.strip():
                    out[a.strip().lower()] = b.strip()
        return out
    getters["replacements"] = parse_repl

    # ---------------------------------------------------------- Privacy
    ttk.Label(pv, text="Pause FlowType when the window title contains (one per line) - "
                       "for password managers, banking and other sensitive apps:", wraplength=520).pack(anchor="w")
    f, get_pause = _text(pv, "\n".join(cfg.get("pause_in_apps") or []), 7)
    f.pack(fill="both", expand=True, pady=(2, 10))
    getters["pause_in_apps"] = lambda: [x.strip().lower() for x in get_pause().splitlines() if x.strip()]
    for key, text, default in (("save_history", "Keep a history of what I dictated (on this computer only)", True),
                               ("check_updates", "Check GitHub for new versions", True)):
        var = tk.BooleanVar(value=bool(cfg.get(key, default)))
        ttk.Checkbutton(pv, text=text, variable=var).pack(anchor="w", pady=2)
        getters[key] = (lambda v=var: bool(v.get()))
    btns = ttk.Frame(pv)
    btns.pack(anchor="w", pady=(8, 0))

    def clear_history():
        if messagebox.askyesno("FlowType", "Delete your dictation history? This can't be undone.", parent=w):
            try:
                os.remove(history_path)
            except FileNotFoundError:
                pass
            history = _open.get("history")
            if history and history.winfo_exists():
                history.destroy()
            w.event_generate("<<RefreshHome>>")
            app.ui.put(("info", "History deleted"))
    ttk.Button(btns, text="Delete history", style="Danger.TButton", command=clear_history).pack(side="left")
    ttk.Button(btns, text="Privacy policy", command=lambda: ps.open_path(privacy_path)
               if os.path.exists(privacy_path) else ps.open_path("https://github.com/soumyaswarrup/FlowType/blob/main/PRIVACY.md")
               ).pack(side="left", padx=8)

    # ---------------------------------------------------------- About
    ttk.Label(ab, text=f"FlowType {version}", font=(ps.UI_FONT_BOLD, 15)).pack(anchor="w")
    ttk.Label(ab, text="Free, open-source voice typing. Speech recognition runs on your computer.").pack(anchor="w", pady=(4, 10))
    ttk.Label(ab, text=app.stats_text()).pack(anchor="w")
    ttk.Label(ab, text=app.status).pack(anchor="w", pady=(2, 10))
    ttk.Button(ab, text="Open GitHub page", command=lambda: ps.open_path("https://github.com/soumyaswarrup/FlowType")).pack(anchor="w")

    # ---------------------------------------------------------- buttons
    bar = ttk.Frame(main, padding=(28, 12, 28, 20))
    main.footer = bar
    ttk.Label(bar, text="Changes apply across all sections", style="Muted.TLabel").pack(side="left")

    def close():
        _open["w"] = None
        w.destroy()

    def save():
        try:
            new = {k: get() for k, get in getters.items()}
        except Exception as e:
            messagebox.showerror("FlowType", f"Could not read a setting: {e}", parent=w)
            return
        grammar = new.pop("_grammar")
        new_model = new.pop("model")
        new_tone = new.pop("tone")
        for key in ("hotkey_hold", "hotkey_toggle", "hotkey_paste_last", "hotkey_read_aloud", "hotkey_learn"):
            if not new[key] and key != "hotkey_paste_last" and key != "hotkey_read_aloud":
                messagebox.showerror("FlowType", "Hotkeys can't be empty.", parent=w)
                return
        need_restart = any(new.get(k) != cfg.get(k) for k in RESTART_KEYS if k in new)
        save_settings(new)
        cfg.update(new)
        if new_tone != app.tone_setting():
            app.set_tone(new_tone)
        if grammar != app.grammar_state():
            app.set_grammar(grammar)
        if new_model != cfg.get("model"):
            app.set_model(new_model)
        app.update_tray()
        close()
        if need_restart:
            if messagebox.askyesno("FlowType", "Restart FlowType now to use the new hotkeys / mouse button?"):
                app.restart()
        else:
            app.ui.put(("info", "Settings saved"))

    ttk.Button(bar, text="Save changes", style="Primary.TButton", command=save).pack(side="right")
    ttk.Button(bar, text="Cancel", command=close).pack(side="right", padx=8)
    w.protocol("WM_DELETE_WINDOW", close)
    w.bind("<Escape>", lambda e: close())


def recent_history(path, limit=500):
    """Read recent valid records, including history from older versions."""
    import json
    from collections import deque
    rows = deque(maxlen=limit)
    try:
        with open(path, encoding="utf-8", errors="replace") as stream:
            for line in stream:
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                if isinstance(row, dict) and isinstance(row.get("text"), str) and row["text"]:
                    rows.append({key: str(row.get(key) or "") for key in ("time", "app", "raw", "text")})
    except FileNotFoundError:
        pass
    return list(reversed(rows))


def open_history(root, app, path):
    from tkinter.scrolledtext import ScrolledText
    old = _open.get("history")
    if old and old.winfo_exists():
        old.destroy()
    w = _open["history"] = tk.Toplevel(root)
    w.title("FlowType · Dictation history")
    _theme(w)
    w.geometry("780x620")
    w.minsize(520, 400)
    w.bind("<Escape>", lambda _: w.destroy())
    body = ttk.Frame(w, padding=16)
    body.pack(fill="both", expand=True)
    ttk.Label(body, text="Dictation history", style="Heading.TLabel").pack(anchor="w")
    ttk.Label(body, style="Muted.TLabel", text="Search the latest 500 entries by app, original words or final text.").pack(anchor="w")
    bar = ttk.Frame(body)
    bar.pack(fill="x", pady=10)
    term = tk.StringVar(master=w)
    search = ttk.Entry(bar, textvariable=term)
    search.pack(side="left", fill="x", expand=True)
    search.focus_set()
    rows = []
    visible = []
    table = ttk.Treeview(body, columns=("time", "text"), show="headings", height=8, selectmode="browse")
    table.heading("time", text="Recorded")
    table.heading("text", text="Final text")
    table.column("time", width=155, stretch=False)
    scroll = ttk.Scrollbar(body, command=table.yview)
    table.configure(yscrollcommand=scroll.set)
    results = ttk.Frame(body)
    results.pack(fill="both", expand=True)
    scroll.pack(in_=results, side="right", fill="y")
    table.pack(in_=results, fill="both", expand=True)
    actions = ttk.Frame(body)
    actions.pack(fill="x", pady=8)
    original = tk.BooleanVar(master=w)
    status = ttk.Label(actions)
    status.pack(side="right")
    preview = ScrolledText(body, height=7, wrap="word", bg="#f6f7fc", fg=INK, relief="flat", font=(ps.UI_FONT, 11), padx=10, pady=8, state="disabled")
    preview.pack(fill="both", expand=True)

    def show(*_):
        selected = table.selection()
        value = ""
        if selected:
            row = visible[int(selected[0])]
            value = row["raw"] if original.get() else row["text"]
        preview.configure(state="normal")
        preview.delete("1.0", "end")
        preview.insert("1.0", value)
        preview.configure(state="disabled")
        copy_button.configure(state="normal" if value else "disabled")
        status.configure(text=f"{len(visible)} matches" if rows else "No saved dictations")

    def copy():
        try:
            app.pc.copy(preview.get("1.0", "end-1c"))
            status.configure(text="Copied")
        except Exception:
            status.configure(text="Clipboard unavailable")

    def filter_rows(*_):
        query = term.get().strip().casefold()
        table.delete(*table.get_children())
        visible[:] = [r for r in rows if any(query in v.casefold() for v in r.values())]
        for index, row in enumerate(visible):
            table.insert("", "end", iid=str(index), values=(
                row["time"][:16].replace("T", " "), " ".join(row["text"][:160].split())))
        if visible:
            table.selection_set("0")
        show()

    def refresh():
        try:
            rows[:] = recent_history(path)
        except OSError:
            messagebox.showerror("FlowType", "Could not read history.", parent=w)
            rows.clear()
        filter_rows()

    ttk.Button(bar, text="Refresh", command=refresh).pack(side="right", padx=(8, 0))
    copy_button = ttk.Button(actions, text="Copy text", style="Primary.TButton", command=copy)
    copy_button.pack(side="left")
    ttk.Checkbutton(actions, text="Show original", variable=original, command=show).pack(side="left", padx=12)
    table.bind("<<TreeviewSelect>>", show)
    term.trace_add("write", filter_rows)
    refresh()
