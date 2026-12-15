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
        self.assertEqual(len(buttons), 8)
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
