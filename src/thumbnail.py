import cv2
import numpy as np
import ffmpeg
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import os


def create_pomodoro_thumbnail(video_path="lofi_background.mp4", thumbnail_name="thumbnail_final.jpg", second=15):
    width, height = 1280, 720 # Chuẩn YouTube thumbnail
    font_main = "fonts/yomogi_mono.ttf"
    font_list = "fonts/cutive_mono_reg.ttf"
    
    # --- STEP 1: DÙNG OPENCV ĐỂ CẮT FRAME ĐẸP ---
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened(): return print(f"Lỗi: Không mở được video {video_path}")
    fps = cap.get(cv2.CAP_PROP_FPS)
    if fps == 0: fps = 24 # Fallback
    frame_index = int(second * fps)
    cap.set(cv2.CAP_PROP_POS_FRAMES, frame_index)
    
    # Đọc frame
    ret, frame = cap.read()
    cap.release()
    
    if not ret: return print("Lỗi: Không lấy được frame tại giây này.")
    
    frame = cv2.resize(frame, (width, height), interpolation=cv2.INTER_AREA)
    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    pil_img = Image.fromarray(frame_rgb)
    
    print(f"Đang xử lý thumbnail từ giây thứ {second}...")
    overlay_bg = Image.new('RGBA', (width, height), (0, 0, 0, 10)) # 160/255 độ mờ (~60% đen)
    
    # 2. Dán lớp phủ đen mờ lên ảnh gốc
    # Ta convert pil_img sang RGBA để paste được lớp phủ
    final_img = Image.alpha_composite(pil_img.convert('RGBA'), overlay_bg)
    
    # 3. Thêm chữ "POMODORO" (Dùng Font đẹp)
    draw = ImageDraw.Draw(final_img)
    
    # Load Font
    try:
        font_main = ImageFont.truetype(font_main, 230)
        font_sub = ImageFont.truetype(font_list, 50)        
    except Exception as e:
        print("Lỗi Font: Không tìm thấy file font hoặc lỗi định dạng!", e)
        font_main = font_sub = ImageFont.load_default()

    text_main = "POMODORO"
    text_sub_1 = " • Study with cat :3"
    text_sub_2 = " • Elegant music"
    text_sub_3 = " • 25 / 5"

    
    # ============================
    # THANH KẺ
    # ============================
    w_m, h_m = draw.textbbox((0, 0), text_main, font=font_main)[2:]
    line_w = w_m + 50
    line_h = 15    # Độ dày đường kẻ
    radius = line_h//2
    line_x_start = (width - line_w) // 2
    line_y = height *48//100
    
    draw.rounded_rectangle([line_x_start, line_y, line_x_start + line_w, line_y + line_h], 
                   radius = radius,
                   fill=(240, 240, 240),
                   width= 3,
                   outline=(20, 20, 20)
                   )
    
    # =============================
    # Căn giữa Text MaiN
    # =============================
    
    draw.text(
        ((width - w_m)//2, line_y - 10 - h_m), 
        text_main, 
        font=font_main, 
        fill=(240, 240, 240),
        stroke_width=3,
        stroke_fill=(20,20,20)
    )
        
    # Căn giữa Sub Title
    h_s=0
    draw.text(
        ( line_x_start + 30 , line_y + 7), 
        text_sub_1, 
        font=font_sub, 
        fill = (240, 240, 240), # =(152, 251, 187)
        stroke_width= 3.5,
        stroke_fill=(20, 20, 20)
        ) #(152, 251, 187)

    h_s += draw.textbbox((0, 0), text_sub_1, font=font_sub)[3]
    draw.text(
        ( line_x_start +30 , line_y + h_s + 12), 
        text_sub_2, 
        font=font_sub, 
        fill = (240, 240, 240), # =(152, 251, 187)
        stroke_width= 3.5,
        stroke_fill=(20, 20, 20)
        ) #(152, 251, 187)
    
    h_s += draw.textbbox((0, 0), text_sub_2, font=font_sub)[3]
    draw.text(
        ( line_x_start +30 , line_y + h_s + 17), 
        text_sub_3, 
        font=font_sub, 
        fill = (240, 240, 240), # =(152, 251, 187)
        stroke_width= 3.5,
        stroke_fill=(20, 20, 20)
        ) #(152, 251, 187)
    
    # --- STEP 4: LƯU THUMBNAIL CHẤT LƯỢNG CAO ---
    # Chuyển về RGB trước khi lưu
    final_img_rgb = final_img.convert('RGB')
    
    # Lưu với nén JPG chất lượng cao (quality=95)
    final_img_rgb.save(thumbnail_name, "JPEG", quality=95)
    
    print(f"Hoàn thành! Thumbnail chuẩn 1280x720 lưu tại: {thumbnail_name}")