import subprocess
import sys
import os
from pathlib import Path


def check_ffmpeg() -> bool:
    """Check if ffmpeg is available in PATH."""
    try:
        subprocess.run(
            ["ffmpeg", "-version"],
            capture_output=True,
            check=True,
            creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0,
        )
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False


def convert_webm_to_gif(input_path: Path, output_path: Path) -> bool:
    """Convert a single .webm to .gif using ffmpeg two-pass palette pipeline.

    Transparent areas are filled with white background.
    """
    palette_path = input_path.parent / f"._{input_path.stem}_palette.png"
    creationflags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0

    # Step 1: generate palette
    palette_cmd = [
        "ffmpeg",
        "-i", str(input_path),
        "-vf", "palettegen=stats_mode=diff",
        "-frames:v", "1", "-update", "1",
        "-y",
        str(palette_path),
    ]
    result = subprocess.run(palette_cmd, capture_output=True, creationflags=creationflags)
    if result.returncode != 0:
        palette_path.unlink(missing_ok=True)
        return False

    # Step 2: generate GIF with white background for transparent areas
    gif_cmd = [
        "ffmpeg",
        "-i", str(input_path),
        "-i", str(palette_path),
        "-lavfi",
        "[0:v]format=rgba,split[orig][copy];"
        "[copy]drawbox=x=0:y=0:w=iw:h=ih:color=white:t=fill[bg];"
        "[bg][orig]overlay=format=auto[fg];[fg][1:v]paletteuse=dither=bayer:bayer_scale=5",
        "-y",
        str(output_path),
    ]
    result = subprocess.run(gif_cmd, capture_output=True, creationflags=creationflags)

    palette_path.unlink(missing_ok=True)
    return result.returncode == 0


def main():
    if not check_ffmpeg():
        print("错误: 未找到 ffmpeg，请确认已安装并加入 PATH。")
        input("按 Enter 退出...")
        sys.exit(1)

    files = sys.argv[1:]
    if not files:
        print("用法: 将 .webm 文件拖拽到 convert.bat 上")
        print("或在命令行: python convert.py <file1.webm> <file2.webm> ...")
        input("按 Enter 退出...")
        sys.exit(0)

    success = 0
    failed = 0
    skipped = 0

    for filepath in files:
        path = Path(filepath)
        if path.suffix.lower() != ".webm":
            print(f"[跳过] {path.name} — 非 .webm 文件")
            skipped += 1
            continue

        output_dir = path.parent / "gif_output"
        output_dir.mkdir(exist_ok=True)
        output_path = output_dir / f"{path.stem}.gif"

        print(f"[转换中] {path.name} ...")
        if convert_webm_to_gif(path, output_path):
            print(f"[完成] {output_path.name}")
            success += 1
        else:
            print(f"[失败] {path.name} — 转换出错")
            failed += 1

    print(f"\n===== 完成 =====")
    print(f"成功: {success}")
    print(f"失败: {failed}")
    print(f"跳过: {skipped}")
    input("按 Enter 退出...")


if __name__ == "__main__":
    main()
