"""Create a UTM 5 QEMU bundle with one immutable live filesystem."""
import argparse
import pathlib
import plistlib
import shutil
import uuid

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--arch", choices=["amd64", "arm64"], default="amd64")
parser.add_argument("--direct", type=pathlib.Path, help="ARM64 kernel, fast.cpio and filesystem.squashfs directory")
parser.add_argument("--output-dir", type=pathlib.Path, help="Place the new UTM bundle in this directory")
parser.add_argument("--utm", type=pathlib.Path, default=pathlib.Path("/Applications/UTM.app"))
args = parser.parse_args()
arm = args.arch == "arm64"
name = "Murshid OS ARM64" if arm else "Murshid OS"
if args.direct:
    if not arm:
        parser.error("--direct requires --arch arm64")
    name += " Fast"
output = pathlib.Path(__file__).resolve().parents[1] / "output"
bundle = (args.output_dir or output) / (name + ".utm")
image = output / f"murshid-os-0.2.3-{args.arch}.iso"
variables = args.utm / "Contents/Resources/qemu/edk2-arm-vars.fd"
if not image.is_file():
    raise SystemExit("Build the live ISO first.")
if bundle.exists():
    raise SystemExit("Existing UTM bundle left untouched. Move it before packaging a new VM.")
if arm and not args.direct and not variables.is_file():
    raise SystemExit("Specify the path to UTM.app with --utm for the ARM firmware template.")
vm_id = uuid.uuid4()
cfg = dict(
    ConfigurationVersion=4, Backend="QEMU",
    Information=dict(Name=name, UUID=str(vm_id).upper(), IconCustom=False, Icon="debian",
                     Notes="Murshid OS 0.2.3 · Live Linux · Shut down to discard the session."),
    System=dict(Architecture="aarch64" if arm else "x86_64", CPU="default" if arm else "max",
                CPUCount=4, CPUFlagsAdd=[], CPUFlagsRemove=[], Target="virt" if arm else "q35",
                MemorySize=8192, ForceMulticore=not arm, JITCacheSize=512),
    QEMU=dict(DebugLog=False, UEFIBoot=arm, Hypervisor=arm, RNGDevice=True, BalloonDevice=False,
              TPMDevice=False, RTCLocalTime=False, PS2Controller=not arm, MemoryLock=False, AdditionalArguments=[]),
    Display=[dict(Hardware="virtio-ramfb" if arm else "virtio-vga", DynamicResolution=False, NativeResolution=False,
                  UpscalingFilter="Linear", DownscalingFilter="Linear")],
    Drive=[dict(ImageName=image.name, ImageType="CD", Interface="SCSI" if arm else "IDE", InterfaceVersion=1,
                Identifier=str(uuid.uuid4()).upper(), ReadOnly=True)],
    Input=dict(UsbBusSupport="3.0", UsbSharing=False, MaximumUsbShare=0),
    Sharing=dict(ClipboardSharing=False, DirectoryShareMode="None", DirectoryShareReadOnly=True),
    Network=[dict(Mode="Emulated", Hardware="virtio-net-pci", IsolateFromHost=False,
                  MacAddress="52:54:00:" + vm_id.bytes[-3:].hex(":"), PortForward=[])],
    Serial=[dict(Mode="Ptty", Target="Auto")],
    Sound=[dict(Hardware="intel-hda")],
)
if args.direct:
    cfg["QEMU"]["UEFIBoot"] = False
    cfg["Display"][0]["Hardware"] = "virtio-gpu-pci"
    cfg["System"]["MemorySize"] = 6144
    cfg["Drive"] = []
    for filename, kind, interface in (
        ("vmlinuz", "LinuxKernel", "None"),
        ("fast.cpio", "LinuxInitrd", "None"),
        ("filesystem.squashfs", "Disk", "VirtIO"),
    ):
        if not (args.direct / filename).is_file():
            raise SystemExit(f"Missing direct boot file: {filename}")
        cfg["Drive"].append(dict(ImageName=filename, ImageType=kind, Interface=interface,
                                 InterfaceVersion=1, Identifier=str(uuid.uuid4()).upper(), ReadOnly=True))
(bundle / "Data").mkdir(parents=True)
if args.direct:
    for drive in cfg["Drive"]:
        shutil.copyfile(args.direct / drive["ImageName"], bundle / "Data" / drive["ImageName"])
else:
    if arm:
        shutil.copyfile(variables, bundle / "Data/efi_vars.fd")
    shutil.copyfile(image, bundle / "Data" / image.name)
(bundle / "config.plist").write_bytes(plistlib.dumps(cfg))
print(bundle)
