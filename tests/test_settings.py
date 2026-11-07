import http.client
import json
import tempfile
import threading
import unittest
from pathlib import Path

from session_archive import config
from session_archive.server import make_server
from session_archive.store import SessionStore

from .fixtures import isolated_cwd, make_projects_dir


class WriteSettingsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.env = Path(self.tmp.name) / "sub" / ".env"

    def test_creates_file_and_parent_folder(self):
        config.write_settings(self.env, {"IDLE_MINUTES": "30"})
        self.assertEqual(self.env.read_text(), "IDLE_MINUTES=30\n")

    def test_keeps_comments_replaces_value_and_backs_up(self):
        self.env.parent.mkdir()
        self.env.write_text("# my note\nPORT=9000\nSESSION_ARCHIVE_IDLE_MINUTES=5\nOTHER_TEXT=keep\n")
        config.write_settings(self.env, {"PORT": "9100", "IDLE_MINUTES": ""})
        self.assertEqual(self.env.read_text(), "# my note\nPORT=9100\nOTHER_TEXT=keep\n")
        self.assertIn("PORT=9000", (self.env.parent / ".env.bak").read_text())

    def test_invalid_value_writes_nothing(self):
        self.env.parent.mkdir()
        self.env.write_text("PORT=9000\n")
        with self.assertRaises(config.ConfigError):
            config.write_settings(self.env, {"IDLE_MINUTES": "abc"})
        with self.assertRaises(config.ConfigError):
            config.write_settings(self.env, {"CLAUDE_FOLDERS": "/no/such/folder"})
        with self.assertRaises(config.ConfigError):
            config.write_settings(self.env, {"NOT_A_SETTING": "x"})
        self.assertEqual(self.env.read_text(), "PORT=9000\n")

    def test_value_with_hash_is_quoted_and_reads_back(self):
        config.write_settings(self.env, {"FOLDER_ICONS": "~/a b=server"})
        config.write_settings(self.env, {"BACKUP_FOLDER": "~/x #1"})
        self.assertEqual(config.read_dotenv(self.env)["BACKUP_FOLDER"], "~/x #1")

    def test_user_file_is_used_when_there_is_no_local_env(self):
        home = Path(self.tmp.name)
        user = config.user_config_file({"HOME": str(home)})
        user.parent.mkdir(parents=True)
        user.write_text("IDLE_MINUTES=7\n")
        with isolated_cwd():
            settings = config.load_settings(environ={"HOME": str(home)})
        self.assertEqual(settings.idle_seconds, 420)
        self.assertEqual(settings.settings_path, user)
        self.assertIsNone(config.user_config_file({}))


class SettingsApiTests(unittest.TestCase):
    def setUp(self):
        self.projects = make_projects_dir()
        self.other = tempfile.TemporaryDirectory()
        self.addCleanup(self.projects.cleanup)
        self.addCleanup(self.other.cleanup)
        self.env = Path(self.other.name) / ".env"
        self.store = SessionStore(Path(self.projects.name))
        self.server = make_server(self.store, 0, self.env)
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(lambda: (self.server.shutdown(), self.server.server_close()))

    def call(self, method, path, body=None, headers=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        h = {"Host": "127.0.0.1:%d" % self.port}
        h.update(headers or {})
        conn.request(method, path, body=body, headers=h)
        res = conn.getresponse()
        data = res.read()
        conn.close()
        return res.status, (json.loads(data) if data[:1] in (b"{", b"[") else data)

    def post(self, payload, headers=None):
        h = {"Content-Type": "application/json"}
        h.update(headers or {})
        return self.call("POST", "/api/settings", json.dumps(payload), h)

    def test_get_describes_every_field(self):
        status, form = self.call("GET", "/api/settings")
        self.assertEqual(status, 200)
        self.assertEqual(form["path"], str(self.env))
        self.assertEqual({f["key"] for f in form["fields"]}, set(config.KNOWN))

    def test_config_says_settings_are_editable(self):
        self.assertTrue(self.call("GET", "/api/config")[1]["settings"])

    def test_save_applies_live_and_writes_file(self):
        status, data = self.post({"SHOW_OBSIDIAN": "off", "CLAUDE_FOLDERS": self.projects.name})
        self.assertEqual(status, 200)
        self.assertFalse(data["restart"])
        self.assertNotIn("obsidian", [r.key for r in self.store.sources])
        self.assertEqual(self.store.roots, [Path(self.projects.name)])
        self.assertIn("SHOW_OBSIDIAN=off", self.env.read_text())
        status, cfg = self.call("GET", "/api/config")
        self.assertNotIn("obsidian", [s["key"] for s in cfg["sources"]])

    def test_port_change_asks_for_restart(self):
        self.assertTrue(self.post({"PORT": "9001"})[1]["restart"])

    def test_invalid_value_is_422_and_file_untouched(self):
        status, data = self.post({"IDLE_MINUTES": "x"})
        self.assertEqual(status, 422)
        self.assertIn("IDLE_MINUTES", data["error"])
        self.assertFalse(self.env.exists())

    def test_rejects_cross_origin_wrong_type_and_foreign_host(self):
        self.assertEqual(self.post({"PORT": "9"}, {"Origin": "http://evil.example"})[0], 403)
        self.assertEqual(self.call("POST", "/api/settings", "{}", {"Content-Type": "text/plain"})[0], 415)
        self.assertEqual(self.post({"PORT": "9"}, {"Host": "evil.example"})[0], 403)
        self.assertEqual(self.call("POST", "/api/settings", "[1]", {"Content-Type": "application/json"})[0], 400)
        self.assertFalse(self.env.exists())

    def test_same_origin_is_accepted(self):
        origin = "http://127.0.0.1:%d" % self.port
        self.assertEqual(self.post({"IDLE_MINUTES": "20"}, {"Origin": origin})[0], 200)


class SettingsDisabledTests(unittest.TestCase):
    def test_without_settings_path_the_api_is_absent(self):
        tmp = make_projects_dir()
        self.addCleanup(tmp.cleanup)
        server = make_server(SessionStore(Path(tmp.name)), 0)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(lambda: (server.shutdown(), server.server_close()))
        port = server.server_address[1]
        for method, body in (("GET", None), ("POST", "{}")):
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
            conn.request(method, "/api/settings", body=body, headers={"Host": "127.0.0.1:%d" % port, "Content-Type": "application/json"})
            self.assertEqual(conn.getresponse().status, 404)
            conn.close()


if __name__ == "__main__":
    unittest.main()


class StartInTests(unittest.TestCase):
    def test_start_in_values(self):
        self.assertEqual(config.settings_from_values({}).start_in, "browser")
        self.assertEqual(config.settings_from_values({"START_IN": "App"}).start_in, "app")
        with self.assertRaises(config.ConfigError):
            config.settings_from_values({"START_IN": "tab"})

    def test_cli_opens_window_when_start_in_app(self):
        from unittest import mock

        from session_archive import cli
        from session_archive.desktop import window

        with isolated_cwd():
            Path(".env").write_text("START_IN=app\n")
            with mock.patch.object(window, "available", return_value=True), mock.patch.object(window, "run") as run:
                cli.main(["--projects-dir", tempfile.gettempdir()])  # an existing folder: CI has no ~/.claude/projects
        run.assert_called_once()

    def test_cli_falls_back_to_browser_without_pywebview(self):
        from unittest import mock

        from session_archive import cli
        from session_archive.desktop import window

        with isolated_cwd():
            Path(".env").write_text("START_IN=app\n")
            with mock.patch.object(window, "available", return_value=False), \
                    mock.patch.object(cli, "make_server", side_effect=RuntimeError("browser path")):
                with self.assertRaises(RuntimeError):
                    cli.main(["--projects-dir", tempfile.gettempdir()])


class RefreshSettingTests(unittest.TestCase):
    def test_refresh_seconds(self):
        self.assertEqual(config.settings_from_values({}).refresh_seconds, 5)
        self.assertEqual(config.settings_from_values({"REFRESH_SECONDS": "0"}).refresh_seconds, 0)
        with self.assertRaises(config.ConfigError):
            config.settings_from_values({"REFRESH_SECONDS": "-1"})

    def test_config_api_tells_the_browser_and_applies_live(self):
        from session_archive.server import public_config

        self.assertEqual(public_config([], refresh=9)["refresh"], 9)
        tmp = make_projects_dir()
        self.addCleanup(tmp.cleanup)
        store = SessionStore(Path(tmp.name))
        from session_archive import settings_api

        settings_api.apply_to(store, config.settings_from_values({"REFRESH_SECONDS": "12"}))
        self.assertEqual(store.refresh_seconds, 12)
