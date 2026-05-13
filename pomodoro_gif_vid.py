import cv2
import numpy as np
import ffmpeg
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import os

def create_pomodoro_optimized(
    work_secs=35*60,
    break_secs=10*60,
    output_name="pomodoro_lofi.mp4",
    fps=24,
    bg_video_path="lofi_background.mp4"
):
    width, height = 1920, 1080
    font_path = "Poet.ttf"
    font_sub_path = "erasm.TTF"

    # ==============================
    # FFmpeg NVENC (GPU)
    # ==============================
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
        .overwrite_output()
        .run_async(pipe_stdin=True)
    )
    # process = (
    #     ffmpeg
    #     .input('pipe:', format='rawvideo', pix_fmt='rgb24', s=f'{width}x{height}', r=fps)
    #     .output(
    #         output_name, 
    #         vcodec='libx264', 
    #         pix_fmt='yuv420p', 
    #         crf=28, 
    #         preset='slow')
    #     .overwrite_output()
    #     .run_async(pipe_stdin=True)
    # )
    
    # ==============================
    # Load & cache video frames
    # ==============================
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

    if len(frames) == 0:
        print("Video nền rỗng!")
        return

    total_bg_frames = len(frames)
    
    # ==============================
    # Font + overlay cache
    # ==============================
    try:
        font_time = ImageFont.truetype(font_path, 120)
        font_mode = ImageFont.truetype(font_path, 65)
        font_sub = ImageFont.truetype(font_sub_path, 50)
    except:
        print("Lỗi font!")
        return

    # ===============================
    # SUB STR  STUDY | LOFI | 4H
    # ===============================
    sub_str = "25 / 5 | Golden Field | 4h"

    # overlay_bg = Image.new('RGB', (width, height), (0, 0, 0))

    # ==============================
    # Progress bar config
    # ==============================
    bar_w, bar_h = 680, 10
    
    bar_x = width* 12//100 # 150
    
    bar_y = height - 150# height*2//3 - bar_h//2 # - 150
    
    radius = bar_h // 2


    # BAR BOX
    bar_bbox = [bar_x, bar_y, bar_x + bar_w, bar_y + bar_h]
    stroke_bar_bbox = [bar_x - 2 , bar_y -2, bar_x + bar_w+2, bar_y + bar_h+2]

    # BLURR BOX
    blur_bbox = [bar_x - 20 , bar_y - 100, bar_x +bar_w +20, bar_y+bar_h + 70]
    corner_radius = 20
    
    # blur_layer = Image.new('RGBA', (width, height), (0, 0, 0, 0))
    # blur_draw = ImageDraw.Draw(blur_layer)
    # blur_draw.rounded_rectangle(blur_bbox, radius=corner_radius, fill=(80, 80, 80, 0))
    # blur_layer = blur_layer.filter(ImageFilter.GaussianBlur(10))
    
    # ==============================
    # Phase config
    # ==============================
    phases = [
        {"name": "WORK", "duration": int(work_secs)},
        {"name": "BREAK", "duration": int(break_secs)}
    ]

    print("Bắt đầu render...")

    # ==============================
    # 🔁 MAIN LOOP
    # ==============================
    bg_index = 0

    for phase in phases:
        mode = phase["name"]
        total_secs = phase["duration"]
        if total_secs <1:
            continue
        total_frames = (total_secs +1) * fps

        print(f"Rendering: {mode} ({total_secs}s)")

        for frame_count in range(total_frames):

            # ==============================
            # Background frame (cache)
            # ==============================
            bg_frame = frames[bg_index]
            bg_index = (bg_index + 1) % total_bg_frames

            # Vùng blur
            # x1, y1, x2, y2 = blur_bbox
            # region = bg_frame[y1:y2, x1:x2]
            # if frame_count % 2 == 0:
            #     blurred = cv2.GaussianBlur(region, (0,0), 10)

            # # blend (glass effect)
            # bg_frame[y1:y2, x1:x2] = cv2.addWeighted(
            #                         blurred, 0.5,
            #                         region, 0.5,
            #                         0
            #                     )
            
            frame_rgb = cv2.cvtColor(bg_frame, cv2.COLOR_BGR2RGB)
            pil_img = Image.fromarray(frame_rgb)

            # Dán layer đã blur đè lên ảnh nền
            # pil_img.paste(blur_layer, (0, 0), blur_layer)
            
            draw = ImageDraw.Draw(pil_img)
            # ==============================
            # Progress bar (INT math)
            # ==============================
            current_w = (frame_count * bar_w) // total_frames

            
            draw.rounded_rectangle(stroke_bar_bbox, 
                                   radius=radius +2, 
                                   fill=(40, 40, 40)
                                )
            draw.rounded_rectangle(bar_bbox, 
                                   radius=radius, 
                                   fill=(100, 100, 100)
                                )
            
            if current_w > 0:
                draw.rounded_rectangle(
                    [bar_x, bar_y, bar_x + current_w, bar_y + bar_h],
                    radius=radius,
                    fill= (240, 240, 240) #(90, 200, 120)
                )

            # ==============================
            # Time calc
            # ==============================
            remaining = total_secs - frame_count // fps
            time_str = f"{remaining//60:02d}:{remaining%60:02d}"

            # ==============================
            # Draw text (center)
            # ==============================
            # Mode
            bbox = draw.textbbox((0, 0), mode, font=font_mode)
            w_m = bbox[2] - bbox[0]
            h_m = bbox[3] - bbox[1]

            # draw.text(
            #     (bar_x + 20 + 2,  bar_y - h_m - 20+ 2 ),
            #     mode,
            #     font=font_mode,
            #     fill=(40, 40, 40)
            # )
            draw.text(
                (bar_x + 20,  bar_y - h_m - 24 ),
                mode,
                font=font_mode,
                fill=(240, 240, 240),
                stroke_width=2,
                stroke_fill=(40, 40, 40)
            )
            
            
            # draw.text(
            #     (bar_x + bar_w - w_m - 20,  bar_y - h_m - 25 ),
            #     mode,
            #     font=font_mode,
            #     fill=(240, 240, 240),
            #     stroke_width=2,
            #     stroke_fill=(40, 40, 40)
            # )

            # Time
            bbox = draw.textbbox((0, 0), time_str, font=font_time)
            w_t = bbox[2] - bbox[0]
            h_t = bbox[3] - bbox[1]

            # draw.text(
            #     (bar_x +15 +3, bar_y - h_t - 40+3), 
            #     time_str,
            #     font=font_time,
            #     fill=(0, 0, 0)
            # )
            
            draw.text(
                (bar_x + bar_w //2 -10, bar_y - h_t - 42), # bar_x + bar_w - 340
                time_str,
                font=font_time,
                fill=(240, 240, 240),
                stroke_width= 2,
                stroke_fill=(40, 40, 40)
            )
            
            # Sub content
            bbox = draw.textbbox((0, 0), sub_str , font=font_sub)
            w_t = bbox[2] - bbox[0]
            h_t = bbox[3] - bbox[1]
            
            draw.text(
                ( bar_x + bar_w//2 - w_t//2, bar_y + bar_h + 5),
                sub_str,
                font=font_sub,
                fill= (240, 240, 240),
                stroke_width=1.6,
                stroke_fill=(40, 40, 40)
            )
            
            # ==============================
            # Send to FFmpeg
            # ==============================
                

    process.stdin.close()
    process.wait()

    print("✅ Done! Video hoàn thành.")

def create_pomodoro_intro(secs=5, output_name="pomodoro_intro.mp4", fps=24, bg_video_path="lofi_background.mp4"):
    width, height = 1920, 1080
    time_fontpath = "Poet.ttf"
    list_fontpath = "erasm.TTF" # Hãy chắc chắn font này hỗ trợ UTF-8 (có dấu chấm tròn •)
    mode = "PREPARE"
    
    checklist = [
        "Tidy work space",
        "Grab tools, water",
        "Deep breath",
        "Start"
    ]
    # Dùng ký tự gạch ngang "-" nếu font GABRIOLA k hỗ trợ dấu "•"
    checklist = ["□ " + c for c in checklist]
    
    # 1. Khởi tạo FFmpeg Pipe
    process = (
        ffmpeg
        .input('pipe:', format='rawvideo', pix_fmt='rgb24', s=f'{width}x{height}', r=fps)
        .output(
            output_name,
            vcodec='h264_nvenc',     # GPU encode
            pix_fmt='yuv420p',
            preset='p4',             # p1 (nhanh) → p7 (đẹp)
            rc='vbr',
            cq=25                    # quality (giống CRF)
        )
        .overwrite_output()
        .run_async(pipe_stdin=True)
    )
    
    # ==============================
    # Load & cache video frames
    # ==============================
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

    if len(frames) == 0:
        print("Video nền rỗng!")
        return

    total_bg_frames = len(frames)
    
    # ==================== FONT  ========================
    try:
        font_time = ImageFont.truetype(time_fontpath, 200)
        font_mode = ImageFont.truetype(time_fontpath, 90)
        font_list = ImageFont.truetype(list_fontpath, 70)
    except: return print("Lỗi font: Hãy kiểm tra đường dẫn các file font!")

    total_frames = (secs +1) * fps
    
    # --- CẤU HÌNH VÙNG BLUR ---
    # Tọa độ gốc (x, y) của phần checklist
    list_base_x = width * 290 // 1000
    list_base_y = height // 4
    blur_w = 700 # Chiều rộng vùng blur (đủ cho text dài nhất)
    blur_h = 550 # Chiều cao vùng blur
    
    blur_bbox = [list_base_x - blur_w//2, list_base_y - 75, list_base_x + blur_w//2, list_base_y + blur_h]
    corner_radius = 40
    
    # blur_layer = Image.new('RGBA', (width, height), (0, 0, 0, 0))
    # blur_draw = ImageDraw.Draw(blur_layer)
    # blur_draw.rounded_rectangle(blur_bbox, radius=corner_radius, fill=(80, 80, 80, 0))
    # blur_layer = blur_layer.filter(ImageFilter.GaussianBlur(10))
    
    title_text = "GROUNDWORK"
    mode_text = "PREPARE"
    # MAIN
    print(f"Đang render Pomodoro Intro ({secs}s)...")
    
    
    # index_frame
    bg_index = 0
    for frame_count in range(total_frames):

        # ==============================
        # Background frame (cache)
        # ==============================
        bg_frame = frames[bg_index]
        bg_index = (bg_index + 1) % total_bg_frames
        
        frame_rgb = cv2.cvtColor(bg_frame, cv2.COLOR_BGR2RGB)
        pil_img = Image.fromarray(frame_rgb)

        # ==============================
        # Overlay (reuse object)
        # ==============================
        # pil_img = Image.blend(pil_img, overlay_bg, 0.1)
        # pil_img.paste(overlay_bg, (0, 0), overlay_bg)
        
        # Dán layer đã blur đè lên ảnh nền
        # pil_img.paste(blur_layer, (0, 0), blur_layer)
        
        draw = ImageDraw.Draw(pil_img)
        
        w_m, h_m = draw.textbbox((0, 0), title_text, font=font_mode)[2:]
        draw.text(
            (list_base_x - w_m//2 , list_base_y - h_m//2), 
            title_text, 
            font=font_mode, 
            fill=(245, 245, 245),
            stroke_width=1.5,
            stroke_fill=(40, 40, 40)
        )
        
        start_y = list_base_y - h_m//2 + 150
        tasks_x = list_base_x - blur_w//2 + 45
        for inx, task in enumerate(checklist):
            
            # draw.text( 
            #     (tasks_x +2, start_y + inx*100 +2), 
            #     task, 
            #     font=font_list, 
            #     fill=(40,40,40))
            
            draw.text( 
                (tasks_x, start_y + inx*100), 
                task, 
                font=font_list, 
                fill=(250,250,250),
                stroke_width=1.2,
                stroke_fill=(40, 40, 40)
                )
        
        
        # --- 4. VẼ MODE & TIMER (Bên phải - Giữ nguyên) ---
        w_m, h_m = draw.textbbox((0, 0), mode_text, font=font_mode)[2:]
        # draw.text(
        #     (width * 3//4 - w_m*3//4 + 100 +2, height//3 - h_m//2 +2), 
        #     mode_text, 
        #     font=font_mode, 
        #     fill=(40, 40, 40))
        
        draw.text(
            (width * 3//4 - w_m*3//4 + 100, height//3 - h_m//2), 
            mode_text, 
            font=font_mode, 
            fill=(240, 240, 240),
            stroke_width=1.5,
            stroke_fill=(40, 40, 40)
            )
        
        remaining_secs = secs - frame_count // fps
        time_str = f"{remaining_secs//60:02d}:{remaining_secs%60:02d}"
        
        # draw.text(
        #     (   width * 3//4 - w_m*3//4 +3, 
        #         height//3 - h_m//2 + 100 +3), 
        #     time_str,
        #     font=font_time, 
        #     fill=(40, 40, 40))
        draw.text(
            (   width * 3//4 - w_m*3//4 , 
                height//3 - h_m//2 + 100), 
            time_str,
            font=font_time, 
            fill=(240, 240, 240),
            stroke_width=2,
            stroke_fill= (40, 40, 40)
            )

        # Gửi vào FFmpeg Pipe
        process.stdin.write(pil_img.tobytes())

    cap.release()
    process.stdin.close()
    process.wait()
    print(f"Xong! Video intro lưu tại: {output_name}")

def create_pomodoro_thumbnail(video_path="lofi_background.mp4", thumbnail_name="thumbnail_final.jpg", second=15):
    width, height = 1280, 720 # Chuẩn YouTube thumbnail
    font_main = "Poet.ttf"
    font_list = "erasm.TTF"
    
    # --- STEP 1: DÙNG OPENCV ĐỂ CẮT FRAME ĐẸP ---
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened(): return print(f"Lỗi: Không mở được video {video_path}")

    # Lấy FPS và "nhảy" đến giây cụ thể để có cảnh đẹp
    fps = cap.get(cv2.CAP_PROP_FPS)
    if fps == 0: fps = 24 # Fallback
    
    # Thiết lập vị trí frame index
    frame_index = int(second * fps)
    cap.set(cv2.CAP_PROP_POS_FRAMES, frame_index)
    
    # Đọc frame
    ret, frame = cap.read()
    cap.release()
    
    if not ret: return print("Lỗi: Không lấy được frame tại giây này.")

    # Resize frame gốc về 1280x720 cho đúng chuẩn thumbnail
    frame = cv2.resize(frame, (width, height), interpolation=cv2.INTER_AREA)

    # --- STEP 2: Chuyển OpenCV frame (BGR) sang Pillow (RGB) ---
    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    pil_img = Image.fromarray(frame_rgb)
    
    print(f"Đang xử lý thumbnail từ giây thứ {second}...")

    # --- STEP 3: TẠO LAYER MỜ VÀ CHỮ "POMODORO" (Dùng Pillow) ---
    
    # 1. Tạo một ảnh tạm (Overlay) màu đen, trong suốt (RGBA)
    # Lớp phủ mờ giúp chữ trắng nổi bật trên nền video
    overlay_bg = Image.new('RGBA', (width, height), (0, 0, 0, 10)) # 160/255 độ mờ (~60% đen)
    
    # 2. Dán lớp phủ đen mờ lên ảnh gốc
    # Ta convert pil_img sang RGBA để paste được lớp phủ
    final_img = Image.alpha_composite(pil_img.convert('RGBA'), overlay_bg)
    
    # 3. Thêm chữ "POMODORO" (Dùng Font đẹp)
    draw = ImageDraw.Draw(final_img)
    
    # Load Font
    try:
        # Font size lớn cho thumbnail nổi bật (250px)
        font_main = ImageFont.truetype(font_main, 180)
        # Font nhỏ hơn cho sub-title (90px)
        font_sub = ImageFont.truetype(font_list, 70)
        font_list = ImageFont.truetype(font_list, 70)
    except Exception as e:
        print("Lỗi Font: Không tìm thấy file font hoặc lỗi định dạng!", e)
        # Fallback dùng font mặc định nếu lỗi
        font_main = font_sub = ImageFont.load_default()

    text_main = "POMODORO"
    text_sub = "25 / 5 | Golden Field | 4h"

    # Căn giữa Text Main
    w_m, h_m = draw.textbbox((0, 0), text_main, font=font_main)[2:]
    # draw.text(((width - w_m)//2, (height - h_m)//2 - 80), text_main, font=font_main, fill="white")
    # Tọa độ căn giữa
    # draw.text(((width - w_m)//2+3, height//2 - h_m//2 - 70+3), text_main, font=font_main, fill=(40,40,40))
    draw.text(
        ((width - w_m)//2, height//2 - h_m//2 - 70), 
        text_main, 
        font=font_main, 
        fill=(240, 240, 240),
        stroke_width=3,
        stroke_fill=(40,40,40)
    )
    
    w_s, h_s = draw.textbbox((0, 0), text_sub, font=font_sub)[2:]
    
    main_y = height // 2 - h_m // 2 - 60
    # 2. VẼ ĐƯỜNG KẺ GIỮA (The Line)
    line_w = w_s  # Độ dài đường kẻ
    line_h = 4    # Độ dày đường kẻ
    line_x_start = (width - line_w) // 2
    line_y = main_y + h_m + 30 # Nằm dưới chữ chính 30px
    
    # Vẽ hình chữ nhật hẹp làm đường kẻ
    draw.rectangle([line_x_start -2, line_y -2, line_x_start + line_w +2, line_y + line_h+2], 
                   fill=(40, 40, 40)
                   )
    draw.rectangle([line_x_start, line_y, line_x_start + line_w, line_y + line_h], 
                   fill=(240, 240, 240)
                   )

    
    # Căn giữa Sub Title
    w_s, h_s = draw.textbbox((0, 0), text_sub, font=font_sub)[2:]
    # draw.text(((width - w_s)//2+ 2, height//2 - h_s//2 + 95 +2), text_sub, font=font_sub, fill=(0, 0, 0))
    draw.text(
        ((width - w_s)//2, height//2 - h_s//2 + 100), 
        text_sub, 
        font=font_sub, 
        fill = (240, 240, 240), # =(152, 251, 187)
        stroke_width= 2,
        stroke_fill=(40, 40, 40)
        ) #(152, 251, 187)

    # --- STEP 4: LƯU THUMBNAIL CHẤT LƯỢNG CAO ---
    # Chuyển về RGB trước khi lưu
    final_img_rgb = final_img.convert('RGB')
    
    # Lưu với nén JPG chất lượng cao (quality=95)
    final_img_rgb.save(thumbnail_name, "JPEG", quality=95)
    
    print(f"Hoàn thành! Thumbnail chuẩn 1280x720 lưu tại: {thumbnail_name}")
    
if __name__ == "__main__":
    # create_pomodoro( 5 , 0, "test.mp4", fps=24, bg_video_path="corgi_summer.mp4")
    # create_pomodoro_intro(5*60, "pomodoro_goldenfield_pre.mp4", 24, "livebg/golden_field.mp4")
    # create_pomodoro_thumbnail("livebg/sideshop.gif", "thumbnail_goldenfield.jpg", 2)
    # create_pomodoro_optimized(25*60, 0, "pomodoro_goldenfield_25.mp4", 24, "livebg/golden_field.mp4")
    