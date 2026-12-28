import os
import sys
import subprocess
import time
import imageio_ffmpeg
import numpy as np
import cv2

# Ensure soundtrack matches exact duration
from generate_audio import create_ambient_track

TOTAL_SECONDS = 155.0
FPS = 30
TOTAL_FRAMES = int(TOTAL_SECONDS * FPS)
WIDTH = 1920
HEIGHT = 1080

def get_ffmpeg():
    return imageio_ffmpeg.get_ffmpeg_exe()

def draw_lower_third(frame, step_text, title_text, bullet1, bullet2, accent_color=(6, 182, 212)):
    # Glassmorphism container
    x0, y0, w, h = 40, 855, 1840, 185
    overlay = frame.copy()
    cv2.rectangle(overlay, (x0, y0), (x0 + w, y0 + h), (11, 17, 32), -1)
    # Blend with alpha
    cv2.addWeighted(overlay, 0.92, frame, 0.08, 0, frame)
    
    # Outer border & subtle glow line
    cv2.rectangle(frame, (x0, y0), (x0 + w, y0 + h), (50, 65, 85), 1)
    # Left accent bar
    cv2.rectangle(frame, (x0, y0), (x0 + 8, y0 + h), accent_color, -1)
    
    # Step Chip
    chip_w = 460
    cv2.rectangle(frame, (x0 + 28, y0 + 16), (x0 + 28 + chip_w, y0 + 46), (20, 30, 48), -1)
    cv2.rectangle(frame, (x0 + 28, y0 + 16), (x0 + 28 + chip_w, y0 + 46), accent_color, 1)
    cv2.circle(frame, (x0 + 44, y0 + 31), 5, accent_color, -1)
    cv2.putText(frame, step_text, (x0 + 58, y0 + 37), cv2.FONT_HERSHEY_DUPLEX, 0.52, (230, 245, 255), 1)
    
    # Main Title
    cv2.putText(frame, title_text, (x0 + 28, y0 + 82), cv2.FONT_HERSHEY_DUPLEX, 0.95, (255, 255, 255), 2)
    
    # Explanatory Bullets
    # Bullet 1
    cv2.circle(frame, (x0 + 34, y0 + 118), 4, accent_color, -1)
    cv2.putText(frame, bullet1, (x0 + 48, y0 + 124), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (203, 213, 225), 1)
    # Bullet 2
    cv2.circle(frame, (x0 + 34, y0 + 152), 4, accent_color, -1)
    cv2.putText(frame, bullet2, (x0 + 48, y0 + 158), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (148, 163, 184), 1)

def draw_progress_bar(frame, current_frame, total_frames):
    # Sleek bottom progress indicator
    bar_y = 1074
    bar_h = 6
    prog = min(1.0, max(0.0, current_frame / total_frames))
    fill_w = int(1920 * prog)
    # Dark track
    cv2.rectangle(frame, (0, bar_y), (1920, bar_y + bar_h), (15, 23, 42), -1)
    # Filled progress
    if fill_w > 0:
        cv2.rectangle(frame, (0, bar_y), (fill_w, bar_y + bar_h), (6, 182, 212), -1)
        # Glowing head dot
        cv2.circle(frame, (fill_w, bar_y + 3), 4, (34, 211, 238), -1)

def apply_subtle_motion(img, progress, motion_type="zoom_in"):
    """Applies a gentle, broadcast-grade Ken Burns zoom or pan"""
    h, w = img.shape[:2]
    if motion_type == "none":
        return cv2.resize(img, (WIDTH, HEIGHT))
        
    if motion_type == "zoom_in":
        scale = 1.0 + 0.05 * progress
    elif motion_type == "zoom_out":
        scale = 1.05 - 0.05 * progress
    else:
        scale = 1.03
        
    new_w = int(WIDTH * scale)
    new_h = int(HEIGHT * scale)
    resized = cv2.resize(img, (new_w, new_h), interpolation=cv2.INTER_LINEAR)
    
    # Crop to 1920x1080
    if motion_type == "pan_down":
        start_x = (new_w - WIDTH) // 2
        start_y = int((new_h - HEIGHT) * progress)
    else:
        start_x = (new_w - WIDTH) // 2
        start_y = (new_h - HEIGHT) // 2
        
    cropped = resized[start_y:start_y + HEIGHT, start_x:start_x + WIDTH]
    if cropped.shape[0] != HEIGHT or cropped.shape[1] != WIDTH:
        cropped = cv2.resize(cropped, (WIDTH, HEIGHT))
    return cropped

def build_scene_definitions():
    """Defines each scene with timing, images, motions, and presentation lower-thirds"""
    scenes = [
        # 1. Title Card
        {
            "id": 1,
            "duration": 8.0,
            "subscenes": [
                {"img": "scratch/screens/00_title_card.png", "duration": 8.0, "motion": "zoom_in"}
            ],
            "lower_third": None # Full card has its own graphics
        },
        # 2. Home Page & Project Intro
        {
            "id": 2,
            "duration": 12.0,
            "subscenes": [
                {"img": "scratch/screens/04_home_hero.png", "duration": 6.0, "motion": "zoom_in"},
                {"img": "scratch/screens/05_home_collections.png", "duration": 6.0, "motion": "pan_down"}
            ],
            "lower_third": {
                "step": "MODULE 01/10 | SYSTEM OVERVIEW",
                "title": "Next-Gen AI Virtual Fitting Room Dashboard",
                "bullet1": "Electric Sapphire & Neon Cyan modern interface with live body-tracking status.",
                "bullet2": "Highlights core project features: Live Web-Mirror, Auto Proportional Fit, and Privacy.",
                "accent": (6, 182, 212) # Cyan
            }
        },
        # 3. User Registration & Login
        {
            "id": 3,
            "duration": 12.0,
            "subscenes": [
                {"img": "scratch/screens/01_signup_empty.png", "duration": 3.0, "motion": "zoom_in"},
                {"img": "scratch/screens/02_signup_filled.png", "duration": 5.0, "motion": "zoom_in"},
                {"img": "scratch/screens/03_login_filled.png", "duration": 4.0, "motion": "zoom_out"}
            ],
            "lower_third": {
                "step": "MODULE 02/10 | USER AUTHENTICATION",
                "title": "Registration, Gender Selection & Secure Login",
                "bullet1": "Tailored onboarding capturing user gender preference (Men/Women) and credentials.",
                "bullet2": "Werkzeug SHA-256 password hashing with Flask-Login session authentication.",
                "accent": (225, 29, 72) # Rose
            }
        },
        # 4. Men's Wear Catalog
        {
            "id": 4,
            "duration": 12.0,
            "subscenes": [
                {"img": "scratch/screens/06_men_catalog.png", "duration": 6.0, "motion": "zoom_in"},
                {"img": "scratch/screens/07_men_catalog_grid.png", "duration": 6.0, "motion": "pan_down"}
            ],
            "lower_third": {
                "step": "MODULE 03/10 | MEN'S WARDROBE COLLECTION",
                "title": "Dynamic Apparel Browsing & Direct AR Launch",
                "bullet1": "Curated catalog of men's shirts and casuals with real-time pricing and stock status.",
                "bullet2": "Instant action controls: One-click Live Mirror Try-On, Wishlist, and Add to Cart.",
                "accent": (37, 99, 235) # Sapphire
            }
        },
        # 5. Women's Wear Catalog & Sizes
        {
            "id": 5,
            "duration": 12.0,
            "subscenes": [
                {"img": "scratch/screens/08_women_catalog.png", "duration": 6.0, "motion": "zoom_in"},
                {"img": "scratch/screens/09_women_catalog_grid.png", "duration": 6.0, "motion": "pan_down"}
            ],
            "lower_third": {
                "step": "MODULE 04/10 | WOMEN'S WARDROBE COLLECTION",
                "title": "Chic Fashion Line & Comprehensive Size Grading",
                "bullet1": "Diverse wardrobe collection featuring dresses, tops, and formal button shirts.",
                "bullet2": "Dedicated feminine sizing matrix supporting complete standard spectrum (XS to XXXL).",
                "accent": (236, 72, 153) # Pink
            }
        },
        # 6. Live Camera Try-On: Pose Estimation
        {
            "id": 6,
            "duration": 14.0,
            "subscenes": [
                {"img": "scratch/screens/18_live_pose_landmarks.png", "duration": 14.0, "motion": "zoom_in"}
            ],
            "lower_third": {
                "step": "MODULE 05/10 | COMPUTER VISION POSE ESTIMATION",
                "title": "MediaPipe 33-Point Real-Time Landmark Mesh",
                "bullet1": "High-framerate webcam tracking detecting left & right shoulders and torso centroid.",
                "bullet2": "Calculates Euclidean shoulder span and chest normal vector for 3D body orientation.",
                "accent": (6, 182, 212) # Cyan
            }
        },
        # 7. Live Virtual Try-On: Affine Torso Draping
        {
            "id": 7,
            "duration": 14.0,
            "subscenes": [
                {"img": "scratch/screens/19_live_garment_overlay.png", "duration": 14.0, "motion": "zoom_in"}
            ],
            "lower_third": {
                "step": "MODULE 06/10 | REAL-TIME GARMENT DRAPING",
                "title": "Instant 3-Point Affine Torso Transformation",
                "bullet1": "Warps shirt image dynamically across calculated shoulder coordinates and chest center.",
                "bullet2": "Exponential Moving Average (EMA) smoothing ensures jitter-free garment overlay.",
                "accent": (37, 99, 235) # Sapphire
            }
        },
        # 8. AI Hand Gesture Controls: Size Rescaling
        {
            "id": 8,
            "duration": 14.0,
            "subscenes": [
                {"img": "scratch/screens/20_live_size_gesture.png", "duration": 14.0, "motion": "zoom_in"}
            ],
            "lower_third": {
                "step": "MODULE 07/10 | AI HAND GESTURE RECOGNITION",
                "title": "Touchless Finger-Count Size Selection & Rescaling",
                "bullet1": "MediaPipe Hands counts extended fingers: 3 fingers detected triggers Size L.",
                "bullet2": "Garment automatically rescales by 1.18x multiplier, instantly draping new dimensions.",
                "accent": (16, 185, 129) # Emerald
            }
        },
        # 9. Touchless Navigation & Women's Live Mirror
        {
            "id": 9,
            "duration": 15.0,
            "subscenes": [
                {"img": "scratch/screens/21_live_hover_nav.png", "duration": 5.0, "motion": "zoom_in"},
                {"img": "scratch/screens/22_live_switched_garment.png", "duration": 5.0, "motion": "zoom_out"},
                {"img": "scratch/screens/23_live_women_tryon.png", "duration": 5.0, "motion": "zoom_in"}
            ],
            "lower_third": {
                "step": "MODULE 08/10 | TOUCHLESS NAVIGATION & WOMEN'S AR",
                "title": "Hand Centroid Hover Navigation & Female Silhouette Fit",
                "bullet1": "Hovering hand over 'Next' button displays countdown ring (80%), cycling to next shirt.",
                "bullet2": "Seamless live overlay demonstrated on female model with Peach Denim Top.",
                "accent": (245, 158, 11) # Amber
            }
        },
        # 10. Photo Upload Virtual Try-On
        {
            "id": 10,
            "duration": 14.0,
            "subscenes": [
                {"img": "scratch/screens/10_upload_page.png", "duration": 4.0, "motion": "zoom_in"},
                {"img": "scratch/screens/11_upload_selection.png", "duration": 4.0, "motion": "zoom_in"},
                {"img": "scratch/screens/12_upload_result.png", "duration": 6.0, "motion": "zoom_out"}
            ],
            "lower_third": {
                "step": "MODULE 09/10 | PHOTO UPLOAD VIRTUAL TRY-ON",
                "title": "Upload Personal Portrait or Select Model Preset",
                "bullet1": "Supports custom photo uploads and 7 pre-calibrated male & female model photos.",
                "bullet2": "Instant output generation with proportional fitting, garment specs, and PNG download.",
                "accent": (6, 182, 212) # Cyan
            }
        },
        # 11. Wishlist, Cart & Checkout Flow
        {
            "id": 11,
            "duration": 14.0,
            "subscenes": [
                {"img": "scratch/screens/13_wishlist.png", "duration": 4.0, "motion": "zoom_in"},
                {"img": "scratch/screens/14_cart_summary.png", "duration": 5.0, "motion": "pan_down"},
                {"img": "scratch/screens/15_checkout_modal.png", "duration": 5.0, "motion": "zoom_in"}
            ],
            "lower_third": {
                "step": "MODULE 10/10 | WISHLIST, CART & CHECKOUT",
                "title": "Full E-Commerce Cart & Order Confirmation Modal",
                "bullet1": "Persistent Wishlist items, cart quantity increments (+/-), and free shipping tracking.",
                "bullet2": "Order confirmation modal with itemized total, address entry, and COD/Online payment.",
                "accent": (16, 185, 129) # Emerald
            }
        },
        # 12. My Orders & Conclusion
        {
            "id": 12,
            "duration": 14.0,
            "subscenes": [
                {"img": "scratch/screens/16_my_orders.png", "duration": 4.0, "motion": "zoom_in"},
                {"img": "scratch/screens/17_order_details.png", "duration": 5.0, "motion": "zoom_in"},
                {"img": "scratch/screens/24_outro_card.png", "duration": 5.0, "motion": "zoom_in"}
            ],
            "lower_third": {
                "step": "CONCLUSION | ORDER TRACKING & CAPSTONE RECAP",
                "title": "Order History, Tracking ID & Complete System Integration",
                "bullet1": "Verified order placement with unique ID, status badge, and itemized invoice.",
                "bullet2": "Fully implemented end-to-end Smart Fitting Room platform ready for deployment.",
                "accent": (6, 182, 212) # Cyan
            }
        }
    ]
    return scenes

def render_video():
    print(f"=== RENDERING DEMONSTRATION VIDEO: {TOTAL_SECONDS}s ({TOTAL_FRAMES} frames) ===")
    
    # 1. Ensure audio soundtrack is generated
    soundtrack_path = "scratch/soundtrack.wav"
    create_ambient_track(soundtrack_path, duration=TOTAL_SECONDS)
    
    # 2. Output paths: write to static/videos/demo.mp4 and mirrors
    os.makedirs("static/videos", exist_ok=True)
    temp_video = "scratch/rendered_demo_raw.mp4"
    final_video = "static/videos/demo.mp4"
    final_video_double = "static/videos/demo.mp4.mp4"
    final_video_vedio = "static/vedio.mp4"
    final_video_video = "static/video.mp4"
    
    ffmpeg_exe = get_ffmpeg()
    
    # Build list of scenes
    scenes = build_scene_definitions()
    
    # Pre-load all images
    loaded_imgs = {}
    for sc in scenes:
        for sub in sc["subscenes"]:
            p = sub["img"]
            if p not in loaded_imgs:
                if os.path.exists(p):
                    img = cv2.imread(p)
                    # Ensure 1920x1080
                    if img.shape[:2] != (HEIGHT, WIDTH):
                        img = cv2.resize(img, (WIDTH, HEIGHT))
                    loaded_imgs[p] = img
                else:
                    print(f"WARNING: Missing image {p}")
                    blank = np.zeros((HEIGHT, WIDTH, 3), dtype=np.uint8)
                    loaded_imgs[p] = blank

    # Launch ffmpeg raw video pipe
    cmd = [
        ffmpeg_exe,
        "-y",
        "-f", "rawvideo",
        "-vcodec", "rawvideo",
        "-s", f"{WIDTH}x{HEIGHT}",
        "-pix_fmt", "bgr24",
        "-r", str(FPS),
        "-i", "-", # Pipe video from stdin
        "-i", soundtrack_path, # Ambient soundtrack
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "21",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "192k",
        "-shortest",
        "-movflags", "+faststart",
        temp_video
    ]
    
    print("Launching FFmpeg process...")
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    
    current_global_frame = 0
    t0 = time.time()
    
    fade_frames = 15 # 0.5s transition
    
    prev_rendered_frame = None

    for sc_idx, scene in enumerate(scenes):
        sc_frames = int(scene["duration"] * FPS)
        subscenes = scene["subscenes"]
        lt = scene["lower_third"]
        
        # Calculate frame allocation for each subscene
        sub_allocs = []
        for sub in subscenes:
            sub_allocs.append(int(sub["duration"] * FPS))
        # Adjust remainder so sum matches sc_frames
        sub_allocs[-1] += (sc_frames - sum(sub_allocs))
        
        sub_start_frame = 0
        for sub_i, (sub, sub_count) in enumerate(zip(subscenes, sub_allocs)):
            base_img = loaded_imgs[sub["img"]]
            motion = sub["motion"]
            
            for f in range(sub_count):
                sub_progress = f / max(1, sub_count - 1)
                frame = apply_subtle_motion(base_img, sub_progress, motion)
                
                # Overlay lower-third if scene defines one and not on outro card
                if lt is not None and "24_outro_card" not in sub["img"]:
                    draw_lower_third(frame, lt["step"], lt["title"], lt["bullet1"], lt["bullet2"], lt["accent"])
                    
                # Overlay bottom progress bar
                draw_progress_bar(frame, current_global_frame, TOTAL_FRAMES)
                
                # Scene cross-dissolve fade (first 15 frames of each scene, except first scene)
                if sc_idx > 0 and sub_i == 0 and f < fade_frames and prev_rendered_frame is not None:
                    alpha = (f + 1) / fade_frames
                    frame = cv2.addWeighted(frame, alpha, prev_rendered_frame, 1.0 - alpha, 0)
                    
                prev_rendered_frame = frame
                proc.stdin.write(frame.tobytes())
                current_global_frame += 1
                
                if current_global_frame % 300 == 0:
                    elapsed = time.time() - t0
                    fps_render = current_global_frame / elapsed if elapsed > 0 else 0
                    percent = (current_global_frame / TOTAL_FRAMES) * 100
                    print(f"Rendered frame {current_global_frame}/{TOTAL_FRAMES} ({percent:.1f}%) - Speed: {fps_render:.1f} fps")

    proc.stdin.close()
    _, stderr_data = proc.communicate()
    
    if proc.returncode != 0:
        print("FFmpeg Error:", stderr_data.decode("utf-8", errors="ignore"))
        sys.exit(1)
        
    print(f"Raw video encoding finished in {time.time() - t0:.1f}s!")
    
    # Copy to destination paths
    import shutil
    shutil.copy2(temp_video, final_video)
    shutil.copy2(temp_video, final_video_double)
    shutil.copy2(temp_video, final_video_vedio)
    shutil.copy2(temp_video, final_video_video)
    
    size_mb = os.path.getsize(final_video) / (1024 * 1024)
    print(f"SUCCESS: Video saved to:")
    print(f" - {final_video} ({size_mb:.2f} MB)")
    print(f" - {final_video_double}")
    print(f" - {final_video_vedio}")
    print(f" - {final_video_video}")
    print(f"Total Duration: {TOTAL_SECONDS}s ({TOTAL_FRAMES} frames)")

if __name__ == "__main__":
    render_video()
