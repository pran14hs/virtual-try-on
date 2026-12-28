import os
import cv2
import numpy as np

def make_radial_gradient(w, h, center_color, outer_color):
    Y, X = np.ogrid[:h, :w]
    cx, cy = w / 2, h / 2
    dist_from_center = np.sqrt((X - cx)**2 + (Y - cy)**2)
    max_dist = np.sqrt(cx**2 + cy**2)
    radius_norm = np.clip(dist_from_center / max_dist, 0, 1)
    
    img = np.zeros((h, w, 3), dtype=np.float32)
    for c in range(3):
        img[:, :, c] = center_color[c] * (1 - radius_norm) + outer_color[c] * radius_norm
    return img.astype(np.uint8)

def create_title_and_outro():
    os.makedirs("scratch/screens", exist_ok=True)
    
    # 1. Title Card (1920x1080)
    # Deep obsidian (10, 15, 28) with central sapphire/cyan glow (35, 75, 140)
    title_bg = make_radial_gradient(1920, 1080, (140, 75, 25), (24, 15, 10)) # BGR
    
    # Border & frame
    cv2.rectangle(title_bg, (50, 50), (1870, 1030), (56, 189, 248), 2)
    cv2.rectangle(title_bg, (54, 54), (1866, 1026), (37, 99, 235), 1)
    
    # Badges at top
    cv2.rectangle(title_bg, (710, 120), (1210, 175), (15, 23, 42), -1)
    cv2.rectangle(title_bg, (710, 120), (1210, 175), (6, 182, 212), 2)
    cv2.putText(title_bg, "FINAL YEAR CAPSTONE PROJECT DEMONSTRATION", (735, 155), cv2.FONT_HERSHEY_DUPLEX, 0.65, (6, 182, 212), 2)
    
    # Main Title
    cv2.putText(title_bg, "VIRTUAL TRY-ON SMART FITTING ROOM", (210, 310), cv2.FONT_HERSHEY_DUPLEX, 2.0, (255, 255, 255), 4)
    cv2.putText(title_bg, "AI-Powered Augmented Reality Apparel Visualization & Smart E-Commerce Platform", (310, 380), cv2.FONT_HERSHEY_DUPLEX, 0.95, (200, 230, 255), 2)
    
    # Feature Pills
    features = [
        "Real-Time MediaPipe Pose Tracking (33 Landmarks)",
        "Torso Affine Garment Draping Matrix",
        "Touchless AI Hand Gesture Navigation & Rescaling",
        "Photo Upload & Instant Proportional Dressing",
        "Full Wardrobe E-Commerce, Cart, Checkout & Orders"
    ]
    
    y_start = 480
    for i, feat in enumerate(features):
        # Pill box
        cv2.rectangle(title_bg, (360, y_start + i * 72), (1560, y_start + i * 72 + 52), (18, 28, 48), -1)
        cv2.rectangle(title_bg, (360, y_start + i * 72), (1560, y_start + i * 72 + 52), (37, 99, 235), 1)
        # Bullet dot
        cv2.circle(title_bg, (400, y_start + i * 72 + 26), 7, (6, 182, 212), -1)
        cv2.putText(title_bg, feat, (430, y_start + i * 72 + 35), cv2.FONT_HERSHEY_DUPLEX, 0.78, (240, 245, 255), 2)
        
    # Tech stack bar at bottom
    cv2.rectangle(title_bg, (100, 920), (1820, 980), (12, 18, 32), -1)
    cv2.putText(title_bg, "TECHNOLOGIES: Python 3.12 | Flask | OpenCV | MediaPipe | NumPy | SQLite | Bootstrap 5 | HTML5 Video", (180, 958), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (148, 163, 184), 2)
    
    cv2.imwrite("scratch/screens/00_title_card.png", title_bg)
    print("Created scratch/screens/00_title_card.png")
    
    # 2. Outro Card (1920x1080)
    outro_bg = make_radial_gradient(1920, 1080, (120, 80, 30), (20, 12, 8))
    cv2.rectangle(outro_bg, (50, 50), (1870, 1030), (16, 185, 129), 2)
    cv2.rectangle(outro_bg, (54, 54), (1866, 1026), (6, 182, 212), 1)
    
    cv2.rectangle(outro_bg, (760, 130), (1160, 185), (15, 23, 42), -1)
    cv2.rectangle(outro_bg, (760, 130), (1160, 185), (16, 185, 129), 2)
    cv2.putText(outro_bg, "SYSTEM EVALUATION & CONCLUSION", (785, 165), cv2.FONT_HERSHEY_DUPLEX, 0.65, (52, 211, 153), 2)
    
    cv2.putText(outro_bg, "SMART FITTING ROOM SYSTEM DEMO COMPLETED", (180, 310), cv2.FONT_HERSHEY_DUPLEX, 1.85, (255, 255, 255), 4)
    cv2.putText(outro_bg, "Seamless End-to-End Workflow Validated Across All Project Modules", (400, 375), cv2.FONT_HERSHEY_DUPLEX, 0.95, (200, 240, 230), 2)
    
    recap = [
        ("Precision Pose Alignment:", "Accurate torso & shoulder draping without physical fitting"),
        ("Touchless Hand Controls:", "Hygienic, zero-touch size switching and collection browsing"),
        ("Dual Try-On Modalities:", "High-framerate live webcam mirror + high-res photo upload"),
        ("Complete Retail Funnel:", "Wishlist persistence, shopping cart, checkout & order tracking")
    ]
    
    for i, (title, desc) in enumerate(recap):
        box_y = 470 + i * 95
        cv2.rectangle(outro_bg, (300, box_y), (1620, box_y + 75), (15, 26, 36), -1)
        cv2.rectangle(outro_bg, (300, box_y), (1620, box_y + 75), (16, 185, 129), 1)
        cv2.circle(outro_bg, (345, box_y + 38), 9, (16, 185, 129), -1)
        cv2.putText(outro_bg, title, (380, box_y + 35), cv2.FONT_HERSHEY_DUPLEX, 0.8, (52, 211, 153), 2)
        cv2.putText(outro_bg, desc, (380, box_y + 62), cv2.FONT_HERSHEY_SIMPLEX, 0.68, (220, 235, 230), 1)
        
    cv2.putText(outro_bg, "Virtual Try-On Smart Fitting Room Project | Engineering Capstone 2026", (460, 955), cv2.FONT_HERSHEY_DUPLEX, 0.85, (148, 163, 184), 2)
    cv2.imwrite("scratch/screens/24_outro_card.png", outro_bg)
    print("Created scratch/screens/24_outro_card.png")

if __name__ == "__main__":
    create_title_and_outro()
