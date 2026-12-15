"""在仓库根目录运行 python examples/package_script.py，独立打包教学示例。"""

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

root = Path(__file__).resolve().parents[1]
source = root / "examples/python-script"


def package_script(destination):
    archive = destination / "HTML-to-Video-Python-Script.zip"
    archive.parent.mkdir(exist_ok=True)
    # 只收录指定源文件，避免把用户网页、导出成品和虚拟环境带入下载包。
    with ZipFile(archive, "x", ZIP_DEFLATED) as package:
        for name in (
            "README.md",
            "convert.py",
            "requirements.txt",
            "批量预览.bat",
            "批量导出视频.bat",
            ".gitignore",
            "input/.gitkeep",
        ):
            package.write(source / name, "python-script/" + name)
        package.write(root / "LICENSE", "python-script/LICENSE")
    print(archive)


if __name__ == "__main__":
    package_script(root / "dist")
