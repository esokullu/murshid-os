# Murshid OS 0.1

[Türkçe](README.tr-TR.md)

**Murshid is the desktop.** A live session opens with a system bar at the top and a single Hermes Webapp tab in Murshid. The main browser window fills the workspace. Terminal and other windows open above it.

The system runs from a read-only image and keeps changes in RAM. **Save your work somewhere else before shutting down.** The next cold boot starts a fresh session.

## Choose an image

This repository contains the source, patches and [build instructions](BUILD.md) (in Turkish). The build scripts write the ISO images and UTM bundles to `output/`.

| Target | Local build output | Boot method |
| --- | --- | --- |
| Intel or AMD PC | `output/murshid-os-0.1-amd64.iso` | Hybrid image for a bootable USB drive |
| Apple Silicon Mac | `output/Murshid OS ARM64 Fast.utm` | Direct Linux kernel boot in UTM |
| ARM64 virtual machine with UEFI | `output/murshid-os-0.1-arm64.iso` | Boot from the ISO as a virtual optical disc |

## Try it from a USB drive

1. Choose the file ending in `amd64.iso`. From the project directory, verify it with `(cd output && shasum -a 256 -c SHA256SUMS)`.
2. Use a disk imaging tool to write the ISO directly to a USB drive. **This erases everything on the target drive.** Double-check the drive before writing.
3. Select the USB drive in the computer’s boot menu. GRUB tries **Fast USB boot** first. If it fails to detect your hardware, restart and select **Live session (Compatibility mode)**.

Physical USB hardware and Secure Boot have yet to be tested.

## Try it on a Mac

On Apple Silicon, open `output/Murshid OS ARM64 Fast.utm` to add it to [UTM](https://getutm.app/), then start **Murshid OS ARM64 Fast**. [Apple’s hardware virtualization](https://docs.getutm.app/settings-qemu/qemu/#use-hypervisor) lets UTM boot the Linux kernel directly. Hermes and the desktop start in parallel. In three [boot tests](BUILD.md) on an Apple M4 Max with x64 emulation idle, the [Hermes setup screen](docs/tests/arm64-fast-hermes.png) appeared in about 10–11 seconds.

The Fast bundle’s only block device is the read-only SquashFS filesystem from the ISO. You can also build separate UTM test machines for ARM64 UEFI and x64 BIOS. All three configurations have shared folders and clipboard sharing disabled and use no writable system disk. The UEFI bundle keeps firmware variables in a separate file. UTM opens each bundle in place, so you may need to reopen it after moving it.

## Your first session

1. The system bar appears first, followed by Murshid. While **Opening Hermes…** is visible, the tab waits for the local gateway. Emulating x64 on Apple Silicon can take several minutes on first boot.
2. On **Let’s set up your agent**, choose a provider or select **I'll choose a provider later** to explore the Webapp. The image ships without a model, provider account or API key. The local interface works offline. Chatting with a cloud model requires a network connection and a provider account.
3. To end the session, click the power button in the upper right, select **Shut down** with the arrow keys and press Enter. A full shutdown clears the local session. Pausing, saving state or restoring a snapshot in UTM can preserve it.

| Action | Control |
| --- | --- |
| Reopen the default Hermes agent | **Hermes** on the top bar or Alt+H |
| Switch profiles | Right-click the pink Companion icon and choose a profile under **Hermes agents** |
| Show the desktop | Click the **Murshid OS** fez in the upper left or press Ctrl+Alt+B |
| Return to a hidden window | Alt+Tab |
| Check subscription quotas | Right-click the pink **WebBrain Companion** icon on the top bar |
| Connect a Compass plan | **WebBrain Compass → Sign in with email** in the Companion menu |
| Start Pi in a terminal | Press Alt+T, change to your project directory and run `pi` |
| Open Pi Web | **Developer IDE** in the Companion menu |
| Open a browser window | Ctrl+N |
| Close a tab | Ctrl+W. Closing the last tab in the main window opens **New Tab**. |
| Open a terminal | **>_** or Alt+T |
| Choose a network | Click the network indicator on the top bar |
| Mute or unmute audio | Click the speaker. Scroll over it to adjust the volume. |

On a Mac, use Option for Alt. Ctrl+Alt+T and Ctrl+Alt+H also work, although UTM may use Ctrl+Option to capture the pointer.

## Connect an existing Compass plan

Companion uses the same device ID as the WebBrain extension in Murshid’s default profile. Its menu automatically shows the plan and remaining quota for that ID. Each new live session gets a fresh ID, so you may initially see **Free** even if you have a paid plan in another browser.

1. Right-click the pink Companion icon and choose **WebBrain Compass → Sign in with email**. You can also open **Add a subscription → WebBrain Compass** in the panel.
2. Enter your billing email in the Compass portal. Click **Send magic link** and open the link in the email.
3. **Attach here** transfers your plan to this session. **The previous browser loses paid access and stops syncing its profile.** Click the button only if you want to transfer the plan. Companion checks every ten seconds for five minutes. After that, use **Refresh**.
4. To use your paid plan in Pi, wait for **Plan connected**, then turn on **Allow Pi Web and other local apps to use Compass**. This permission is off by default. Network access in Companion must be off. Local apps can then use Light (`compass`) and Max (`compass-max`) against your weekly quota.

A full shutdown clears the live profile and local permissions. **Your subscription stays attached to the last device ID.** To move it back, open the Compass portal in the browser you want to use and select **Attach here** again. You may need to sign in again to resume profile sync.

## Code with Pi and Pi Web

**Pi 1.12.0 and Pi Web 0.26.1 come preinstalled.** Both open offline. Cloud models require a connection and access to the relevant account.

To check your build, look for **Ready · 0.26.1** under **Developer IDE** in [Companion settings](docs/tests/pi-default-arm64.png). The test bundle labeled **Murshid OS ARM64 Fast - Pi Ready** includes both tools. Rebuilding an ISO leaves existing UTM bundles unchanged.

- **Terminal.** Run `pi` or `pi-web` from your project directory. In a fresh session both commands use Companion’s Pi profile. The terminal respects an existing `~/.pi/agent` directory or an explicit `PI_CODING_AGENT_DIR`.
- **Pi Web.** Right-click the pink icon and select **Developer IDE**. Pi Web opens in a new Murshid tab.
- **Model selection.** Companion keeps the model list up to date even while Pi Web is closed. A fresh profile defaults to **WebBrain Companion → WebBrain Compass Light** when available. If you pick another model, Pi remembers it when you reopen the app.
- **Stopping the server.** Choose **Stop Developer IDE** from the Companion menu. If you started the server in a terminal, press Ctrl+C there.

**Light on the Free plan** requires an explicit grant from WebBrain Cloud for Murshid OS. The current Cloud service rejects free Companion requests. When the service grants access, only Light turns on automatically. Local apps share the WebBrain extension’s weekly quota. You can turn off **Allow Pi and other local apps to use Compass Light**. Companion stops serving Compass to local apps while network sharing is enabled.

The Pi Web server starts when you open it. Turning off **Enable Pi Web** hides the tray shortcut. You can turn it back on without downloading anything.

By default, only this computer can reach Pi Web. Pi can edit files and run commands with the session user’s permissions. A full shutdown clears chats, settings and project files stored in RAM. Export anything you want to keep first. Both tools remain installed on the next boot.

## Managing windows and keyboard focus

When you close the front window, keyboard focus moves to the next open window. Closing the last floating window returns focus to Murshid. For example, after typing `exit` in Terminal you can press Ctrl+T to open a new tab without touching the mouse. Minimized windows stay hidden.

The main window has no minimize, maximize or close buttons. Alt+F4 leaves it open. Clicking the fez minimizes other windows and preserves their contents. Additional browser windows have standard window controls. If the browser exits, a supervisor restarts it. Session restore is on by default and reloads the last saved tabs from RAM during the same boot.

The build applies the [Linux desktop patch](browser/murshid-os.patch) only to the application archive inside the image. The `--murshid-os` flag activates it. Subscription percentages appear in the Companion menu. The percentage beside the speaker on the system bar is the volume level.

## How it works

- **Desktop.** labwc manages floating windows on Wayland. The desktop includes Waybar, foot, NetworkManager and PipeWire. The system signs in automatically as `murshid-os`, an unprivileged user. The [startup script](overlay/etc/xdg/labwc/autostart) selects the classic tab layout on first launch. You can change it in Murshid settings.
- **Browser.** Both architectures run the [Murshid 0.3.0 source preview](https://github.com/webbrain-one/webbrain/tree/c8f03308fea884ed504f506f99648105d81eb07b/apps/murshid) with WebBrain 58.4.0 and Blood. The fez on the system bar brings the desktop forward. Horizontal tabs start at the left edge of the browser. Both virtual machines use software rendering. The browser sandbox and Bubblewrap for Blood stay enabled.
- **Agent.** The ISO includes [Hermes 1.1.2](https://github.com/NousResearch/hermes-agent/releases/tag/v1.1.2), its Python environment and the prebuilt Webapp. The [launcher](overlay/usr/local/bin/murshid-os-start) opens the default profile. It passes the one-time link generated by Hermes to the same tab through a temporary directory readable only by the session user. The gateway listens only on `127.0.0.1:9120` inside the guest.
- **Companion.** The OS starts `0.8.0-murshid-os`, based on [Companion 0.8.0](https://github.com/webbrain-one/webbrain/releases/tag/systray-v0.8.0), at login. `MURSHID_COMPANION` points Murshid to that same executable. The OS-specific Hermes menu lists profiles through the Hermes CLI. Selecting a profile opens the Webapp. Murshid manages tab-reading and MCP pairing permissions separately.
- **Live system.** Debian 13 boots from read-only SquashFS. OverlayFS stores writes in RAM. Compatibility mode uses Debian live-boot. The design uses no persistent overlay, swap or hibernation. See the [build and test guide](BUILD.md) for details.

## Limits

A full shutdown ends the local RAM session. External services control the data you send them, including provider history. UTM may save a window preview on the Mac. The live session cannot protect against VM snapshots, the host operating system or untrusted hardware. The image includes QEMU Guest Agent for testing, which lets the host run commands inside the guest. An agent with shell access can also read files available to the same Linux user.

This prototype covers the local Hermes, Murshid and Companion workflow. Live model responses, authorized MCP reads, end-to-end page reading with Blood, Whisper, WebBrain Cloud and physical USB hardware are still on the [test plan](PROTOTIP.md) (in Turkish).
