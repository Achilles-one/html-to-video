"""Pinned upstream download. Never execute an unverified archive member."""

import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

APP = (
    Path(sys.executable if getattr(sys, "frozen", False) else __file__).resolve().parent
)
CACHE = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "HTML-to-Video" / "9.1"
URL = "https://github.com/GyanD/codexffmpeg/releases/download/9.1/ffmpeg-9.1-essentials_build.zip"
ARCHIVE = "b9bbbb3acece000cbeec994f856649354e52c773807841e78908374b24d658fd"
EXE = "ed8f66cb877087a96f5bbb40a2944f0e764f2ad8870d5cb647360d912e62bc07"
PROBE = "df0199f606faa88e9ad192732a7c3987acfb647663534c297772e17730611a08"
FLAGS = getattr(subprocess, "CREATE_NO_WINDOW", 0)


class Cancelled(Exception):
    pass


def verify(path, expected):
    with path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != expected:
            raise RuntimeError(f"{path.name} 校验失败，请重新获取可信版本。")


def prepare(folder, check, report, archive=None, probe=False):
    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        if archive is None:
            archive = Path(tmp) / "ffmpeg.zip"
            report(None, "正在下载 FFmpeg 9.1…")
            try:
                with (
                    urllib.request.urlopen(URL, timeout=30) as src,
                    archive.open("wb") as dst,
                ):
                    while chunk := src.read(1024 * 1024):
                        check()
                        if dst.tell() > 125_000_000:
                            raise RuntimeError("下载大小异常，已中止。")
                        dst.write(chunk)
                        report(None, f"已下载 {dst.tell() // 1048576} MB")
            except OSError as exc:
                raise RuntimeError(
                    f"下载失败，请检查网络或手动选择 FFmpeg。{exc}"
                ) from exc
        verify(archive, ARCHIVE)
        members = [("LICENSE", None), ("README.txt", None), ("bin/ffmpeg.exe", EXE)]
        if probe:
            members.append(("bin/ffprobe.exe", PROBE))
        with zipfile.ZipFile(archive) as z:
            for name, digest in members:
                check()
                target = folder / name
                target.parent.mkdir(exist_ok=True)
                staged = Path(tmp) / target.name
                with (
                    z.open("ffmpeg-9.1-essentials_build/" + name) as src,
                    staged.open("wb") as dst,
                ):
                    shutil.copyfileobj(src, dst)
                if digest:
                    verify(staged, digest)
                staged.replace(target)


def ffmpeg_path(custom=""):
    for path in (
        Path(custom).expanduser(),
        APP / "bin/ffmpeg.exe",
        CACHE / "bin/ffmpeg.exe",
    ):
        if path.is_file():
            return str(path.resolve())
    # Avoid Windows implicitly searching the current working directory.
    for directory in os.get_exec_path():
        if os.path.isabs(directory):
            candidate = Path(directory) / (
                "ffmpeg.exe" if os.name == "nt" else "ffmpeg"
            )
            if candidate.is_file():
                return str(candidate.resolve())


def checked_encoder(custom=""):
    path = ffmpeg_path(custom)
    if not path:
        raise RuntimeError("未找到 FFmpeg，请下载或选择 ffmpeg.exe。PNG 预览仍可用。")
    if Path(path) == CACHE / "bin/ffmpeg.exe" or (
        Path(path) == APP / "bin/ffmpeg.exe" and (APP / "LOCAL-ONLY.txt").exists()
    ):
        verify(Path(path), EXE)
    try:
        result = subprocess.run(
            [path, "-hide_banner", "-encoders"],
            capture_output=True,
            check=False,
            timeout=10,
            creationflags=FLAGS,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise RuntimeError(
            f"FFmpeg 无法启动，请检查文件、权限和 x64 架构。{exc}"
        ) from exc
    if result.returncode:
        raise RuntimeError("FFmpeg 检测失败，文件可能损坏或缺少运行库。")
    if b"libx264" not in result.stdout.split():
        raise RuntimeError("该 FFmpeg 不支持 libx264，请选择支持 H.264 的版本。")
    return path
