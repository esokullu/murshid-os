"""Boot the same ISO twice with no disk and no network. Only operates on its own QEMU processes."""
import argparse
import base64
import json
from pathlib import Path
import select
import shutil
import socket
import subprocess
import tempfile
import time


def request(stream, command, **args):
    packet = json.dumps(dict(execute=command, arguments=args, id=command)).encode() + b"\n"
    stream.write(packet)
    response = json.loads(stream.readline())
    # A reply to a previous boot probe can arrive after the guest opens the port.
    while response.get("id") == "boot-probe":
        response = json.loads(stream.readline())
    if "error" in response:
        raise RuntimeError(response["error"])
    return response["return"]


def wait_for_agent(stream, vm):
    # UEFI may reset a virtio port before Linux starts its guest agent.
    deadline = time.monotonic() + 180
    while vm.poll() is None and time.monotonic() < deadline:
        stream.write(b'{"execute":"guest-ping","id":"boot-probe"}\n')
        if select.select([stream], [], [], 3)[0]:
            reply = json.loads(stream.readline())
            if "return" in reply:
                return
            raise RuntimeError(reply)
    raise TimeoutError("Guest agent did not start")


def check_guest(stream, first, usb=None, capture=None, welcome_only=False):
    script = r"""
    cd /home/murshid-os
    test "$(cat /proc/sys/kernel/hostname)" = murshid-os
    grep -q '^ID=murshid-os$' /etc/os-release
    if [ "$2" = optical ]; then
        test ! -e /run/murshid-os-usb
        echo 'OK     Compatibility boot from optical media'
    else
        test -e /run/murshid-os-usb
        device=$(findmnt -n -M /run/live/medium -t iso9660 -O ro -o SOURCE)
        case "$(readlink -f "/sys/class/block/${device##*/}")" in
            */usb*/*) ;; *) echo "Expected a USB device"; exit 1 ;;
        esac
        if [ -d /sys/firmware/efi ]; then mode=uefi; else mode=bios; fi
        test "$mode" = "$2"
        echo "OK     Fast USB initramfs, $mode firmware, $device mounted read-only"
    fi
    # Boot must not open Hermes before the user picks a provider.
    python3 - <<'PYTHON'
import json, time, re, urllib.request, urllib.error
from pathlib import Path
manifest = json.loads(Path("/opt/Murshid/resources/extensions/webbrain/manifest.json").read_text())
assert "offscreen" not in manifest["permissions"], "Native offscreen audio crashes the Linux browser"
print("OK     WebBrain uses Murshid's offscreen bridge")
session = Path(".config/Murshid/murshid-session.json")
bootstrap = Path("/run/user/1000/welcome.html")
for _ in range(180):
    try:
        origin, key = re.search(r'(http://127[.]0[.]0[.]1:[0-9]+)/#([a-zA-Z0-9_-]+)', bootstrap.read_text()).groups()
        windows = json.loads(session.read_text())["windows"]
        tabs = windows[0]["tabs"]
        if (len(windows) == 1 and windows[0].get("bounds") is None and len(tabs) == 1 and
                tabs[0]["url"].rstrip("/") == origin and "Murshid OS" in tabs[0]["title"]):
            break
    except (OSError, ValueError, KeyError, IndexError, AttributeError):
        pass
    time.sleep(1)
else:
    raise SystemExit("Expected a single welcome tab without a URL fragment")

def action(name, value="", secret=key):
    req = urllib.request.Request(origin + "/api", json.dumps(dict(action=name, value=value)).encode(),
                                 headers={"Origin":origin, "X-Murshid":secret})
    return json.load(urllib.request.urlopen(req,timeout=45))

try:
    action("state", secret="wrong")
except urllib.error.HTTPError as e:
    assert e.code == 403
else:
    raise SystemExit("Welcome service accepted an invalid key")
state = action("state")
assert state["keyboard"] == "us"
with urllib.request.urlopen(origin + "/layouts", timeout=10) as response:
    assert list(json.load(response))[:2] == ["us", "cn"]
if Path("/run/murshid-os-usb").exists():
    assert state["install"]
    assert Path("/etc/sudoers.d/murshid-installer").stat().st_mode & 0o777 == 0o440
    assert "slideshow:" in Path("/etc/calamares/branding/murshid/branding.desc").read_text()
    print("OK     Live installer available with branding and restricted launcher")
action("keyboard", "tr:f")
assert action("state")["keyboard"] == "tr:f"
action("keyboard", "us")
print("OK     Private welcome tab and live XKB switch")
with urllib.request.urlopen(origin + "/languages", timeout=10) as response:
    langs = json.load(response)
assert len(langs) >= 327 and "ar_SA" in langs and "zh_TW" in langs
action("language", "ar_SA")
assert action("state")["language"] == "ar_SA"
assert Path(".config/murshid-os/locales/ar_SA.UTF-8/LC_IDENTIFICATION").is_file()
# Session restore can retain the title from the last navigation. Observe the
# actual desktop instead. On a wide screen the illustration moves to the right.
import subprocess
for _ in range(40):
    frame = subprocess.check_output(["grim", "-t", "ppm", "-"],
        env={"XDG_RUNTIME_DIR":"/run/user/1000", "WAYLAND_DISPLAY":"wayland-0"})
    _, size, _, pixels = frame.split(b"\n", 3)
    width, height = map(int, size.split())
    def brightness(x):
        start = (int(height * 0.48) * width + int(width * x)) * 3
        return sum(pixels[start:start+3])
    if width > 780 and brightness(.04) > 650 and brightness(.96) < 590:
        break
    time.sleep(1)
else:
    raise SystemExit("Arabic right-to-left desktop did not appear")
print("OK    ", len(langs), "locales, offline Arabic locale and right-to-left layout")
PYTHON
    test -z "$(ss -Hltn 'sport = :9120 or sport = :9121')"
    murshid-os-check
    # This disposable VM has no NIC. Verify the real extension handoff even
    # when Compass usage cannot be fetched. Never log account or device data.
    python3 - <<'PYTHON'
import json, time, urllib.request
from pathlib import Path
key = json.loads(Path(".config/webbrain-companion/companion.json").read_text())["panel_token"]
request = urllib.request.Request("http://127.0.0.1:8327/companion/api/state",
                                 headers={"X-Companion-Key": key})
for _ in range(40):
    with urllib.request.urlopen(request, timeout=10) as response:
        state = json.load(response)
    if state.get("compass_can_connect"):
        assert not state["compass_connecting"] and state.get("serve_compass") and not state.get("network")
        print("OK     Fresh Compass session ready, local sharing enabled, LAN off")
        break
    time.sleep(1)
else:
    raise SystemExit("Compass session was not shared by Murshid")
PYTHON
    export XDG_RUNTIME_DIR=/run/user/1000 WAYLAND_DISPLAY=wayland-0
    if [ "$3" = capture ]; then
        grim -l 1 /run/user/1000/desktop.png
    fi
    if [ "$4" = welcome ]; then exit 0; fi
    # Only run interactive probes in this disposable, offline VM.
    for id in first second; do
        foot -a "probe-$id" -T Probe /usr/bin/sleep 120 >/dev/null 2>&1 &
        timeout 30 wlrctl toplevel waitfor "app_id:probe-$id" state:active
    done
    wlrctl toplevel find app_id:murshid 'title:Murshid OS' state:unminimized
    wlrctl toplevel close app_id:probe-second
    timeout 10 wlrctl toplevel waitfor app_id:probe-first state:active
    echo 'OK     Closing a floating window focuses the remaining terminal'
    wlrctl toplevel close app_id:probe-first
    timeout 10 wlrctl toplevel waitfor app_id:murshid 'title:Murshid OS' state:active
    echo 'OK     Last floating window closed, focus returned to Murshid automatically'
    foot -T Probe /usr/bin/sleep 180 >/dev/null 2>&1 &
    terminal=$!
    timeout 30 wlrctl toplevel waitfor app_id:foot state:active
    # Drive the real Waybar on the test image at its default 1x scale.
    click_bar() {
        wlrctl pointer move -5000 -5000
        sleep 0.2
        wlrctl pointer move "$1" 17
        sleep 0.2
        wlrctl pointer click
    }
    click_bar 45
    timeout 10 wlrctl toplevel waitfor app_id:foot state:minimized
    wlrctl toplevel find app_id:murshid 'title:Murshid OS' state:active
    python3 - <<'PYTHON'
import json, time, re
from pathlib import Path
origin = re.search(r'http://127[.]0[.]0[.]1:[0-9]+', Path("/run/user/1000/welcome.html").read_text())[0]
for _ in range(90):
    try:
        windows = json.loads(Path(".config/Murshid/murshid-session.json").read_text())["windows"]
        tabs = windows[0]["tabs"]
        if len(windows) == 1 and len(tabs) == 2 and all(
                t["url"].rstrip("/") == origin and "Murshid OS" in t["title"] for t in tabs):
            break
    except (OSError, ValueError, KeyError, IndexError):
        pass
    time.sleep(1)
else:
    raise SystemExit("The logo did not open a second Welcome tab")
print("OK     Logo opens Welcome in a new tab and preserves the first tab")
PYTHON
    # First window button follows the Files and Terminal launchers.
    click_bar 365
    timeout 10 wlrctl toplevel waitfor app_id:foot state:active
    kill -0 "$terminal"
    click_bar 365
    timeout 10 wlrctl toplevel waitfor app_id:foot state:minimized
    kill -0 "$terminal"
    wlrctl toplevel close app_id:foot
    for attempt in $(seq 1 20); do
        if ! kill -0 "$terminal" 2>/dev/null; then break; fi
        sleep 0.5
    done
    if kill -0 "$terminal" 2>/dev/null || wlrctl toplevel find app_id:foot; then exit 1; fi
    echo 'OK     Taskbar restores and minimizes the same terminal, close removes it'
    click_bar 288
    timeout 15 wlrctl toplevel waitfor app_id:thunar state:active
    wlrctl toplevel close app_id:thunar
    timeout 10 wlrctl toplevel waitfor app_id:murshid state:active
    # Pi Web's Linux handler hands the project path to xdg-open.
    project=$(mktemp -d "$HOME/Pi Project.XXXXXX")
    xdg-open "$project" >/dev/null 2>&1 &
    timeout 15 wlrctl toplevel waitfor app_id:thunar "title:$(basename "$project") - Thunar" state:active
    wlrctl toplevel close app_id:thunar
    timeout 10 wlrctl toplevel waitfor app_id:murshid state:active
    rmdir "$project"
    echo 'OK     Files launcher and xdg-open both open Thunar'
    wlrctl toplevel minimize app_id:murshid 'title:Murshid OS'
    timeout 10 wlrctl toplevel waitfor app_id:murshid 'title:Murshid OS' state:unminimized
    echo 'OK     Desktop survives compositor minimize'
    for folder in . .config/Murshid .config/webbrain-companion .config/murshid-os; do
        test -d "$folder"
        marker="$folder/.murshid-os-test"
        test ! -e "$marker"
        if [ "$1" = first ]; then
            printf 'Live reset test\n' >"$marker"
            test -s "$marker"
            echo "OK     Wrote marker in $folder"
        else
            echo "OK     No surviving marker in $folder"
        fi
    done
    """
    # Pi Web opens another tab. Run this last, after the desktop focus tests.
    pi_test = Path(__file__).with_name("test-pi.py").read_text()
    script += "\npython3 - --waybar <<'CHECK_PI'\n" + pi_test + "\nCHECK_PI\n"
    args = ["-u", "murshid-os", "--", "/bin/sh", "-ec", script, "probe",
            "first" if first else "second", usb or "optical", "capture" if capture else "skip",
            "welcome" if welcome_only else "full"]
    pid = request(stream, "guest-exec", path="/usr/sbin/runuser", arg=args, **{"capture-output": True})["pid"]
    for _ in range(820 if capture else 655):
        status = request(stream, "guest-exec-status", pid=pid)
        if status["exited"]:
            for field in ("out-data", "err-data"):
                print(base64.b64decode(status.get(field, "")).decode(), end="", flush=True)
            if status.get("exitcode") != 0:
                raise RuntimeError("Guest tests failed")
            if capture:
                handle = request(stream, "guest-file-open", path="/run/user/1000/desktop.png", mode="rb")
                with capture.open("wb") as dest:
                    while True:
                        chunk = request(stream, "guest-file-read", handle=handle, count=65536)
                        dest.write(base64.b64decode(chunk.get("buf-b64", "")))
                        if chunk["eof"]:
                            break
                request(stream, "guest-file-close", handle=handle)
            return
        time.sleep(1)
    raise TimeoutError("Guest tests timed out")


def boot(image, first, arch, usb=None, debug=None, welcome_only=False):
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "agent.sock"
        if arch == "arm64":
            machine = ["qemu-system-aarch64", "-machine", "virt,gic-version=3",
                       "-bios", "/usr/share/qemu-efi-aarch64/QEMU_EFI.fd",
                       "-device", "virtio-gpu-pci", "-device", "virtio-scsi-pci,id=scsi0",
                       "-drive", f"if=none,id=live,format=raw,media=cdrom,readonly=on,file={image}",
                       "-device", "scsi-cd,bus=scsi0.0,drive=live,bootindex=1"]
        elif usb:
            machine = ["qemu-system-x86_64", "-machine", "q35", "-vga", "virtio",
                       "-device", "qemu-xhci,id=controller",
                       "-drive", f"file={image},format=raw,id=stick,if=none,readonly=on",
                       "-device", "usb-storage,drive=stick,bus=controller.0,removable=on,bootindex=1"]
            if usb == "uefi":
                vars_file = Path(directory) / "vars.fd"
                shutil.copyfile("/usr/share/OVMF/OVMF_VARS_4M.fd", vars_file)
                machine += ["-drive", "if=pflash,unit=0,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd",
                            "-drive", f"if=pflash,unit=1,format=raw,file={vars_file}"]
        else:
            machine = ["qemu-system-x86_64", "-machine", "q35", "-vga", "virtio",
                       "-cdrom", str(image), "-boot", "d"]
        args = [*machine, "-cpu", "cortex-a72" if arch == "arm64" else "max", "-smp", "4", "-m", "3072" if arch == "amd64" else "4096",
                "-accel", "tcg,thread=multi", "-display", "none", "-nic", "none",
                "-device", "virtio-rng-pci", "-device", "virtio-serial-pci",
                "-chardev", f"socket,path={path},server=on,wait=off,id=agent",
                "-device", "virtserialport,chardev=agent,name=org.qemu.guest_agent.0",
                "-no-reboot"]
        if debug:
            debug.mkdir(parents=True, exist_ok=True)
            args += ["-serial", f"file:{debug}/serial.log", "-monitor", f"unix:{debug}/monitor,server=on,wait=off"]
        start = time.monotonic()
        vm = subprocess.Popen(args)
        try:
            with socket.socket(socket.AF_UNIX) as sock:
                sock.settimeout(150)
                while not path.exists():
                    if vm.poll() is not None or time.monotonic() - start > 15:
                        raise RuntimeError("QEMU did not start")
                    time.sleep(0.2)
                sock.connect(str(path))
                with sock.makefile("rwb", buffering=0) as stream:
                    wait_for_agent(stream, vm)
                    print(f"Boot {1 if first else 2} · guest agent ready after {time.monotonic()-start:.1f}s", flush=True)
                    check_guest(stream, first, usb, debug / "desktop.png" if debug else None, welcome_only)
                    print(f"Verified guest after {time.monotonic()-start:.1f}s in software emulation", flush=True)
                    request(stream, "guest-exec", path="/usr/bin/systemctl", arg=["poweroff"])
            if vm.wait(timeout=90) != 0:
                raise RuntimeError("QEMU failed to shut down cleanly")
        finally:
            if vm.poll() is None:
                vm.terminate()
                vm.wait(timeout=10)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("iso", type=Path)
    parser.add_argument("--arch", choices=("amd64", "arm64"), default="amd64")
    parser.add_argument("--usb", choices=("bios", "uefi", "both"), help="Boot an amd64 hybrid image as a USB stick")
    parser.add_argument("--optical-once", action="store_true", help="Check a single compatibility boot from CD")
    parser.add_argument("--welcome-only", action="store_true", help="Stop after Welcome, locale and desktop checks")
    parser.add_argument("--debug-dir", type=Path, help="Serial log and local monitor for diagnostic boots")
    args = parser.parse_args()
    iso = args.iso.resolve(strict=True)
    if args.usb and args.arch != "amd64":
        parser.error("The USB boot tests require amd64")
    if args.optical_once and args.usb:
        parser.error("Choose either USB or optical boot")
    if args.usb:
        modes = ("bios", "uefi") if args.usb == "both" else (args.usb,)
        for mode in modes:
            boot(iso, mode == "bios", args.arch, mode, args.debug_dir, args.welcome_only)
        print(f"PASS   Offline USB cold boot ({args.usb})")
    elif args.optical_once or args.welcome_only:
        boot(iso, True, args.arch, debug=args.debug_dir, welcome_only=args.welcome_only)
        print("PASS   Offline optical cold boot")
    else:
        for first in (True, False):
            boot(iso, first, args.arch, debug=args.debug_dir)
        print("PASS   Two offline cold boots with the same read-only ISO")
