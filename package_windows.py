"""Build the Windows standard ZIP and test both encoder locations."""

import argparse
import hashlib
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile
from importlib.metadata import distribution
from pathlib import Path

import encoder
from app import VERSION
from studio import logo

sys.path.insert(0, str(Path(__file__).resolve().parent / "tests"))
from smoke import inspect

NAME = "HTML-to-Video"
BASE = f"{NAME}-v{VERSION}-Windows-x64"
ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
BUILD = ROOT / "build"


def licenses(folder):
    dst = folder / "licenses"
    shutil.copytree(ROOT / "licenses", dst)
    for item in ["Tcl", "OpenSSL", "Expat", "libffi", "FFmpeg-GPLv3", "FFmpeg-version"]:
        assert (dst / f"{item}.txt").stat().st_size > 500
    prefix = Path(sys.base_prefix)
    shutil.copy(prefix / "LICENSE.txt", dst / "Python.txt")
    shutil.copy(prefix / "tcl/tk8.6/license.terms", dst / "Tk.txt")
    for name in ("greenlet", "playwright", "pyinstaller"):
        dist = distribution(name)
        found = False
        for item in dist.files:
            if ".dist-info/licenses/" in str(item):
                shutil.copy(dist.locate_file(item), dst / f"{name}-{item.name}")
                found = True
        assert found, name
    driver = folder / "_internal/playwright/driver"
    for f in (
        "LICENSE",
        "package/LICENSE",
        "package/NOTICE",
        "package/ThirdPartyNotices.txt",
    ):
        shutil.copy(driver / f, dst / ("driver-" + f.replace("/", "-")))
    assert (driver / "node.exe").is_file() and (driver / "package/cli.js").is_file()
    for f in (
        "README.md",
        "THIRD_PARTY.md",
        "CHANGELOG.md",
    ):
        shutil.copy(f, folder)
    for image in ("main.png", "batch.png"):
        rel = Path("docs/screenshots") / image
        (folder / rel.parent).mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / rel, folder / rel)
    if (ROOT / "LICENSE").is_file():
        shutil.copy(ROOT / "LICENSE", folder)


def run_test(folder, work, expected, probe):
    exe = folder / (NAME + ".exe")
    env = dict(
        os.environ,
        PATH=str(Path(os.environ["SystemRoot"]) / "System32"),
        LOCALAPPDATA=str(work / "profile"),
        PYTHONPATH="",
        PYTHONHOME="",
    )
    target = work / ("preview" if expected is None else "export")
    mode = "--preview-test" if expected is None else "--smoke-test"
    proc = subprocess.run(
        [exe, mode, ROOT / "tests/fixture.html", target],
        cwd=work,
        env=env,
        timeout=300,
        check=False,
    )
    log = (target / "smoke.log").read_text(encoding="utf8")
    if proc.returncode or "PASS" not in log:
        raise RuntimeError(log)
    print(log.splitlines()[:3], flush=True)
    with (target / "fixture-preview.png").open("rb") as image:
        header = image.read(24)
        assert header.startswith(b"\x89PNG\r\n\x1a\n")
        assert struct.unpack(">II", header[16:24]) == (1080, 1440)
    if expected:
        assert f"FFmpeg: {expected}" in log, log
        inspect(target / "fixture.mp4", probe)
    else:
        assert "Viewer: visible, native viewport" in log
        assert "FFmpeg:" not in log and not list(target.glob("*.mp4"))


def package(folder, tools, local):
    suffix = "-LOCAL-ONLY" if local else ""
    with tempfile.TemporaryDirectory(dir=BUILD, prefix="解压 验收 ") as tmp:
        work = Path(tmp)
        if local:
            (folder / "bin").mkdir()
            shutil.copy(tools / "bin/ffmpeg.exe", folder / "bin")
            shutil.copy(tools / "README.txt", folder / "licenses/FFmpeg-build.txt")
            (folder / "LOCAL-ONLY.txt").write_text(
                "仅供本机验收。禁止上传或再分发。", encoding="utf8"
            )
        archive = Path(
            shutil.make_archive(str(work / (BASE + suffix)), "zip", folder.parent, NAME)
        )
        with zipfile.ZipFile(archive) as z:
            assert not any(
                Path(n).suffix.lower() in (".mp4", ".log", ".spec")
                or (
                    n.lower().endswith(".zip")
                    and n != NAME + "/_internal/base_library.zip"
                )
                or Path(n).name.lower() in ("chrome.exe", "msedge.exe", "ffprobe.exe")
                for n in z.namelist()
            )
            assert [n for n in z.namelist() if n.lower().endswith("/ffmpeg.exe")] == (
                [NAME + "/bin/ffmpeg.exe"] if local else []
            )
            z.extractall(work)
        extracted = work / NAME
        probe = tools / "bin/ffprobe.exe"
        if local:
            ff = extracted / "bin/ffmpeg.exe"
            encoder.verify(ff, encoder.EXE)
            run_test(extracted, work, ff, probe)
        else:
            run_test(extracted, work, None, probe)
            cache = work / "profile/HTML-to-Video/9.1/bin"
            cache.mkdir(parents=True)
            shutil.copy(tools / "bin/ffmpeg.exe", cache)
            run_test(extracted, work, cache / "ffmpeg.exe", probe)
        if not local:
            with archive.open("rb") as f:
                digest = hashlib.file_digest(f, "sha256").hexdigest()
            archive.replace(DIST / archive.name)
            (DIST / (archive.name + ".sha256")).write_text(
                f"{digest}  {archive.name}\n", encoding="ascii"
            )
            print(archive.name, digest, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--candidate",
        action="store_true",
        help="Stage public Windows assets in dist/github/Releases",
    )
    args = parser.parse_args()
    if args.candidate:
        DIST = DIST / "github" / "Releases"
    if not __debug__:
        raise RuntimeError("Tests require assertions enabled")
    os.chdir(ROOT)
    from examples.package_script import package_script

    BUILD.mkdir(exist_ok=True)
    DIST.mkdir(exist_ok=True, parents=True)
    if (DIST / "HTML-to-Video-Python-Script.zip").exists():
        raise FileExistsError(f"请先将 {DIST} 中已有的 Python 脚本 ZIP 改名保存")
    archive = BUILD / "gyan.zip"
    tools = BUILD / "verified-9.1"
    encoder.prepare(
        tools,
        lambda: None,
        lambda _, msg: print(msg) if "MB" not in msg else None,
        archive if archive.exists() else None,
        probe=True,
    )
    assert (tools / "LICENSE").read_bytes() == Path(
        "licenses/FFmpeg-GPLv3.txt"
    ).read_bytes()
    ff = tools / "bin/ffmpeg.exe"
    config = subprocess.check_output([ff, "-version"], text=True)
    assert (
        config.strip()
        == Path("licenses/FFmpeg-version.txt").read_text(encoding="utf-8-sig").strip()
    )
    subprocess.run(
        [sys.executable, "-u", "tests/smoke.py"],
        check=True,
        env=dict(
            os.environ, TEST_FFMPEG=str(ff), TEST_FFPROBE=str(tools / "bin/ffprobe.exe")
        ),
    )
    with tempfile.TemporaryDirectory(dir=BUILD, prefix="stage-") as tmp:
        stage = Path(tmp)
        sizes = (16, 24, 32, 48, 64)
        header = struct.pack("<HHH", 0, 1, len(sizes))
        offset = 6 + 16 * len(sizes)
        icons = b""
        for size in sizes:
            png = logo(size)
            header += struct.pack(
                "<BBBBHHII", size, size, 0, 0, 1, 32, len(png), offset + len(icons)
            )
            icons += png
        (stage / "app.ico").write_bytes(header + icons)
        subprocess.run(
            [
                sys.executable,
                "-m",
                "PyInstaller",
                "--clean",
                "--onedir",
                "--windowed",
                "--noupx",
                "--icon",
                stage / "app.ico",
                "--name",
                NAME,
                "--distpath",
                stage,
                "--specpath",
                stage,
                "--workpath",
                stage / "work",
                ROOT / "app.py",
            ],
            check=True,
        )
        folder = stage / NAME
        licenses(folder)
        package(folder, tools, False)
        package(folder, tools, True)
        package_script(stage)
        (stage / "HTML-to-Video-Python-Script.zip").rename(
            DIST / "HTML-to-Video-Python-Script.zip"
        )
