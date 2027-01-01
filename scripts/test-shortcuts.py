"""Check the desktop guide against the actual labwc and Waybar configuration."""
import json
from pathlib import Path
import runpy
import shlex
import tempfile
import unittest
from unittest.mock import patch
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1] / "overlay"
HELPER = ROOT / "usr/local/bin/murshid-os-shortcuts"
GUIDE = runpy.run_path(str(HELPER))


class Shortcuts(unittest.TestCase):
    def test_guide_matches_launchers(self):
        xml = ElementTree.parse(ROOT / "etc/xdg/labwc/rc.xml")
        commands = {b.get("key").lower(): b.find("action").get("command")
                    for b in xml.findall("keyboard/keybind")}
        self.assertEqual(commands["w-k"], HELPER.name)
        bar = json.loads((ROOT / "etc/xdg/waybar/config.jsonc").read_text())
        hinted = set()
        for module in bar.values():
            if not isinstance(module, dict):
                continue
            for name, value in module.items():
                if not name.startswith("on-click") or not value.startswith(HELPER.name):
                    continue
                hint, command = value.split(" & exec ")
                app, flag, key = shlex.split(hint)
                self.assertEqual((app, flag), (HELPER.name, "--tip"))
                keys = GUIDE["KEYS"][key].lower().split()
                names = {"alt":"a", "super":"w", "ctrl":"c"}
                combo = "-".join(names.get(k, k) for k in keys)
                self.assertEqual(commands[combo], command)
                hinted.add(key)
        self.assertEqual(hinted, set(GUIDE["KEYS"]) - {"windows"})

    def test_repeated_hint_exits_without_a_display(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp)
            (config / "tips").mkdir()
            (config / "tips/terminal").touch()
            with patch.dict(GUIDE["main"].__globals__, CONFIG=config), patch.dict("os.environ", {}, clear=True):
                GUIDE["main"]("terminal")

    def test_guide_follows_welcome_language(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp)
            with patch.dict(GUIDE["language"].__globals__, CONFIG=config):
                for locale, expected in [("tr","tr"), ("zh_TW","zh-Hant"), ("zh_CN","zh"), ("ar_SA","ar")]:
                    (config / "preferences.json").write_text(json.dumps({"language":locale}))
                    self.assertEqual(GUIDE["language"](), expected)


if __name__ == "__main__":
    unittest.main()
