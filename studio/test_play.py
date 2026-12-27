"""UI integration tests for local development, including a real Tk event loop."""
import os
import unittest
from importlib import import_module

import numpy as np

from studio import play


class Studio(unittest.TestCase):
    def test_session(self):
        for slug in play.GAMES:
            m = import_module('studio.' + slug)
            session = play.Session(m, 100, slug in play.CLOCK_GAMES)
            self.assertLessEqual(len(m.ACTIONS), len(play.ACTION_KEYS))
            start = session.game.render(0).copy()
            session.toggle_clock()
            self.assertEqual(session.running, slug in play.CLOCK_GAMES)
            if session.running:
                session.act(1)
                self.assertEqual(session.game.tick, 0)
                session.pulse()
                self.assertEqual(session.pending, session.neutral)
            else:
                session.act(1)
            self.assertEqual(session.game.tick, 1)
            session.toggle_style()
            session.pulse()
            self.assertFalse(session.running)
            self.assertEqual(session.game.tick, 1)
            session.reset(100)
            np.testing.assert_array_equal(session.game.render(0), start)

    @unittest.skipUnless(os.getenv('DISPLAY') and play.tk, 'needs a working Tk display')
    def test_gui(self):
        errors = []
        root = play.tk.Tk()
        root.report_callback_exception = lambda typ, value, tb: errors.append(value)
        try:
            app = play.Player(root, play.GAMES[0], 100)
            root.update()
            # Exercise the actual Tcl-only popup, not just a selection event.
            if root.tk.call('tk', 'windowingsystem') == 'x11':
                app.screen.focus_force()
                root.update()
                picker = app.picker
                picker.event_generate('<ButtonPress-1>', x=picker.winfo_width()-5, y=8)
                root.update()
                popup = root.tk.call('focus', '-displayof', root)
                self.assertIn('popdown', str(popup))
                x, y, w, h = root.tk.call(popup, 'bbox', 1)
                for event in ('<ButtonPress-1>', '<ButtonRelease-1>'):
                    root.tk.call('event', 'generate', popup, event, '-x', x+w//2, '-y', y+h//2)
                    root.update()
                self.assertIs(app.session.module, app.modules[play.GAMES[1]])
                self.assertFalse(errors, errors)
            for slug in play.GAMES:
                app.picker.current(play.GAMES.index(slug))
                app.picker.event_generate("<<ComboboxSelected>>")
                root.update()
                self.assertIs(app.session.module, app.modules[slug])
                self.assertEqual(app.picker.get(), app.modules[slug].TITLE)
                self.assertGreater(app.photo.width(), 64)
                app.toggle_style()
                self.assertEqual(app.session.style, 1)
                self.assertEqual(app.session.game.tick, 0)
                app.buttons[1].invoke()
                root.update()
                self.assertEqual(app.session.game.tick, 1)
                app.next_seed()
                self.assertEqual(app.session.game.tick, 0)
                if app.session.continuous:
                    app.toggle_clock()
                    self.assertIsNotNone(app.timer)
                    app.toggle_style()
                    self.assertIsNone(app.timer)
            for level in sorted({v.level for v in play.CATALOG.values()}):
                app.level.set(level)
                app.level.event_generate('<<ComboboxSelected>>')
                root.update()
                expected = [app.modules[k].TITLE for k, v in play.CATALOG.items() if v.level == level]
                self.assertEqual(list(app.picker['values']), expected)
                self.assertIn(app.picker.get(), expected)
                self.assertIs(app.session.module, app.modules[app.titles[app.picker.get()]])
            self.assertFalse(errors, errors)
        finally:
            root.destroy()
