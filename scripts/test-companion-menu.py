"""Exercise the GTK helper's pipe without a display, login or installed Hermes."""
import json
import os
from pathlib import Path
import runpy
import sys
import unittest
from unittest.mock import Mock, patch

HELPER = Path(__file__).resolve().parents[1] / "overlay/usr/local/lib/murshid-os/companion-menu"


class MenuUpdates(unittest.TestCase):
    def test_read_ahead_and_split_snapshots(self):
        # A fast profile refresh can finish while GTK is still starting.
        # There might never be another write to trigger a GLib callback.
        with patch.dict(sys.modules, {"gi": Mock(), "gi.repository": Mock()}):
            menu = runpy.run_path(str(HELPER))
        dropdown = menu["Dropdown"]
        view = dropdown.__new__(dropdown)
        view.buffer = b""
        view.group = "Hermes agents"
        view.win = Mock()
        view.render = Mock()
        reader, writer = os.pipe()
        self.addCleanup(os.close, reader)
        self.addCleanup(os.close, writer)

        def snapshot(title):
            return json.dumps([{"Title": title}], ensure_ascii=False).encode() + b"\n"

        latest = snapshot("Çalışıyor")
        os.write(writer, snapshot("Starting") + snapshot("Ready") + latest[:12])
        self.assertTrue(view.update(reader, None))
        self.assertEqual(view.rows, [{"Title": "Ready"}])
        view.render.assert_called_once_with("Hermes agents")
        os.write(writer, latest[12:])
        self.assertTrue(view.update(reader, None))
        self.assertEqual(view.rows, [{"Title": "Çalışıyor"}])
        self.assertEqual(view.buffer, b"")


if __name__ == "__main__":
    unittest.main()
