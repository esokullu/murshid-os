"""Run with python3 - as murshid-os at the end of an offline, disposable guest test."""
from http.client import HTTPConnection
import json
from pathlib import Path
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from urllib.parse import urlsplit


HOME = Path.home()
WEB_VERSION = "0.26.1"


def check_version(command, version):
    result = subprocess.run([command, "--version"], cwd=HOME, stdin=subprocess.DEVNULL,
                            capture_output=True, text=True, timeout=90)
    if result.returncode or result.stdout.strip() != version:
        raise SystemExit(f"Expected {command} {version} on PATH")
    print(f"OK     {command} {version} available offline", flush=True)


def check_cli_preset():
    # Ask the actual CLI which model it selected, without sending a prompt.
    # The fixture has no live credentials or running inference endpoint.
    with TemporaryDirectory() as tmp:
        home = Path(tmp)
        env = {"HOME": tmp, "PATH": "/usr/local/bin:/usr/bin:/bin", "PI_OFFLINE": "1"}

        def profile(directory, provider, model):
            directory.mkdir(parents=True, exist_ok=True)
            # A first-model fallback must not pass as the saved preference.
            metadata = {
                "baseUrl": "http://127.0.0.1:1/v1", "api": "openai-completions",
                "apiKey": "local", "models": [{"id": "another-model"}, {"id": model}],
            }
            (directory / "models.json").write_text(json.dumps({"providers": {provider: metadata}}))
            (directory / "settings.json").write_text(json.dumps({
                "defaultProvider": provider, "defaultModel": model,
            }))

        def check(expected, *args, **overrides):
            result = subprocess.run(
                ["pi", "--offline", *args, "--mode", "rpc", "--no-session"],
                cwd=home, env={**env, **overrides}, capture_output=True, text=True,
                input='{"type":"get_state"}\n', timeout=90, check=True,
            )
            for line in result.stdout.splitlines():
                reply = json.loads(line)
                if reply.get("command") == "get_state" and reply.get("success"):
                    model = reply["data"].get("model") or {}
                    if (model.get("provider"), model.get("id")) == expected:
                        return
            raise SystemExit(f"Pi CLI did not select {expected[0]}/{expected[1]}")

        light = ("webbrain-companion", "compass")
        personal = ("personal", "my-model")
        profile(home / ".local/share/webbrain-companion/developer-ide/agent", *light)
        check(light)
        profile(home / "custom", *personal)
        check(personal, PI_CODING_AGENT_DIR=str(home / "custom"))
        check(personal, "--agent-dir", str(home / "custom"))
        profile(home / ".pi/agent", *personal)
        check(personal)
    print("OK     Pi CLI selected Compass Light and respected personal profiles", flush=True)


def request(port, path, method="GET", headers=None):
    # No proxies or redirects. Never print responses, URLs from tabs, or keys.
    client = HTTPConnection("127.0.0.1", port, timeout=15)
    try:
        client.request(method, path, headers=headers or {})
        response = client.getresponse()
        if response.status != 200:
            raise SystemExit(f"{path} returned HTTP {response.status}")
        return json.load(response)
    finally:
        client.close()


def panel(action=None):
    key = json.loads((HOME / ".config/webbrain-companion/companion.json").read_text())["panel_token"]
    path = "developer-ide/" + action if action else "state"
    reply = request(8327, "/companion/api/" + path, "POST" if action else "GET",
                    {"X-Companion-Key": key})
    if action:
        if reply.get("ok") is not True:
            raise SystemExit(f"Companion rejected Pi Web {action}")
    else:
        return reply["developer_ide"]


def wait_phase(expected, transition=None, timeout=0):
    deadline = time.monotonic() + timeout
    while True:
        state = panel()
        if not (state["available"] and state["enabled"] and state["version"] == WEB_VERSION):
            raise SystemExit(f"Expected Pi Web {WEB_VERSION} preinstalled and enabled")
        if state["phase"] == expected:
            return
        if state["phase"] != transition or time.monotonic() >= deadline:
            raise SystemExit(f"Expected Pi Web {expected}, got {state['phase']}")
        time.sleep(1)


def tabs():
    session = HOME / ".config/Murshid/murshid-session.json"
    windows = json.loads(session.read_text())["windows"]
    return [tab for window in windows for tab in window["tabs"]]


def pi_tab(before):
    deadline = time.monotonic() + 120
    while time.monotonic() < deadline:
        try:
            current = tabs()
        except (OSError, json.JSONDecodeError):
            time.sleep(1)
            continue
        for tab in current:
            if tab.get("url") in before or "Pi Web" not in tab.get("title", ""):
                continue
            url = urlsplit(tab["url"])
            if url.scheme == "http" and url.hostname == "127.0.0.1" and url.port not in (None, 8327, 9120):
                return url.port
        time.sleep(1)
    raise SystemExit("Expected a new Pi Web tab on loopback")


def main():
    if HOME != Path("/home/murshid-os") or "ID=murshid-os" not in Path("/etc/os-release").read_text().splitlines():
        raise SystemExit("Run only in the disposable Murshid OS test guest")
    check_version("pi", "1.12.0")
    check_version("pi-web", WEB_VERSION)
    check_cli_preset()
    wait_phase("ready")  # Never call enable or install.
    before = {tab.get("url") for tab in tabs()}
    if "--waybar" in sys.argv:
        # The disposable live test starts Waybar at scale 1, with Pi Web beside Hermes.
        for move in (["move", "-5000", "-5000"], ["move", "239", "17"], ["click"]):
            subprocess.run(["wlrctl", "pointer", *move], check=True)
            time.sleep(0.2)
        for _ in range(30):
            if panel()["phase"] != "ready":
                break
            time.sleep(1)
        else:
            raise SystemExit("The Pi Web button did not start the IDE")
        print("OK     Pi Web launched from Waybar", flush=True)
    else:
        panel("open")
    try:
        wait_phase("running", "starting", 120)
        port = pi_tab(before)
        auth = request(port, "/api/web-auth")
        if auth.get("enabled") is not False or auth.get("authenticated") is not True:
            raise SystemExit("Pi Web is not usable in the fresh offline guest")
        print("OK     Companion opened Pi Web in Murshid and web-auth responded", flush=True)
    finally:
        phase = panel()["phase"]
        if phase in ("starting", "running"):
            panel("stop")
    if phase != "running":
        raise SystemExit("Pi Web exited before Companion could stop it")
    wait_phase("ready", "stopping", 45)
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=5):
            raise SystemExit("Pi Web still listening after stop")
    except ConnectionRefusedError:
        print("OK     Companion stopped Pi Web and returned to ready", flush=True)


if __name__ == "__main__":
    main()
