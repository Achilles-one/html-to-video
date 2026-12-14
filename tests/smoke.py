import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import app
import encoder
from engine import Cancelled, Settings, render


def inspect(video, probe, w=1080, h=1440, fps=30, n=90):
    streams = json.loads(
        subprocess.check_output(
            [
                probe,
                "-v",
                "error",
                "-count_frames",
                "-show_streams",
                "-of",
                "json",
                video,
            ]
        )
    )["streams"]
    assert len(streams) == 1
    m = streams[0]
    assert (
        m["codec_name"],
        m["pix_fmt"],
        m["width"],
        m["height"],
        m["avg_frame_rate"],
        int(m["nb_read_frames"]),
    ) == ("h264", "yuv420p", w, h, f"{fps}/1", n), m
    assert abs(float(m["duration"]) - n / fps) < 0.00001
    data = video.read_bytes()
    assert 0 < data.index(b"moov") < data.index(b"mdat")
    print("verified", w, h, fps, n, m["duration"], flush=True)


def expect(error, fn):
    try:
        fn()
    except error:
        return
    raise AssertionError(f"expected {error}")


def test(out, ff, probe):
    html = out / "动画 作品.htm"
    shutil.copy(HERE / "fixture.html", html)
    small = Settings(160, 240, 2, 10, 0.4, 0.2)
    for change in [
        dict(width=111, dpr=1),
        dict(seconds=float("nan")),
        dict(fps=61),
        dict(warmup=-1),
        dict(width=4096, height=4096),
    ]:
        expect(ValueError, replace(small, **change).validate)
    expect(ValueError, lambda: render(out / "missing.html", out))
    empty = out / "empty.html"
    empty.touch()
    expect(ValueError, lambda: render(empty, out))
    expect(RuntimeError, lambda: render(html, html, small, True))
    expect(
        RuntimeError,
        lambda: render(html, out, small, True, executable_path=str(out / "absent.exe")),
    )
    with (
        patch.object(encoder, "APP", out),
        patch.object(encoder, "CACHE", out),
        patch.dict(os.environ, PATH=""),
    ):
        assert not encoder.ffmpeg_path()
        expect(RuntimeError, lambda: render(html, out))
        p, _ = render(html, out, replace(small, warmup=0), True)
        assert p.stat().st_size > 100
        broken = out / "bad.exe"
        broken.write_bytes(b"invalid")
        expect(RuntimeError, lambda: encoder.checked_encoder(str(broken)))
        expect(RuntimeError, lambda: encoder.verify(broken, encoder.EXE))
        with patch.object(
            subprocess,
            "run",
            return_value=subprocess.CompletedProcess([], 0, b"libx264rgb"),
        ):
            expect(RuntimeError, lambda: encoder.checked_encoder(str(broken)))
    p, v = render(html, out, Settings(browser="msedge"), ffmpeg=ff)
    assert "-2-preview" in p.name
    inspect(v, probe)
    with patch.object(
        shutil, "disk_usage", return_value=type("Disk", (), {"free": 0})()
    ):
        expect(RuntimeError, lambda: render(html, out, small, ffmpeg=ff))
    with patch("engine.checked_encoder", return_value=probe):
        expect(RuntimeError, lambda: render(html, out, small, ffmpeg=ff))
    assert not list(out.glob(".html-video-*"))
    data = v.read_bytes()
    for threshold in (0.2, 0.91):
        cancel = threading.Event()

        def progress(f, msg, cancel=cancel, threshold=threshold):
            if f and f >= threshold:
                cancel.set()

        expect(
            Cancelled,
            lambda cancel=cancel: render(html, out, small, False, ff, progress, cancel),
        )
        assert v.read_bytes() == data and len(list(out.glob("*.mp4"))) == 1
        assert not list(out.glob(".html-video-*"))
    for fps, warm in [(30, 1.2), (60, 0)]:
        _, clock = render(
            HERE / "clock.html", out, Settings(640, 64, 1, fps, 1, warm), ffmpeg=ff
        )
        inspect(clock, probe, 640, 64, fps, fps)
        pixels = subprocess.check_output(
            [
                ff,
                "-v",
                "error",
                "-i",
                clock,
                "-vf",
                "crop=640:2:0:30,format=gray",
                "-f",
                "rawvideo",
                "-",
            ]
        )
        positions = [
            next(x for x, y in enumerate(pixels[i : i + 640]) if y > 160)
            for i in range(0, len(pixels), 1280)
        ]
        print("clock", positions, flush=True)
        assert len(set(positions)) == fps
        assert all(
            abs(x * 10 - 1000 * (warm + i / fps)) <= 22 for i, x in enumerate(positions)
        )
    root = app.tk.Tk()
    gui = app.App(root)
    root.update()
    for ratio, w, h in [
        ("9:16", 1080, 1920),
        ("1:1", 1080, 1080),
        ("16:9", 1920, 1080),
        ("3:4", 1080, 1440),
    ]:
        gui.ratio.set(ratio)
        gui.preset()
        assert (gui.width.get(), gui.height.get()) == (str(w), str(h))
        if ratio != "3:4":
            _, video = render(
                html,
                out,
                Settings(w // 2, h // 2, 2, 10, 0.2, 0.1, headed=ratio == "1:1"),
                ffmpeg=ff,
            )
            inspect(video, probe, w, h, 10, 2)
    gui.out.set(str(out))
    gui.encoder.set(ff)
    gui.width.set("320")
    gui.height.set("480")
    gui.seconds.set(".2")
    with patch.object(
        app.filedialog,
        "askopenfilenames",
        side_effect=[[str(html)], [str(html), str(empty), str(HERE / "fixture.html")]],
    ):

        def wait_until(predicate):
            end = time.monotonic() + 90
            while not predicate():
                assert time.monotonic() < end, gui.log.get("1.0", "end")
                root.update()
                time.sleep(0.03)
            root.update()

        def wait_for_task():
            wait_until(lambda: gui.worker is None)

        before = set(out.iterdir())
        assert not hasattr(gui, "png")
        with (
            patch.object(app, "view_html") as view,
            patch.object(app, "render") as render_mock,
        ):
            gui.add()
            assert len(gui.files) == 1
            view.assert_not_called()
            render_mock.assert_not_called()
            with patch.object(app.messagebox, "askokcancel", return_value=False):
                gui.rows[0].view.invoke()
            assert gui.viewer_thread is None
        with patch.object(app.messagebox, "askokcancel", return_value=True):
            gui.rows[0].view.invoke()
            wait_until(lambda: "正在查看" in gui.status.cget("text"))
            gui.rows[0].view.invoke()
            wait_until(lambda: gui.viewer_thread is None)
            assert set(out.iterdir()) == before
        gui.add()
        assert len(gui.files) == 3
    with patch.object(app.messagebox, "askokcancel", return_value=True):
        gui.export.invoke()
    assert len(gui.rows) == 3
    wait_for_task()
    assert set(gui.completed) == {0, 2} and set(gui.failures) == {1}
    assert gui.progress["value"] == 100 and "失败" in gui.rows[1].label.cget("text")
    assert "失败 1" in gui.status.cget("text"), gui.log.get("1.0", "end")
    gui.export.invoke()
    assert not gui.tasks and gui.export.enabled
    with patch.object(app.messagebox, "askokcancel", return_value=True):
        gui.export.invoke()
        gui.export.invoke()
        wait_for_task()
    assert "已取消" in gui.status.cget("text")
    gui.export.invoke()
    gui.remove(1)
    assert len(gui.files) == 2 and empty.exists()
    gui.clear()
    assert not gui.files and html.exists()
    inspect(out / "fixture.mp4", probe, 320, 480, 30, 6)
    assert (out / "动画 作品-2.mp4").exists()
    png = app.tk.PhotoImage(file=str(out / "fixture-preview.png"), master=root)
    assert (png.width(), png.height()) == (320, 480)
    root.destroy()
    assert html.read_bytes() == (HERE / "fixture.html").read_bytes()
    assert not list(out.glob(".html-video-*"))
    print("PASS", flush=True)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="网页 测试%") as folder:
        test(
            Path(folder),
            os.environ.get("TEST_FFMPEG") or encoder.checked_encoder(),
            os.environ.get("TEST_FFPROBE") or shutil.which("ffprobe"),
        )
