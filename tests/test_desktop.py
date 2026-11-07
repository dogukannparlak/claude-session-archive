import builtins
import http.client
import unittest
from pathlib import Path
from unittest import mock

from session_archive import cli
from session_archive.desktop import menu, window
from session_archive.service import start_background

from .fixtures import make_projects_dir


class ServiceTests(unittest.TestCase):
    def test_background_server_serves_and_stops(self):
        tmp = make_projects_dir()
        self.addCleanup(tmp.cleanup)
        handle = start_background([Path(tmp.name)])
        try:
            self.assertTrue(handle.url.startswith("http://127.0.0.1:"))
            conn = http.client.HTTPConnection("127.0.0.1", handle.port, timeout=5)
            conn.request("GET", "/api/sessions")
            self.assertEqual(conn.getresponse().status, 200)
            conn.close()
        finally:
            handle.stop()
        with self.assertRaises(OSError):
            http.client.HTTPConnection("127.0.0.1", handle.port, timeout=1).request("GET", "/")


class DesktopTests(unittest.TestCase):
    def test_missing_pywebview_gives_install_hint(self):
        real_import = builtins.__import__

        def fake_import(name, *args, **kwargs):
            if name == "webview":
                raise ImportError(name)
            return real_import(name, *args, **kwargs)

        with mock.patch("builtins.__import__", side_effect=fake_import):
            with self.assertRaises(SystemExit) as ctx:
                window.main([])
        self.assertIn("claude-session-archive[desktop]", str(ctx.exception))

    def test_cli_dispatches_app_subcommand(self):
        with mock.patch.object(window, "main") as run:
            cli.main(["app", "--debug"])
        run.assert_called_once_with(["--debug"])

    def test_menu_label_follows_language(self):
        self.assertEqual(menu.label("tr-TR"), "Ayarlar…")
        self.assertEqual(menu.label("en-US"), "Settings…")
        self.assertEqual(menu.label("de"), "Settings…")


if __name__ == "__main__":
    unittest.main()
