import os, sys
import cv2
import numpy as np
import ffmpeg
import gc

from PIL import Image, ImageDraw, ImageFont, ImageFilter

def compile( process, fonts, total_secs, frames, bar_bbox, radius, fps=24, bg_index=0, width = 1920, height=1080):
    if total_secs < 1:
        print("Thời gian quá ngắn! Skipping ... ")
        return bg_index
    
    total_frames = (total_secs+1) *fps
    bg_frames_length = len(frames)
    font_time = fonts[0]
    font_timesub = fonts[1]
    font_mode = fonts[2]
    font_sub  = fonts[3]
    
    
    list_base_x = width * 290 // 1000
    list_base_y = height // 4
    blur_w = 700 # Chiều rộng vùng blur (đủ cho text dài nhất)
    blur_h = 550 # Chiều cao vùng blur
    
    # ===============
    # BAR BBOX
    # ===============
    bar_w, bar_h = bar_bbox[2]-bar_bbox[0], bar_bbox[3]-bar_bbox[1]
    bar_x, bar_y = bar_bbox[0], bar_bbox[1]
    
    
    
    static_layer = Image.new('RGBA', (width, height), (0,0,0,0))
    draw_static = ImageDraw.Draw(static_layer)
    checklist = [
        "Tidy work space",
        "Grab tools, water",
        "Deep breath",
        "Start"
    ]
    
    # draw_static.text(
    #         (list_base_x - 360 +2, list_base_y +20 +2), 
    #         "[CHECKLIST]", 
    #         font= font_mode , 
    #         fill=(20, 20, 20)
    #     )
    
    draw_static.text(
            (list_base_x - 360 , list_base_y), 
            "[CHECKLIST]", 
            font= font_mode, 
            fill=(250, 250, 250),
            stroke_width=4,
            stroke_fill=(20, 20, 20)
        )
    
    for idx, item in enumerate(checklist):
        draw_static.text(
            (list_base_x - 340, list_base_y + 150 + idx*85),
            "- " + item, # "□ "
            font=font_sub,
            fill=(250, 250, 250),
            stroke_width=4,
            stroke_fill= (20, 20, 20)
        )
    
    # ====================
    # SUBSTR
    # ====================
    sub_str = " session . "
    def get_timer_img(t):
        img = Image.new("RGBA", (width, height), (0,0,0,0))
        d = ImageDraw.Draw(img)
        
        
        # =========================
        # SUBSTR 
        # =========================
        
        text = "Prepare" + sub_str + f"{total_secs//60} mins"
        bbox = d.textbbox((0, 0), text, font=font_sub)
        w_m = bbox[2]
        h_m = bbox[3]
        
        d.text(
                (bar_x + bar_w // 2 - w_m //2 +5,  bar_y +bar_h + 5 ), # - h_m - 24
                text,
                font=font_sub,
                fill=(250, 250, 250),
                stroke_width=4,
                stroke_fill=(20, 20, 20)
            )
        
        
        # ======================
        # SUB TIME
        # ======================
        sub = f"min(s)        sec(s)"
        bbox = d.textbbox((0, 0), sub, font=font_timesub) 
        w_t = bbox[2]
        h_t = bbox[3]
        d.text( ( bar_x + bar_w//2 - w_t//2 +5, bar_y - h_t - 5),  #bar_x + bar_w - 340
               sub, 
               font=font_timesub, 
               fill=(250, 250, 250), 
               stroke_width= 4, 
               stroke_fill=(20, 20, 20) 
            )

        # ======================
        # TIME 
        # ======================
        
        text = f"{t//60:02d} {t%60:02d}"
        bbox = d.textbbox((0, 0), text, font=font_time) 
        w_t = bbox[2]
        h_t = bbox[3]
        d.text( (bar_x + bar_w //2 - w_t//2, bar_y - h_t - 80),  #bar_x + bar_w - 340
            text, 
            font=font_time, 
            fill=(250, 250, 250), 
               stroke_width= 3, 
               stroke_fill=(20, 20, 20)
            )
        
        d.text( ( bar_x + bar_w//2 - w_t//(len(text)*2), bar_y - h_t - 80),  #bar_x + bar_w - 340
            ":" ,
            font=font_time, 
            fill=(250, 250, 250), 
               stroke_width= 3, 
               stroke_fill=(20, 20, 20) 
            )

        return img
    
    print(f"[i] Rendering intro session ...[i] Total frames: {total_frames}")
    
    for f in range(total_frames):
        bg_frame = frames[bg_index]
        bg_index = (bg_index + 1) % bg_frames_length
        
        frame_rgb = cv2.cvtColor(bg_frame, cv2.COLOR_BGR2RGB)
        pil_img = Image.fromarray(frame_rgb).convert("RGBA")        
        
        draw = ImageDraw.Draw(pil_img)
        current_w = (f* bar_w) // total_frames
        draw.rounded_rectangle(bar_bbox, 
                            radius=radius, 
                            fill= (250, 250, 250),
                            outline=(20, 20, 20),
                            width = 4
                            )
        if current_w > 3:
            draw.rounded_rectangle(
                [bar_x + 6, bar_y + 6, bar_x + current_w +2 , bar_y + bar_h - 6],
                radius=radius,
                fill= (20, 20, 20), #(190,80,40) #(90, 200, 120),
                # outline=(20, 20, 20),
                # width = 2
            )
            
        
        pil_img.alpha_composite(static_layer)
        remaining_time = total_secs - f//fps
        pil_img.alpha_composite(get_timer_img(remaining_time))   
        
        
        process.stdin.write(pil_img.convert("RGB").tobytes())
        
        if f % 200 == 0:
            print(f"Tiến độ intro: {f/total_frames*100:.2f}")
            process.stdin.flush()
            gc.collect()
    
    print(bg_index)
    return bg_index
        
        