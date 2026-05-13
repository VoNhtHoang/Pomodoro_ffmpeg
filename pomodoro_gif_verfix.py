import os, sys
import cv2
import numpy as np
import ffmpeg

import argparse

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

# ========================
#  SRC
# ========================

from src import load, work, intro, break_session, thumbnail


def compile(mode:str, input_path, output_path):
    # ============================
    #        INIT
    # ============================
    width, height = 1920, 1080
    fps = 25
    
    # Xử lý suffix output path
    if input_path is None:
        if ("intro" in mode or "work" in mode or "break" in mode) and output_path is None:
            print("[W] Input or Output Path is not Set! Ending...")
            return None
    
    
    # ====================================
    #  INPUT TIME 
    # ===================================
    intro_secs = 0
    work_secs = 0
    break_secs = 0
    bg_index = 0
    if "intro" in mode:
        while intro_secs<1:
            intro_secs = int(input("Nhập introsecs: "))
    if "work" in mode:
        while work_secs<1:
            work_secs = int(input("Nhập work secs: "))
    if "break" in mode:
        while break_secs <1:
            break_secs = int(input("Nhập break secs: "))
    
    if "thumbnail" in mode:
        sec = int(input("Nhập frame/sec cần lấy ảnh: "))
        outpath = str(input("Nhập đường dẫn đầu ra: "))
        thumbnail.create_pomodoro_thumbnail(input_path, outpath, sec)
        return
    
    total_secs = intro_secs+break_secs+work_secs
    
    output_path = Path(output_path)
    output_path = str(output_path.with_suffix(".mp4"))
    print("[i] Đường dẫn đầu ra: ", output_path)
    
    
    # process = load.init_proc_audio(input_path, output_path, total_secs, width, height, fps)
    process =load.init_process(output_path, width, height, fps)
    frames = load.load_gif(input_path, width, height)
    fonts = load.load_font("fonts/yomogi_mono.ttf", "fonts/yomogi_mono.ttf", "fonts/cutive_mono_reg.ttf")
    
    if fonts == None:
        process.stdin.close()
        process.wait()
        return
    
    bar_bbox, radius = load.init_bar_bbox(width, height)
    
    # =========================================
    
    bg_index = intro.compile(process= process,
                fonts= fonts,
                total_secs=intro_secs,
                frames=frames,
                bar_bbox=bar_bbox,
                radius=radius,
                fps=fps,
                bg_index=bg_index,
                width=width,
                height=height
                )
    
    print("Current bg index frame: ", bg_index) 
    bg_index= work.compile(process= process,
                fonts= fonts,
                total_secs=work_secs,
                frames=frames,
                bar_bbox=bar_bbox,
                radius=radius,
                fps=fps,
                bg_index=bg_index
                )
    
    print("Current bg index frame: ", bg_index) 
    bg_index=break_session.compile(process= process,
                fonts= fonts,
                total_secs=break_secs,
                frames=frames,
                bar_bbox=bar_bbox,
                radius=radius,
                fps=fps,
                bg_index=bg_index)
    
    process.stdin.close()
    process.wait()
    print("✅ Done! Video hoàn thành.")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="Create pomodoro video")

    # Thêm đối số bắt buộc
    parser.add_argument("--mode", choices=["intro+work+break", "work+break", "work", "break", "intro", "thumbnail"], help="Hành động cần thực hiện")
    
    parser.add_argument("--input", type=str, help="đường dẫn đến gif / video")
    parser.add_argument("--output", type=str, help="Tên file output (sẽ được ép kiểu mp4)")
    args = parser.parse_args()

    print(f"Running {args.mode} với file đầu vào {args.input}")
    compile(args.mode, args.input, args.output)