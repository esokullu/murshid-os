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


def check_guest(stream, first, usb=None, capture=None):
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
    # No user is present in this disposable guest. Check the destination only.
    python3 - <<'PYTHON'
import json, time, sys
from pathlib import Path
session = Path(".config/Murshid/murshid-session.json")
state = 'no session'
for _ in range(310):
    try:
        windows = json.loads(session.read_text())["windows"]
        tabs = windows[0]["tabs"]
        state = (len(windows), len(tabs), windows[0].get("bounds") is None,
                 tabs[0].get("url", "").rstrip("#/") == "http://127.0.0.1:9120",
                 "Hermes" in tabs[0].get("title", ""))
        if (len(windows) == 1 and windows[0].get("bounds") is None and len(tabs) == 1 and
                tabs[0].get("url", "").rstrip("#/") == "http://127.0.0.1:9120" and
                "Hermes" in tabs[0].get("title", "")):
            break
    except (OSError, ValueError, KeyError, IndexError):
        pass
    time.sleep(1)
else:
    sys.exit(f"Expected one Hermes tab. Window count, tab count, maximized, local URL and title = {state}")
PYTHON
    test -s /run/murshid-os-boot/welcome.html
    systemctl is-active --quiet murshid-os-prepare.service
    echo 'OK     Murshid OS and early Hermes service'
    echo 'OK     Offline Murshid opens directly into Hermes'
    murshid-os-check --webapp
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
        assert not state["compass_connecting"] and not state.get("serve_compass")
        print("OK     Fresh Compass session ready, sharing off")
        break
    time.sleep(1)
else:
    raise SystemExit("Compass session was not shared by Murshid")
PYTHON
    export XDG_RUNTIME_DIR=/run/user/1000 WAYLAND_DISPLAY=wayland-0
    if [ "$3" = capture ]; then
        # The test VM has no NIC, private account or personal data. Only sample
        # the provider screen after the launch link has left the address bar.
        /usr/bin/python3 - <<'PYTHON'
import subprocess, time
for _ in range(55):
    frame = subprocess.check_output(["grim", "-t", "ppm", "-"])
    # The setup badge and the earlier connection progress bar share a color.
    # Check for the badge above the first provider row, not the progress bar.
    _, size, _, pixels = frame.split(bytes([10]), 3)
    width, height = map(int, size.split())
    y = height // 2 + 38
    if pixels[y * width * 3:(y + 32) * width * 3].count(bytes((0, 0, 242))) > 1000:
        break
    time.sleep(2)
else:
    raise SystemExit("Expected the Hermes provider choices")
subprocess.run(["grim", "-l", "1", "/run/user/1000/desktop.png"], check=True)
PYTHON
    fi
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
    foot -T Probe /usr/bin/sleep 60 >/dev/null 2>&1 &
    timeout 30 wlrctl toplevel waitfor app_id:foot state:active
    murshid-os-focus
    timeout 10 wlrctl toplevel waitfor app_id:foot state:minimized
    wlrctl toplevel find app_id:murshid 'title:Murshid OS' state:active
    wlrctl toplevel close app_id:foot
    echo 'OK     Floating terminal and return via Murshid OS logo'
    wlrctl toplevel minimize app_id:murshid 'title:Murshid OS'
    timeout 10 wlrctl toplevel waitfor app_id:murshid 'title:Murshid OS' state:unminimized
    echo 'OK     Desktop survives compositor minimize'
    for folder in . .config/Murshid .config/webbrain-companion .hermes; do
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
    # Pi Web opens another tab. Run this last, after the Hermes focus tests.
    pi_test = Path(__file__).with_name("test-pi.py").read_text()
    script += "\npython3 - <<'CHECK_PI'\n" + pi_test + "\nCHECK_PI\n"
    args = ["-u", "murshid-os", "--", "/bin/sh", "-ec", script, "probe",
            "first" if first else "second", usb or "optical", "capture" if capture else "skip"]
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


def boot(image, first, arch, usb=None, debug=None):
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
                    check_guest(stream, first, usb, debug / "desktop.png" if debug else None)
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
            boot(iso, mode == "bios", args.arch, mode, args.debug_dir)
        print(f"PASS   Offline USB cold boot ({args.usb})")
    elif args.optical_once:
        boot(iso, True, args.arch, debug=args.debug_dir)
        print("PASS   Offline optical cold boot")
    else:
        for first in (True, False):
            boot(iso, first, args.arch, debug=args.debug_dir)
        print("PASS   Two offline cold boots with the same read-only ISO")
