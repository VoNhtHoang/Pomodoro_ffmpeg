import cv2
import numpy as np
import ffmpeg
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import os

def init_process(output_name:str = "test.mp4", width=1920, height=1080, fps=24):
    process = (
        ffmpeg
        .input('pipe:', format='rawvideo', pix_fmt='rgb24', s=f'{width}x{height}', r=fps)
        .output(
            output_name,
            vcodec='h264_nvenc',     # 
            pix_fmt='yuv420p',
            preset='p4',             # p1 (nhanh) → p7 (đẹp)
            rc='vbr',
            cq=24                    # quality (giống CRF) 28 -30 file sẽ nhẹ hơn
        )
        .global_args('-loglevel', 'error')
        .overwrite_output()
        .run_async(pipe_stdin=True)
    )
    return process

def init_proc_audio(input_name:str, output_name:str, total_secs=5,width=1920, height=1080, fps=24):
    video_in = ffmpeg.input(
        'pipe:',
        format='rawvideo',
        pix_fmt='rgb24',
        s=f'{width}x{height}',
        r=fps
    )

    audio_in = ffmpeg.input(input_name)

    process = (
        ffmpeg
        .output(
            video_in,
            audio_in,
            output_name,
            vcodec='h264_nvenc',     # 
            pix_fmt='yuv420p',
            preset='p4',             # p1 (nhanh) → p7 (đẹp)
            rc='vbr',
            cq=24,                    # quality (giống CRF) 28 -30 file sẽ nhẹ hơn
            
            acodec='aac',
            audio_bitrate='192k',

            # loop audio infinitely
            af='aloop=loop=-1:size=2147483647',

            shortest=None,

            # output duration
            t=total_secs
        )
        
        # .global_args('-loglevel', 'error')
        .overwrite_output()
        .run_async(pipe_stdin=True)
    )
    
    return process

def load_gif(bg_video_path, width = 1920, height= 1080):
    cap = cv2.VideoCapture(bg_video_path)
    if not cap.isOpened():
        print("Lỗi: Không mở được video nền!")
        return

    orig_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    orig_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    need_resize = (orig_w != width or orig_h != height)

    frames = []
    print("Đang load background video vào RAM...")

    while True:
        ret, frame = cap.read()
        if not ret:
            break
        if need_resize:
            frame = cv2.resize(frame, (width, height), interpolation=cv2.INTER_AREA)
        frames.append(frame)

    cap.release()
    
    if len(frames) < 1:
        print("Video rỗng!")
        return None
    
    print(f"[i] Load video thành công ! Tổng số frames {len(frames)}. \n[i] Continuing ...")
    return frames

def load_font(font_time_path, font_mode_path, font_sub_path):
    try:
        font_time = ImageFont.truetype(font_time_path, 250)
        font_timesub = ImageFont.truetype(font_time_path, 55)
        font_mode = ImageFont.truetype(font_mode_path, 105)
        font_sub = ImageFont.truetype(font_sub_path, 50)
    except:
        print("Lỗi font!")
        return None
    
    return [font_time, font_timesub, font_mode, font_sub]


def init_bar_bbox(width, height):
    bar_w, bar_h = 750, 30
    
    bar_x = width*52//100
    #width *48//100#width* 6//100#width* 13//100 # 150
    
    bar_y = height * 55//100
    #height * 60 // 100# height*2//3 - bar_h//2 # - 150
    
    bar_margin = 20
    
    radius = bar_h // 2

    # BAR BOX
    bar_bbox = [bar_x, bar_y, bar_x + bar_w, bar_y + bar_h]
    
    return bar_bbox, radius
    
# def crop_gif_module(input_path, output_path, width, height, x, y):
#     (
#         ffmpeg
#         .input(input_path)
#         # crop(width, height, x, y)
#         .filter('crop',width, height, x, y)
#         .output(output_path)
#         .overwrite_output()
#         .run()
#     )
    
def crop_gif_module(input_path, output_path, w, h, x, y):
    stream = ffmpeg.input(input_path)
    
    # 1. Cắt ảnh
    # cropped = stream.filter('crop', w, h, x, y)
    cropped = stream.filter('crop', w, h, x, y)
    
    # 2. Tạo bảng màu cực hạn (Max Quality Palette)
    # stats_mode='full' sẽ quét toàn bộ file để lấy màu chuẩn nhất
    split = cropped.split()
    palette = split[0].filter('palettegen', max_colors=256, stats_mode='full')
    
    # 3. Áp dụng bảng màu với thuật toán khử nhiễu cao cấp
    # dither='sierra2_4a' cho kết quả chuyển màu rất mượt
    out = ffmpeg.filter([split[1], palette], 'paletteuse', dither='none', diff_mode='rectangle')
    
    (
        out.output(output_path)
        .overwrite_output()
        .run()
    )