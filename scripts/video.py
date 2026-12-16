"""Set up and run the local video tools."""

from collections.abc import Callable
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.request import urlopen


ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / ".tools"
MODULES = ROOT / "node_modules"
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
    for folder in ("input", "references", "library", "work", "output"):
        (ROOT / folder).mkdir(exist_ok=True)
    print(f"Python: {sys.executable}")
    print(f"Node.js: {node}")
    print(f"FFmpeg and FFprobe: {ffmpeg_dir / 'bin'}")


def main(args: list[str]) -> int:
    if not args or args[0] in ("-h", "--help"):
        print("Usage: python scripts/video.py {hyperframes|remotion} [arguments ...]")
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
    if engine not in RENDER_ENGINES:
        raise RuntimeError(f"Unknown video tool: {engine}")
    entry = RENDER_ENGINES[engine]
    if not node.is_file() or not entry.is_file():
        raise RuntimeError("Run setup.ps1 (Windows) or setup.sh (Linux) first.")
    return subprocess.run([node, entry, *command], env=env).returncode


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except KeyboardInterrupt:
        sys.exit(130)
    except (OSError, RuntimeError, subprocess.SubprocessError, shutil.ReadError, ValueError) as error:
        sys.exit(f"Video tools: {error}")
