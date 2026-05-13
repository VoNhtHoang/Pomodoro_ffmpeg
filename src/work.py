import os, sys
import cv2
import numpy as np
import ffmpeg
import gc

from PIL import Image, ImageDraw, ImageFont, ImageFilter

def compile(process, fonts, total_secs, frames, bar_bbox, radius, fps=24, bg_index=0):
    if total_secs < 1:
        print("Time quá ngắn . Returning...")
        return bg_index
    
    total_frames = (total_secs+1)*fps
    total_bg_frames = len(frames)
    mode= "WORK"
    sub_str = " session . "
    
    print(f"[i] Rendering work session ... Total {total_frames}")
    
    bar_w, bar_h = bar_bbox[2]-bar_bbox[0], bar_bbox[3]-bar_bbox[1]
    bar_x, bar_y = bar_bbox[0], bar_bbox[1]
    
    
    font_time = fonts[0]
    font_timesub = fonts[1]
    font_mode = fonts[2]
    font_sub  = fonts[3]

    
    underbarText = "Work" + sub_str + f"{total_secs//60} mins"
    sub = f"min(s)        sec(s)"
    
    def get_timer(t, d):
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
            fill= (250, 250, 250), 
               stroke_width= 3, 
               stroke_fill=(20, 20, 20) 
            )
        
    # ========================
    # Loop
    # ========================
    for f in range(total_frames):
        bg_frame = frames[bg_index]
        bg_index = (bg_index + 1) % total_bg_frames
        
        frame_rgb = cv2.cvtColor(bg_frame, cv2.COLOR_BGR2RGB)
        pil_img = Image.fromarray(frame_rgb)
        
        draw = ImageDraw.Draw(pil_img)
        
        current_w = (f* bar_w) // total_frames
        draw.rounded_rectangle(bar_bbox, 
                            radius=radius, 
                            fill= (250, 250, 250),
                            outline=(20, 20, 20),
                            width =4
                            )
        if current_w > 3:
            draw.rounded_rectangle(
                [bar_x + 6, bar_y + 6, bar_x + current_w +2, bar_y + bar_h - 6],
                radius=radius,
                fill= (20, 20, 20), #(190,80,40) #(90, 200, 120),
                # outline=(20, 20, 20),
                # width = 2
            )
            
        bbox = draw.textbbox((0, 0), underbarText, font=font_sub)
        w_m = bbox[2]
        # =========================
        # SUBSTR 
        # =========================
        draw.text(
                (bar_x + bar_w // 2 - w_m //2 +5,  bar_y +bar_h + 5 ), # - h_m - 24
                underbarText,
                font=font_sub,
                fill=(250, 250, 250),
                stroke_width=4,
                stroke_fill=(20, 20, 20)
            )
        
        
        # ======================
        # SUB TIME
        # ======================
        bbox = draw.textbbox((0, 0), sub, font=font_timesub) 
        w_t = bbox[2]
        h_t = bbox[3]
        # bar_x + bar_w //2 - w_t//2
        draw.text((bar_x + bar_w//2 - w_t//2+5, bar_y - h_t - 5),  #bar_x + bar_w - 340
               sub, 
               font=font_timesub, 
               fill=(250, 250, 250), 
               stroke_width= 3, 
               stroke_fill=(20, 20, 20) 
            )
        
        # =====================
        # CURRENT TIME LEFT
        # =====================
        
        remaining = total_secs - (f // fps)
        get_timer(remaining, draw)
        
        process.stdin.write(pil_img.tobytes())

        if f % 1000 == 0:
            print(f"Tiến độ: {f/total_frames*100:.2f}")
            process.stdin.flush()
            gc.collect()

    return bg_index
        