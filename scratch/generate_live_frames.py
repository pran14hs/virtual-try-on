import os
import sys
import cv2
import numpy as np
import mediapipe as mp

sys.path.append(os.path.abspath("."))
import app

def generate_live_screens():
    os.makedirs("scratch/screens", exist_ok=True)
    mp_pose = mp.solutions.pose
    mp_draw = mp.solutions.drawing_utils
    mp_style = mp.solutions.drawing_styles

    # 1. Men Live Try-On Frames
    bgr_men = cv2.imread("static/samples/person1_male.jpg")
    cam_men = cv2.resize(bgr_men, (1280, 720))
    H, W = 720, 1280

    with mp_pose.Pose(min_detection_confidence=0.5, min_tracking_confidence=0.5) as pose:
        rgb = cv2.cvtColor(cam_men, cv2.COLOR_BGR2RGB)
        res = pose.process(rgb)
        lms = res.pose_landmarks.landmark

        (Lx, Ly), (Rx, Ry), (midx, midy), dist, _ = app.shoulder_metrics(lms, W, H)
        mid = (midx, midy)
        nose = lms[mp_pose.PoseLandmark.NOSE.value]
        nose_px = (int(nose.x * W), int(nose.y * H))
        v_up = np.array([nose_px[0] - mid[0], nose_px[1] - mid[1]], dtype=np.float32)
        t = 0.45
        C_guess = np.array(mid, dtype=np.float32) + t * v_up
        dy = np.clip(C_guess[1] - mid[1], -0.50 * dist, -0.15 * dist)
        C = (float(mid[0]), float(mid[1] + dy))

        # Size M (factor 1.0)
        vL = np.array([Lx - C[0], Ly - C[1]], dtype=np.float32)
        vR = np.array([Rx - C[0], Ry - C[1]], dtype=np.float32)

        # 18: Pose landmarks with clean dark HUD header
        f18 = cam_men.copy()
        mp_draw.draw_landmarks(
            f18,
            res.pose_landmarks,
            mp_pose.POSE_CONNECTIONS,
            landmark_drawing_spec=mp_style.get_default_pose_landmarks_style()
        )
        app.draw_nav_buttons(f18)
        app.draw_size_pills(f18, active_idx=2) # Size M
        # Draw sleek top HUD
        overlay = f18.copy()
        cv2.rectangle(overlay, (20, 15), (700, 95), (15, 23, 42), -1)
        cv2.addWeighted(overlay, 0.85, f18, 0.15, 0, f18)
        cv2.rectangle(f18, (20, 15), (700, 95), (6, 182, 212), 2)
        cv2.putText(f18, "LIVE FITTING ROOM: AI POSE & TORSO MAPPING", (40, 50), cv2.FONT_HERSHEY_DUPLEX, 0.75, (255, 255, 255), 2)
        cv2.putText(f18, "MediaPipe 33 Landmark Tracking | Real-Time Shoulder Metrics", (40, 80), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (34, 211, 238), 1)
        cv2.imwrite("scratch/screens/18_live_pose_landmarks.png", f18)

        # 19: Live garment overlay (Navy Shirt, Size M)
        shirt1_path = app.image_path_for("men", "shirt1.png")
        shirt1_rgba = app.crop_transparent(app.load_png_with_alpha(shirt1_path))
        f19 = cam_men.copy()
        factor_m = 1.0
        Ls_m = (C[0] + vL[0] * factor_m, C[1] + vL[1] * factor_m)
        Rs_m = (C[0] + vR[0] * factor_m, C[1] + vR[1] * factor_m)
        f19 = app.shirt_affine_warp_to_torso(f19, shirt1_rgba, Ls_m, Rs_m, C)
        app.draw_nav_buttons(f19)
        app.draw_size_pills(f19, active_idx=2)
        overlay = f19.copy()
        cv2.rectangle(overlay, (20, 15), (720, 95), (15, 23, 42), -1)
        cv2.addWeighted(overlay, 0.85, f19, 0.15, 0, f19)
        cv2.rectangle(f19, (20, 15), (720, 95), (37, 99, 235), 2)
        cv2.putText(f19, "LIVE VIRTUAL TRY-ON: CLASSIC NAVY SHIRT", (40, 50), cv2.FONT_HERSHEY_DUPLEX, 0.75, (255, 255, 255), 2)
        cv2.putText(f19, "Size: M (1.0x Scale) | Real-Time Torso Motion Alignment", (40, 80), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (96, 165, 250), 1)
        cv2.imwrite("scratch/screens/19_live_garment_overlay.png", f19)

        # 20: Size switch via hand gesture (Size L, 1.18x)
        f20 = cam_men.copy()
        factor_l = 1.18
        Ls_l = (C[0] + vL[0] * factor_l, C[1] + vL[1] * factor_l)
        Rs_l = (C[0] + vR[0] * factor_l, C[1] + vR[1] * factor_l)
        f20 = app.shirt_affine_warp_to_torso(f20, shirt1_rgba, Ls_l, Rs_l, C)
        app.draw_nav_buttons(f20)
        app.draw_size_pills(f20, active_idx=3) # Size L
        # Draw gesture badge
        overlay = f20.copy()
        cv2.rectangle(overlay, (20, 15), (750, 95), (15, 23, 42), -1)
        cv2.rectangle(overlay, (W - 380, 20), (W - 20, 110), (15, 23, 42), -1)
        cv2.addWeighted(overlay, 0.88, f20, 0.12, 0, f20)
        cv2.rectangle(f20, (20, 15), (750, 95), (16, 185, 129), 2)
        cv2.rectangle(f20, (W - 380, 20), (W - 20, 110), (16, 185, 129), 2)
        cv2.putText(f20, "DYNAMIC SIZE RESCALING: SIZE L (1.18x)", (40, 50), cv2.FONT_HERSHEY_DUPLEX, 0.75, (255, 255, 255), 2)
        cv2.putText(f20, "Garment Automatically Enlarged to Proportional Fit", (40, 80), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (52, 211, 153), 1)
        cv2.putText(f20, "HAND GESTURE RECOGNIZED", (W - 360, 55), cv2.FONT_HERSHEY_DUPLEX, 0.6, (52, 211, 153), 2)
        cv2.putText(f20, "3 Fingers Up -> Switched to Size L", (W - 360, 85), cv2.FONT_HERSHEY_SIMPLEX, 0.52, (255, 255, 255), 1)
        cv2.imwrite("scratch/screens/20_live_size_gesture.png", f20)

        # 21: Touchless hover on Next button with circular progress
        f21 = f20.copy()
        bw = int(0.16 * W)
        bh = int(0.08 * H)
        pad = int(0.02 * W)
        x_next = W - pad - bw
        y_next = H - pad - bh
        cx_btn = x_next + bw // 2
        cy_btn = y_next + bh // 2
        # Draw glowing hover ring and cursor
        cv2.circle(f21, (cx_btn, cy_btn), 42, (0, 220, 255), 3)
        cv2.ellipse(f21, (cx_btn, cy_btn), (42, 42), -90, 0, 280, (0, 255, 120), 7)
        cv2.circle(f21, (cx_btn, cy_btn), 9, (255, 255, 255), -1)
        overlay = f21.copy()
        cv2.rectangle(overlay, (20, 15), (780, 95), (15, 23, 42), -1)
        cv2.addWeighted(overlay, 0.88, f21, 0.12, 0, f21)
        cv2.rectangle(f21, (20, 15), (780, 95), (245, 158, 11), 2)
        cv2.putText(f21, "TOUCHLESS GESTURE NAVIGATION: NEXT SHIRT", (40, 50), cv2.FONT_HERSHEY_DUPLEX, 0.75, (255, 255, 255), 2)
        cv2.putText(f21, "Hand Hover Countdown: 80% Complete -> Switching Garment", (40, 80), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (251, 191, 36), 1)
        cv2.imwrite("scratch/screens/21_live_hover_nav.png", f21)

        # 22: Switched garment (Forest Green Shirt)
        shirt2_path = app.image_path_for("men", "shirt2.png")
        shirt2_rgba = app.crop_transparent(app.load_png_with_alpha(shirt2_path))
        f22 = cam_men.copy()
        f22 = app.shirt_affine_warp_to_torso(f22, shirt2_rgba, Ls_m, Rs_m, C)
        app.draw_nav_buttons(f22)
        app.draw_size_pills(f22, active_idx=2)
        overlay = f22.copy()
        cv2.rectangle(overlay, (20, 15), (750, 95), (15, 23, 42), -1)
        cv2.addWeighted(overlay, 0.88, f22, 0.12, 0, f22)
        cv2.rectangle(f22, (20, 15), (750, 95), (16, 185, 129), 2)
        cv2.putText(f22, "NEXT GARMENT LOADED: FOREST GREEN SHIRT", (40, 50), cv2.FONT_HERSHEY_DUPLEX, 0.75, (255, 255, 255), 2)
        cv2.putText(f22, "Instant Affine Torso Draping with Reactive Sizing", (40, 80), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (52, 211, 153), 1)
        cv2.imwrite("scratch/screens/22_live_switched_garment.png", f22)

    # 2. Women Live Try-On Frame (top11 Peach Denim Button Top)
    bgr_women = cv2.imread("static/samples/person2_female.jpg")
    cam_women = cv2.resize(bgr_women, (1280, 720))
    with mp_pose.Pose(min_detection_confidence=0.5, min_tracking_confidence=0.5) as pose:
        rgb_w = cv2.cvtColor(cam_women, cv2.COLOR_BGR2RGB)
        res_w = pose.process(rgb_w)
        if res_w.pose_landmarks:
            lms_w = res_w.pose_landmarks.landmark
            (Lx_w, Ly_w), (Rx_w, Ry_w), (midx_w, midy_w), dist_w, _ = app.shoulder_metrics(lms_w, W, H)
            mid_w = (midx_w, midy_w)
            nose_w = lms_w[mp_pose.PoseLandmark.NOSE.value]
            nose_px_w = (int(nose_w.x * W), int(nose_w.y * H))
            v_up_w = np.array([nose_px_w[0] - mid_w[0], nose_px_w[1] - mid_w[1]], dtype=np.float32)
            t = 0.45
            C_guess_w = np.array(mid_w, dtype=np.float32) + t * v_up_w
            dy_w = np.clip(C_guess_w[1] - mid_w[1], -0.50 * dist_w, -0.15 * dist_w)
            C_w = (float(mid_w[0]), float(mid_w[1] + dy_w))

            top11_path = app.image_path_for("women", "top11.png")
            top11_rgba = app.crop_transparent(app.load_png_with_alpha(top11_path))
            f23 = cam_women.copy()
            vL_w = np.array([Lx_w - C_w[0], Ly_w - C_w[1]], dtype=np.float32)
            vR_w = np.array([Rx_w - C_w[0], Ry_w - C_w[1]], dtype=np.float32)
            Ls_w = (C_w[0] + vL_w[0], C_w[1] + vL_w[1])
            Rs_w = (C_w[0] + vR_w[0], C_w[1] + vR_w[1])
            f23 = app.shirt_affine_warp_to_torso(f23, top11_rgba, Ls_w, Rs_w, C_w)
            app.draw_nav_buttons(f23)
            app.draw_size_pills(f23, active_idx=2)
            overlay = f23.copy()
            cv2.rectangle(overlay, (20, 15), (780, 95), (15, 23, 42), -1)
            cv2.addWeighted(overlay, 0.88, f23, 0.12, 0, f23)
            cv2.rectangle(f23, (20, 15), (780, 95), (236, 72, 153), 2)
            cv2.putText(f23, "WOMEN'S LIVE TRY-ON: PEACH DENIM TOP", (40, 50), cv2.FONT_HERSHEY_DUPLEX, 0.75, (255, 255, 255), 2)
            cv2.putText(f23, "Proportional Fit Tailored to Feminine Silhouette", (40, 80), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (244, 114, 182), 1)
            cv2.imwrite("scratch/screens/23_live_women_tryon.png", f23)

    print("ALL LIVE CAMERA AND GESTURE SCREENS GENERATED SUCCESSFULLY!")

if __name__ == "__main__":
    generate_live_screens()
