"""Offline tests for the OS-only session service. Never start the installer."""
import importlib.machinery
import importlib.util
import hashlib
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch
from urllib.request import Request, urlopen
from urllib.error import HTTPError

ROOT = Path(__file__).resolve().parents[1] / "overlay/usr"
loader = importlib.machinery.SourceFileLoader("welcome", str(ROOT / "local/bin/murshid-os-start"))
service = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
loader.exec_module(service)


class Welcome(unittest.TestCase):
    def setUp(self):
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        service.HOME = Path(home.name)
        service.CONFIG = service.HOME / "prefs"
        service.CONFIG.mkdir()
        disk = patch.object(service.shutil, "disk_usage")
        disk.start().return_value.free = 8 * 2**30
        self.addCleanup(disk.stop)
        service.SHARE = ROOT / "share/murshid-os"
        service.INSTALL = False
        service.LIVE = False
        self.state = {"port": 4321, "api_key": "sensitive", "accounts": ["private"],
                      "models": ["compass", "other", "bonsai"],
                      "local": {"model_id": "bonsai", "model_name": "Bonsai",
                                "phase": "running", "format": "gguf", "installed": {"gguf": True},
                                "plan": {"backend_label": "CPU", "fits": True}}}

    def test_pi_web_desktop_launcher(self):
        with patch.object(service, "companion") as api, patch.object(service.subprocess, "run"):
            service.open_pi_web()
            api.assert_called_once_with("/developer-ide/open", b"")
            with self.assertRaises(ValueError):
                service.action({"action":"pi-web"})
            api.reset_mock()
            api.side_effect = [OSError(), {"developer_ide":{"phase":"starting"}}]
            service.open_pi_web()
            self.assertEqual(api.call_count, 2)
            api.side_effect = [OSError(), {"developer_ide":{"phase":"off"}}, {}]
            service.open_pi_web()
            api.assert_called_with("/panel", {})

    def test_shortcuts_use_only_the_desktop_helper(self):
        with patch.object(service.subprocess, "Popen") as launch:
            service.action({"action":"shortcuts", "value":"ignored"})
            launch.assert_called_once_with(["murshid-os-shortcuts"], start_new_session=True)

    def test_only_authenticated_same_origin(self):
        server = service.ThreadingHTTPServer(("127.0.0.1", 0), service.Handler)
        service.HOST = "127.0.0.1:" + str(server.server_port)
        origin = "http://" + service.HOST
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        with patch.object(service, "companion", return_value=self.state):
            for host, source, key in [(service.HOST, origin, ""), ("foreign", origin, service.KEY),
                                      (service.HOST, "https://foreign.invalid", service.KEY),
                                      (service.HOST, origin, service.KEY)]:
                req = Request(origin + "/api", b'{"action":"state"}',
                              headers={"Origin":source,"Host":host,"X-Murshid":key})
                if host != service.HOST or key != service.KEY or source != origin:
                    with self.assertRaises(HTTPError) as error:
                        urlopen(req)
                    self.assertEqual(error.exception.code, 403)
                else:
                    with urlopen(req) as reply:
                        result = json.load(reply)
                    self.assertEqual(result["models"][0], "bonsai")
                    self.assertNotIn("sensitive", str(result))
                    self.assertNotIn("private", str(result))

    def test_profile_isolation(self):
        with patch.object(service, "companion", return_value=self.state), patch.object(service.subprocess, "run") as run:
            ticket = "http://127.0.0.1:9120/webapp/launch#ticket=one_use"
            computer = ticket + "&query=%3Fprofile%3Dmurshid-computer"
            run.return_value.stdout = computer
            result = service.launch({"mode":"computer","model":"compass","remember":True})
            self.assertEqual(result["launch"], computer)
            self.assertEqual(run.call_args.args[0][2], "murshid-computer")
            self.assertEqual(service.preferences()["remembered"], "computer")
            profile = service.HOME / ".hermes/profiles/murshid-computer/config.yaml"
            config = service.yaml.safe_load(profile.read_text())
            self.assertNotIn("gateway", config)
            self.assertNotIn("webapp", config)
            model = config["model"]
            self.assertEqual(model["base_url"], "http://127.0.0.1:4321/v1")
            self.assertEqual(model["default"], "compass")
            self.assertNotIn("sensitive", profile.read_text())
            default = service.HOME / ".hermes/config.yaml"
            self.assertEqual(service.yaml.safe_load(default.read_text()), {"model":model})
            self.assertEqual(model["api_key"], "local")
            self.assertNotIn("sensitive", default.read_text())
            with self.assertRaises(ValueError):
                service.launch({"mode":"computer","model":"removed"})
            for url in (ticket, computer.replace("9120", "9121"), computer + "&redirect=external",
                        computer.replace("murshid-computer", "other")):
                run.return_value.stdout = url
                with self.assertRaises(ValueError):
                    service.launch({"mode":"computer","model":"compass"})
            run.return_value.stdout = ticket
            service.launch({"mode":"personal"})
            self.assertNotIn("model", service.yaml.safe_load(default.read_text()))
            self.assertFalse((default.parent / ".murshid-model.json").exists())
            self.assertEqual(run.call_args.args[0][2], "default")
            self.assertEqual(service.preferences()["remembered"], "")
            self.assertNotIn("one_use", str(service.preferences()))

    def test_default_model_follows_computer_until_edited(self):
        root = service.HOME / ".hermes"
        root.mkdir()
        path = root / "config.yaml"
        path.write_text("webapp: {enabled: true}\n")
        (root / ".env").write_text("# Add your own keys here\n")
        service.setup_profile("compass", 8327)
        service.setup_profile("bonsai", 4321)
        config = service.yaml.safe_load(path.read_text())
        self.assertTrue(config["webapp"]["enabled"])
        self.assertEqual(config["model"]["default"], "bonsai")
        self.assertEqual(config["model"]["base_url"], "http://127.0.0.1:4321/v1")
        config["model"]["default"] = "mine"
        path.write_text(service.yaml.safe_dump(config))
        service.setup_profile("other", 8327)
        service.sync_default_model(None)
        self.assertEqual(service.yaml.safe_load(path.read_text()), config)
        self.assertFalse((root / ".murshid-model.json").exists())

    def test_skip_personal_or_invalid_default(self):
        root = service.HOME / ".hermes"
        root.mkdir()
        for name, value in (("config.yaml", "model: {provider: mine}"),
                            ("config.yaml", "providers: {mine: {}}"),
                            ("config.yaml", "bad: ["),
                            ("auth.json", "{}"), (".env", "MY_KEY=demo")):
            with self.subTest(name=name, value=value):
                path = root / name
                path.write_text(value)
                service.setup_profile("compass", 8327)
                service.sync_default_model(None)
                self.assertEqual(path.read_text(), value)
                self.assertFalse((root / ".murshid-model.json").exists())
                path.unlink()
                self.assertFalse((root / "config.yaml").exists())

    def test_migrate_only_owned_legacy_listener(self):
        folder = service.HOME / ".hermes/profiles/murshid-computer"
        folder.mkdir(parents=True)
        path = folder / "config.yaml"
        cfg = dict(gateway={"standalone":True, "extra":1}, model={"default":"compass"},
                   webapp={"host":"127.0.0.1","port":9121,"enabled":True,"other":"keep"})
        path.write_text(service.yaml.safe_dump(cfg))
        service.migrate_profile()
        self.assertEqual(service.yaml.safe_load(path.read_text()), cfg)
        (folder / ".murshid-owned").touch()
        service.migrate_profile()
        service.migrate_profile()
        self.assertEqual(service.yaml.safe_load(path.read_text()),
                         dict(model=cfg["model"], gateway={"extra":1}, webapp={"other":"keep"}))
        cfg["webapp"]["port"] = 9444
        path.write_text(service.yaml.safe_dump(cfg))
        service.migrate_profile()
        self.assertEqual(service.yaml.safe_load(path.read_text()), cfg)

    def test_no_silent_takeover_or_install(self):
        (service.HOME / ".hermes/profiles/murshid-computer").mkdir(parents=True)
        with self.assertRaises(ValueError):
            service.setup_profile("test", 8327)
        with self.assertRaises(ValueError):
            service.action({"action":"install"})

    def test_panel_token_only_sent_to_own_companion(self):
        folder = service.HOME / ".config/webbrain-companion"
        folder.mkdir(parents=True)
        (folder / "companion.json").write_text('{"panel_token":"fixture"}')
        (folder / "companion.runtime.json").write_text('{"port":4512}')
        with patch.object(service, "request", return_value={"instance_id":"wrong"}) as request:
            with self.assertRaises(OSError):
                service.action({"action":"add"})
            request.assert_called_once_with(4512, "v1/info")
        identity = hashlib.sha256(b"fixture").hexdigest()
        for view in ("add", "compass", "local"):
            with patch.object(service, "request", side_effect=[{"instance_id":identity}, {}]) as request:
                service.action({"action":view})
                request.assert_called_with(4512, "api/panel?view=" + view, "fixture", {}, "POST")

    def test_low_memory_live_session(self):
        service.LIVE = True
        self.state["local"].update(phase="idle", installed={}, download_bytes=2**30)
        self.state["local"]["plan"]["need_bytes"] = 2**30
        with patch.object(service, "companion", return_value=self.state) as api, \
                patch.object(Path, "read_text", return_value="MemAvailable: 1500000 kB"):
            with self.assertRaises(ValueError):
                service.action({"action":"download"})
            api.assert_called_once_with("/state")

    def test_background_model(self):
        self.state["local"].update(phase="idle", installed={}, download_bytes=1)
        with patch.object(service, "companion", return_value=self.state) as api:
            service.action({"action":"download"})
            api.assert_called_with("/local/install", {"format":"gguf"})
            self.state["local"]["plan"]["fits"] = False
            with self.assertRaises(ValueError):
                service.action({"action":"download"})
            service.action({"action":"cancel"})
            api.assert_called_with("/local/cancel", {})

    def test_low_disk_space(self):
        self.state["local"].update(phase="idle", installed={}, download_bytes=8 * 2**30)
        with patch.object(service, "companion", return_value=self.state) as api:
            with self.assertRaises(ValueError):
                service.action({"action":"download"})
            api.assert_called_once_with("/state")

    def test_locale_sources_and_script_variants(self):
        path = service.HOME / "SUPPORTED"
        path.write_text("tr_TR.UTF-8 UTF-8\nfr_FR.UTF-8 UTF-8\nfr_FR ISO-8859-1\n"
                        "sr_RS@latin UTF-8\nfil_PH UTF-8\n../unsafe UTF-8\n")
        langs = service.supported(path)
        self.assertEqual(langs, {"en": "en_US", "tr": "tr_TR", "fr_FR": "fr_FR",
                                 "sr_RS@latin": "sr_RS@latin", "fil_PH": "fil_PH"})
        with patch.object(service, "LANGS", langs), patch.object(service, "companion") as api, \
                patch.object(service.subprocess, "run") as run, patch.dict(service.os.environ, {}, clear=True):
            service.action({"action":"language", "value":"sr_RS@latin"})
            target = service.CONFIG / "locales/sr_RS.UTF-8@latin"
            run.assert_called_once_with(["localedef","--no-archive","-i","sr_RS@latin",
                                         "-f","UTF-8",str(target)],check=True)
            self.assertEqual((service.CONFIG / "locale").read_text(),target.name)
            api.assert_called_once_with("/settings", {"language":"en"}, "PATCH")
            with self.assertRaises(KeyError):
                service.action({"action":"language","value":"../unsafe"})


if __name__ == "__main__":
    unittest.main()
