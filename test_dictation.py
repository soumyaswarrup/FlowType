import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

import flowtype
import settings_window
import textproc as tp


class DictationTests(unittest.TestCase):
    def test_literal_never_sends(self):
        app = Mock(cfg={"auto_send": True, "cleanup": "llm"})
        app.jobs.get.side_effect = [([0], "Gmail", "dictation"), StopIteration]
        app.transcribe_local.return_value = "Literal text, send it"
        with self.assertRaises(StopIteration):
            flowtype.App.worker(app)
        app.type_text.assert_called_once_with("send it", sending=True)
        app.press_enter.assert_not_called()
        self.assertEqual(app.last_typed, "send it")

    def test_lists(self):
        for kind, first, second in [("checklist", "- [ ]", "- [ ]"),
                                    ("bullet list", "•", "•"), ("numbered list", "1.", "2.")]:
            self.assertEqual(tp.local_dictation(kind + ": call Dev. Next item, email IT."),
                             f"{first} call Dev\n{second} email IT")

    def test_ordinary_speech(self):
        for phrase in ("my checklist", "checklist for today", "bullet list A next item",
                       "let's discuss the next item", "literal text"):
            self.assertIsNone(tp.local_dictation(phrase))

    def test_multilingual_snippets(self):
        names = {"नाम": "name", "पता": "address", "ନାମ": "Odia", "café": "coffee"}
        for key, value in names.items():
            self.assertEqual(tp.find_snippet("Insert my " + key + ".", names), value)
        self.assertIsNone(tp.find_snippet("insert घर", names))

    def test_ambiguous_snippets(self):
        self.assertIsNone(tp.find_snippet("insert abc", {"abc": "A", "a.bc": "B"}))
        self.assertIsNone(tp.find_snippet("insert work mail", {"work mail1": "A", "work mail2": "B"}))
        self.assertEqual(tp.find_snippet("insert signatre", {"signature": "Sam"}), "Sam")

    def test_windows_path(self):
        path = r"C:\Users\Dev\notes"
        self.assertEqual(tp.apply_replacements("folder", {"folder": path}), path)

    def test_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "history.jsonl"
            self.assertEqual(settings_window.recent_history(path), [])
            path.write_text('{"text":"old"}\nnull\n{"text":"new"}\n{"text":"last"}\n{', encoding="utf8")
            self.assertEqual([r["text"] for r in settings_window.recent_history(path, 2)], ["last", "new"])

    @unittest.skipUnless(os.environ.get("DISPLAY"), "needs a display")
    def test_history_window(self):
        import tkinter as tk
        from tkinter import ttk
        root = tk.Tk()
        self.addCleanup(root.destroy)
        root.withdraw()
        app = Mock()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "history.jsonl"
            path.write_text('{"text":"One","raw":"first"}\n{"text":"Two"}\n')
            settings_window.open_history(root, app, path)
            root.update()
            window = settings_window._open["history"]

            def children(widget):
                for child in widget.winfo_children():
                    yield child
                    yield from children(child)

            widgets = list(children(window))
            search = next(x for x in widgets if isinstance(x, ttk.Entry))
            search.insert(0, "first")
            next(x for x in widgets if isinstance(x, ttk.Button) and x["text"] == "Refresh").invoke()
            copy = next(x for x in widgets if isinstance(x, ttk.Button) and x["text"] == "Copy text")
            copy.invoke()
            app.pc.copy.assert_called_with("One")
            next(x for x in widgets if isinstance(x, ttk.Checkbutton)).invoke()
            copy.invoke()
            app.pc.copy.assert_called_with("first")

    @unittest.skipUnless(os.environ.get("DISPLAY"), "needs a display")
    def test_settings_navigation(self):
        import tkinter as tk
        root = tk.Tk()
        self.addCleanup(root.destroy)
        root.withdraw()
        app = Mock(cfg={"model": "small.en"}, status="Ready")
        app.tone_setting.return_value = "auto"
        app.grammar_state.return_value = "off"
        app.stats_text.return_value = "This week"
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = Path(tmp.name) / "history.jsonl"
        path.write_text('{"text":"First dictation"}\n', encoding="utf8")
        settings_window.open_settings(root, app, Mock(), path, "PRIVACY.md", "test")
        root.update()
        window = settings_window._open["w"]
        rail, main = window.winfo_children()
        stack = main.winfo_children()[0]
        buttons = [b for b in rail.winfo_children() if isinstance(b, tk.Button)]
        self.assertEqual(len(buttons), 9)
        from tkinter import ttk

        def copies(widget):
            for child in widget.winfo_children():
                if isinstance(child, ttk.Button) and child["text"] == "Copy":
                    yield child
                yield from copies(child)

        next(copies(stack)).invoke()
        app.pc.copy.assert_called_with("First dictation")
        path.unlink()
        window.event_generate("<<RefreshHome>>")
        root.update()
        self.assertFalse(list(copies(stack)))
        for button in buttons[:-1]:
            button.invoke()
            root.update()
            pages = [f for f in stack.winfo_children() if f.winfo_ismapped()]
            self.assertEqual(len(pages), 1)
            self.assertEqual(pages[0].winfo_children()[0]["text"], button["text"])

    def test_app_styles(self):
        styles = {"work": "professional", "chat": "plain", "doc": "casual", "email": "plain"}
        for title, expected in [("Slack", "professional"), ("Microsoft Teams", "professional"),
                                ("WhatsApp", "plain"), ("Notion", "casual"), ("Gmail", "plain"),
                                ("Visual Studio Code", "code")]:
            self.assertEqual(tp.choose_tone("auto", title, styles), expected)
        self.assertEqual(tp.choose_tone("casual", "Slack", styles), "casual")
        self.assertEqual(tp.choose_tone("auto", "Slack"), "casual")
        self.assertEqual(tp.style_text("I'm gonna go", "professional"), "I am going to go.")
        self.assertEqual(tp.style_text("See you.", "casual"), "See you")

    def test_snippets_persist_without_resurrecting_defaults(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp, patch.object(flowtype, "CONFIG_PATH", Path(tmp)/"config.json"):
            for snippets in ({"reply": "First line\nSecond line = 2"}, {}):
                flowtype.save_settings({"snippets": snippets})
                self.assertEqual(flowtype.load_config()["snippets"], snippets)

    def test_output_speed(self):
        import json
        from datetime import datetime
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"history.jsonl"
            self.assertIsNone(tp.compute_stats(path)["wpm"])
            path.write_text("".join(json.dumps(dict(time=datetime.now().isoformat(), text=text, seconds=secs))
                                    + "\n" for text, secs in [("one two", 1), ("three", 2), ("untimed", 0)]))
            self.assertEqual(tp.compute_stats(path)["wpm"], 60)

    @unittest.skipUnless(os.environ.get("DISPLAY"), "needs a display")
    def test_snippet_editor(self):
        import tkinter as tk
        from tkinter import ttk
        root = tk.Tk()
        self.addCleanup(root.destroy)
        settings_window._theme(root)
        get = settings_window._snippets(root, {})
        root.update()

        def widgets(parent):
            for child in parent.winfo_children():
                yield child
                yield from widgets(child)

        def press(label):
            next(w for w in widgets(root) if isinstance(w, ttk.Button) and w["text"] == label).invoke()
            root.update()

        press("+ New snippet")
        dialog = next(w for w in widgets(root) if isinstance(w, tk.Toplevel))
        next(w for w in widgets(dialog) if isinstance(w, ttk.Entry)).insert(0, "reply")
        next(w for w in widgets(dialog) if isinstance(w, tk.Text)).insert("1.0", "Hi\nWelcome")
        press("Apply")
        self.assertEqual(get(), {"reply": "Hi\nWelcome"})
        search = next(w for w in widgets(root) if isinstance(w, ttk.Entry))
        table = next(w for w in widgets(root) if isinstance(w, ttk.Treeview))
        search.insert(0, "welcome")
        self.assertEqual(len(table.get_children()), 1)
        search.insert("end", "abc")
        self.assertFalse(table.get_children())

    def test_pad_never_pastes_or_sends(self):
        import queue
        replies = queue.Queue()
        app = Mock(cfg={"auto_send": True, "save_history": True, "cleanup": "llm"})
        app.jobs.get.side_effect = [([0], "Gmail", replies), StopIteration]
        app.transcribe_local.return_value = "send it"
        with self.assertRaises(StopIteration):
            flowtype.App.worker(app)
        self.assertEqual(replies.get_nowait(), "send it")
        app.type_text.assert_not_called()
        app.press_enter.assert_not_called()
        app.save_history.assert_not_called()

    def test_pad_silence(self):
        import queue
        import threading
        replies = queue.Queue()
        app = Mock(recording=True, frames=[], rec_source=replies, lock=threading.Lock())
        flowtype.App.stop_recording(app)
        self.assertEqual(replies.get_nowait(), "")
        app.jobs.put.assert_not_called()

    @unittest.skipUnless(os.environ.get("DISPLAY"), "needs a display")
    def test_pad_window(self):
        import tkinter as tk
        from tkinter import ttk
        root = tk.Tk()
        self.addCleanup(root.destroy)
        root.withdraw()
        app = Mock(recording=False, busy=False, model=object())
        settings_window.open_pad(root, app)
        root.update()
        pad = settings_window._open["pad"]
        def children(parent):
            for child in parent.winfo_children():
                yield child
                yield from children(child)

        buttons = {b["text"]: b for b in children(pad) if isinstance(b, ttk.Button)}
        buttons["Start dictation"].invoke()
        app.start_recording.assert_called_once()
        replies = app.start_recording.call_args.args[0]
        replies.put("My local draft")
        root.after(450, root.quit)
        root.mainloop()
        buttons["Copy draft"].invoke()
        app.pc.copy.assert_called_once_with("My local draft")
        pad.destroy()
