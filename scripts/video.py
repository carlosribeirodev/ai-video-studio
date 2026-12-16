"""Set up and run the local video tools."""

from collections.abc import Callable
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from tempfile import TemporaryDirectory
from urllib.request import urlopen


ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / ".tools"
MODULES = ROOT / "node_modules"
GPU_PROFILE = ROOT / "gpu.local.json"
GPU_PROFILE_VERSION = 1
RENDER_ENGINES = {
    "hyperframes": MODULES / "hyperframes" / "bin" / "hyperframes.mjs",
    "remotion": MODULES / "@remotion" / "cli" / "remotion-cli.js",
}
FFMPEG_RELEASES = {
    "win32": (
        "https://github.com/GyanD/codexffmpeg/releases/download/9.1/"
        "ffmpeg-9.1-essentials_build.zip",
        "b9bbbb3acece000cbeec994f856649354e52c773807841e78908374b24d658fd",
    ),
    "linux": (
        "https://github.com/FFmpeg-Builds/FFmpeg-Builds/releases/download/"
        "autobuild-2026-11-30-12-45/ffmpeg-n9.1-7-gb19b76de55-linux64-gpl-9.1.tar.xz",
        "1baa4ab43583a6c9882e7c7e61ed3bf16f8f09254c9a4265d616c30fe1fdf173",
    ),
}
NODE_RELEASES = {
    "win32": (
        "https://nodejs.org/dist/v24.24.0/node-v24.24.0-win-x64.zip",
        "97cde0e6f2bfc44422cdb37ea507ca06f257b8bd70852ee532d44684e46561fc",
    ),
    "linux": (
        "https://nodejs.org/dist/v24.24.0/node-v24.24.0-linux-x64.tar.xz",
        "e18f625c59096773a08eabc889e41a9b44a265478ca3ad36441b66f8216dde17",
    ),
}


def archive_name(url: str) -> str:
    return url.rsplit("/", 1)[-1]


def install_path(tool: str, url: str) -> Path:
    distribution = archive_name(url).removesuffix(".zip").removesuffix(".tar.xz")
    return TOOLS / tool / distribution


def verify_ffmpeg(directory: Path) -> None:
    suffix = ".exe" if sys.platform == "win32" else ""
    ffmpeg = directory / "bin" / f"ffmpeg{suffix}"
    ffprobe = directory / "bin" / f"ffprobe{suffix}"

    filters = subprocess.check_output([ffmpeg, "-hide_banner", "-filters"], timeout=30)
    encoders = subprocess.check_output([ffmpeg, "-hide_banner", "-encoders"], timeout=30)
    required_encoders = [b"libx264"]
    if sys.platform == "win32":
        required_encoders.extend([b"h264_nvenc", b"h264_amf"])

    missing = [name for name in (b"loudnorm", b"silencedetect") if name not in filters.split()]
    missing.extend(name for name in required_encoders if name not in encoders.split())
    if missing:
        names = b", ".join(missing).decode("ascii")
        raise RuntimeError(f"FFmpeg is missing required capabilities: {names}")
    subprocess.run([ffprobe, "-version"], stdout=subprocess.DEVNULL, check=True, timeout=30)


def install_archive(
    tool: str, url: str, expected_sha256: str, verify: Callable[[Path], None] | None = None,
) -> None:
    destination = install_path(tool, url)
    if destination.is_dir():
        if verify:
            verify(destination)
        return

    destination.parent.mkdir(parents=True, exist_ok=True)
    name = archive_name(url)
    print(f"Downloading {name}...", flush=True)
    with TemporaryDirectory(prefix=".download-", dir=destination.parent) as temporary:
        staging = Path(temporary)
        archive = staging / name
        with urlopen(url, timeout=60) as response, archive.open("wb") as output:
            shutil.copyfileobj(response, output)
        with archive.open("rb") as downloaded:
            if hashlib.file_digest(downloaded, "sha256").hexdigest() != expected_sha256:
                raise RuntimeError(f"SHA-256 mismatch for {name}.")

        extracted = staging / "extracted"
        if archive.suffix == ".xz":
            shutil.unpack_archive(archive, extracted, filter="data")
        else:
            shutil.unpack_archive(archive, extracted)
        (package,) = extracted.iterdir()
        if verify:
            verify(package)
        try:
            package.rename(destination)
        except OSError:
            if not destination.is_dir():
                raise


def node_paths(node_dir: Path) -> tuple[Path, Path]:
    if sys.platform == "win32":
        return node_dir / "node.exe", node_dir / "node_modules" / "npm" / "bin" / "npm-cli.js"
    return node_dir / "bin" / "node", node_dir / "lib" / "node_modules" / "npm" / "bin" / "npm-cli.js"


def tool_environment(node: Path, ffmpeg_bin: Path) -> dict[str, str]:
    env = os.environ.copy()
    suffix = ".exe" if sys.platform == "win32" else ""
    env.update({
        "PATH": os.pathsep.join((str(node.parent), str(ffmpeg_bin), env.get("PATH", ""))),
        "npm_config_cache": str(TOOLS / "npm-cache"),
        "npm_config_update_notifier": "false",
        "HYPERFRAMES_CACHE_DIR": str(TOOLS / "hyperframes-cache"),
        "HYPERFRAMES_CONFIG_DIR": str(TOOLS / "hyperframes-config"),
        "HYPERFRAMES_FFMPEG_PATH": str(ffmpeg_bin / f"ffmpeg{suffix}"),
        "HYPERFRAMES_FFPROBE_PATH": str(ffmpeg_bin / f"ffprobe{suffix}"),
        "HYPERFRAMES_SKIP_SKILLS": "1",
        "HYPERFRAMES_NO_UPDATE_CHECK": "1",
        "DO_NOT_TRACK": "1",
    })
    return env


def install_packages(node: Path, npm: Path, env: dict[str, str]) -> None:
    lock = (ROOT / "package-lock.json").read_bytes()
    # Keep Remotion's downloaded browser in node_modules across unchanged setups.
    marker = MODULES / ".ai-video-studio-lock"
    fingerprint = f"{node.relative_to(TOOLS)} {hashlib.sha256(lock).hexdigest()}\n"
    if (
        marker.is_file()
        and marker.read_text(encoding="utf-8") == fingerprint
        and all(entry.is_file() for entry in RENDER_ENGINES.values())
    ):
        return
    subprocess.run(
        [node, npm, "ci", "--prefer-offline", "--no-audit", "--no-fund"],
        cwd=ROOT, env=env, check=True,
    )
    marker.write_text(fingerprint, encoding="utf-8")


def read_gpu_profile() -> dict | None:
    try:
        profile = json.loads(GPU_PROFILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if (
        isinstance(profile, dict)
        and profile.get("version") == GPU_PROFILE_VERSION
        and profile.get("platform") == sys.platform
        and profile.get("ffmpeg_build") == FFMPEG_RELEASES[sys.platform][0]
        and isinstance(profile.get("encoding_tests"), list)
    ):
        return profile
    return None


def run_probe(args: list, env: dict[str, str], timeout: int) -> tuple[bool, str]:
    try:
        result = subprocess.run(
            args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, encoding="utf-8", errors="replace",
            env=env, timeout=timeout,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        return False, str(error)
    return result.returncode == 0, result.stdout.strip()


def gpu_adapters(env: dict[str, str]) -> tuple[list[str], list[Path]]:
    if sys.platform == "win32":
        ok, output = run_probe([
            "powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
            "[Console]::OutputEncoding = [Text.Encoding]::UTF8; "
            "(Get-CimInstance Win32_VideoController -ErrorAction Stop).Name",
        ], env, 15)
        return output.splitlines() if ok else [], []

    adapters, amd_devices = [], []
    vendors = {"0x1002": "AMD", "0x10de": "NVIDIA"}
    for node in sorted(Path("/sys/class/drm").glob("renderD*")):
        try:
            vendor = (node / "device/vendor").read_text().strip()
            device = (node / "device/device").read_text().strip()
        except OSError:
            continue
        if vendor in vendors:
            adapters.append(f"{vendors[vendor]} ({device}, {node.name})")
        if vendor == "0x1002":
            amd_devices.append(Path("/dev/dri") / node.name)
    return adapters, amd_devices


def configure_gpu(
    node: Path, ffmpeg_dir: Path, env: dict[str, str], *, refresh: bool = False,
) -> None:
    if not refresh and read_gpu_profile() is not None:
        print(f"Using saved GPU test: {GPU_PROFILE}")
        return

    print("Testing GPU encoding and browser acceleration...", flush=True)
    suffix = ".exe" if sys.platform == "win32" else ""
    ffmpeg = ffmpeg_dir / "bin" / f"ffmpeg{suffix}"
    adapters, amd_devices = gpu_adapters(env)
    candidates = [("NVIDIA", "h264_nvenc", None), ("AMD", "h264_amf", None)]
    candidates.extend(("AMD", "h264_vaapi", str(device)) for device in amd_devices)
    tests = []
    for vendor, encoder, device in candidates:
        input_args = ["-vaapi_device", device] if device else []
        filter_args = ["-vf", "format=nv12,hwupload"] if device else ["-pix_fmt", "yuv420p"]
        ok, output = run_probe([
            ffmpeg, "-hide_banner", "-v", "error", "-xerror", *input_args,
            "-f", "lavfi", "-i", "testsrc2=size=320x240:rate=30",
            "-frames:v", "12", *filter_args, "-c:v", encoder, "-f", "null", "-",
        ], env, 20)
        tests.append({
            "vendor": vendor, "encoder": encoder, "device": device,
            "passed": ok, "error": None if ok else output[-2000:],
        })

    gl = "angle" if sys.platform == "win32" else "angle-egl"
    webgl, browser_output = run_probe([
        node, ROOT / "scripts/probe-browser-gpu.cjs", gl,
    ], env, 45)
    preferred = next((test for test in tests if test["passed"]), None)
    profile = {
        "version": GPU_PROFILE_VERSION,
        "platform": sys.platform,
        "ffmpeg_build": FFMPEG_RELEASES[sys.platform][0],
        "tested_at": datetime.now(timezone.utc).isoformat(),
        "adapters": adapters,
        "encoding_tests": tests,
        "preferred_h264_encoder": preferred["encoder"] if preferred else "libx264",
        "preferred_h264_device": preferred["device"] if preferred else None,
        "remotion_gl": gl if webgl else None,
        "remotion_gpu_report": browser_output[-4000:],
    }
    with TemporaryDirectory(prefix=".gpu-", dir=TOOLS) as directory:
        staging = Path(directory) / GPU_PROFILE.name
        staging.write_text(json.dumps(profile, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        staging.replace(GPU_PROFILE)
    print(f"GPU test saved: {GPU_PROFILE} (H.264: {profile['preferred_h264_encoder']})")


def render_gpu_flags(engine: str, command: list[str]) -> list[str]:
    if not command or command[0] != "render" or any(
        arg in {"-h", "--help", "--"} for arg in command
    ):
        return []
    profile = read_gpu_profile()
    if profile is None:
        return []
    flags = {arg.partition("=")[0] for arg in command[1:] if arg.startswith("-")}
    encoder = profile.get("preferred_h264_encoder")
    if engine == "remotion":
        automatic = []
        gl = profile.get("remotion_gl")
        if gl in ("angle", "angle-egl") and not flags & {"--gl", "--browser-executable"}:
            automatic.append(f"--gl={gl}")
        if encoder == "h264_nvenc" and not flags & {"--hardware-acceleration", "--codec"}:
            automatic.append("--hardware-acceleration=if-possible")
        return automatic
    if encoder in ("h264_nvenc", "h264_amf", "h264_vaapi"):
        incompatible = {
            "--gpu", "--no-gpu", "--docker", "--format", "--hdr", "--chroma-subsampling",
        }
        if not (flags & incompatible):
            return ["--gpu"]
    return []


def setup(node: Path, npm: Path, ffmpeg_dir: Path, env: dict[str, str]) -> None:
    TOOLS.mkdir(exist_ok=True)
    with (TOOLS / "video-setup.lock").open("a+b") as lock:
        # npm ci replaces node_modules and its browser cache, so setups must not overlap.
        try:
            if sys.platform == "win32":
                import msvcrt

                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            raise RuntimeError("Another video setup is running in this checkout.") from error

        install_archive("ffmpeg", *FFMPEG_RELEASES[sys.platform], verify=verify_ffmpeg)
        install_archive("node", *NODE_RELEASES[sys.platform])
        install_packages(node, npm, env)
        for engine, entry in RENDER_ENGINES.items():
            print(f"Preparing the {engine} browser...", flush=True)
            subprocess.run([node, entry, "browser", "ensure"], cwd=ROOT, env=env, check=True)
        configure_gpu(node, ffmpeg_dir, env)
    for folder in ("input", "references", "library", "work", "output"):
        (ROOT / folder).mkdir(exist_ok=True)
    print(f"Python: {sys.executable}")
    print(f"Node.js: {node}")
    print(f"FFmpeg and FFprobe: {ffmpeg_dir / 'bin'}")


def main(args: list[str]) -> int:
    if not args or args[0] in ("-h", "--help"):
        print("Usage: python scripts/video.py {setup|gpu [--refresh]|hyperframes|remotion} [arguments ...]")
        return 0
    if sys.platform not in FFMPEG_RELEASES:
        raise RuntimeError("The portable video tools are packaged for Windows and Linux x64.")
    engine, *command = args
    ffmpeg_dir = install_path("ffmpeg", FFMPEG_RELEASES[sys.platform][0])
    node_dir = install_path("node", NODE_RELEASES[sys.platform][0])
    node, npm = node_paths(node_dir)
    env = tool_environment(node, ffmpeg_dir / "bin")
    if engine == "setup" and not command:
        setup(node, npm, ffmpeg_dir, env)
        return 0
    if engine == "gpu" and command in ([], ["--refresh"]):
        suffix = ".exe" if sys.platform == "win32" else ""
        if not all(path.is_file() for path in (
            node, RENDER_ENGINES["remotion"], ffmpeg_dir / "bin" / f"ffmpeg{suffix}",
        )):
            raise RuntimeError("Run setup.ps1 (Windows) or setup.sh (Linux) first.")
        configure_gpu(node, ffmpeg_dir, env, refresh=bool(command))
        return 0
    if engine not in RENDER_ENGINES:
        raise RuntimeError(f"Unknown video tool: {engine}")
    entry = RENDER_ENGINES[engine]
    if not node.is_file() or not entry.is_file():
        raise RuntimeError("Run setup.ps1 (Windows) or setup.sh (Linux) first.")
    gpu_flags = render_gpu_flags(engine, command)
    code = subprocess.run([node, entry, *command, *gpu_flags], env=env).returncode
    if code > 0 and gpu_flags:
        print("Render failed with automatic GPU options. Retrying with engine defaults.", file=sys.stderr)
        return subprocess.run([node, entry, *command], env=env).returncode
    return code


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except KeyboardInterrupt:
        sys.exit(130)
    except (OSError, RuntimeError, subprocess.SubprocessError, shutil.ReadError, ValueError) as error:
        sys.exit(f"Video tools: {error}")
