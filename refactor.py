import sys

with open('app.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

start_idx = -1
end_idx = -1
for i, line in enumerate(lines):
    if line.startswith('def perspective_overlay_on_photo('):
        start_idx = i
    if start_idx != -1 and line.startswith('# ROUTES'):
        end_idx = i - 3
        break

new_func = """def perspective_overlay_on_photo(
    bgr_img,
    shirt_rgba,
    size_index=2,
    kind="men"
):
    \"\"\"
    Advanced Virtual Try-On Overlay.
    Implements Mesh Warping, Dynamic Arm Vectors, and Background Suppression.
    \"\"\"

    if bgr_img is None:
        raise RuntimeError("Could not read the uploaded image.")

    H, W = bgr_img.shape[:2]

    # ============================================================
    # 1. PREPARE IMAGE FOR MEDIAPIPE
    # ============================================================
    max_dim = 1600
    if max(H, W) > max_dim:
        scale_down = max_dim / float(max(H, W))
        proc_w = max(1, int(W * scale_down))
        proc_h = max(1, int(H * scale_down))
        proc_img = cv2.resize(bgr_img, (proc_w, proc_h), interpolation=cv2.INTER_AREA)
    else:
        proc_img = bgr_img

    rgb = cv2.cvtColor(proc_img, cv2.COLOR_BGR2RGB)
    pose_res = pose.process(rgb)

    if not pose_res.pose_landmarks:
        raise RuntimeError("Could not detect a person. Please upload a clear front-facing photo.")

    lms = pose_res.pose_landmarks.landmark

    def px(lm):
        return np.array([lm.x * W, lm.y * H], dtype=np.float32)

    LS = mp_pose.PoseLandmark.LEFT_SHOULDER.value
    RS = mp_pose.PoseLandmark.RIGHT_SHOULDER.value
    LH = mp_pose.PoseLandmark.LEFT_HIP.value
    RH = mp_pose.PoseLandmark.RIGHT_HIP.value
    LE = mp_pose.PoseLandmark.LEFT_ELBOW.value
    RE = mp_pose.PoseLandmark.RIGHT_ELBOW.value
    LW = mp_pose.PoseLandmark.LEFT_WRIST.value
    RW = mp_pose.PoseLandmark.RIGHT_WRIST.value
    LI = mp_pose.PoseLandmark.LEFT_INDEX.value
    RI = mp_pose.PoseLandmark.RIGHT_INDEX.value

    ls_lm = lms[LS]
    rs_lm = lms[RS]
    lh_lm = lms[LH]
    rh_lm = lms[RH]

    if ls_lm.visibility < 0.30 or rs_lm.visibility < 0.30:
        raise RuntimeError("Both shoulders must be visible.")

    LS_px = px(ls_lm) # Image Right (Person's Left)
    RS_px = px(rs_lm) # Image Left (Person's Right)

    # ============================================================
    # 2. BODY GEOMETRY & VECTORS
    # ============================================================
    shoulder_vector = LS_px - RS_px # From Image Left to Image Right
    shoulder_width = float(np.linalg.norm(shoulder_vector))

    if shoulder_width < 30:
        raise RuntimeError("The person is too far away or the shoulders are not clearly visible.")

    horizontal_unit = shoulder_vector / max(shoulder_width, 1e-6)
    shoulder_center = (LS_px + RS_px) / 2.0

    # Vertical unit points DOWN
    vertical_unit = np.array([-horizontal_unit[1], horizontal_unit[0]], dtype=np.float32)
    if vertical_unit[1] < 0:
        vertical_unit = -vertical_unit

    hips_visible = lh_lm.visibility > 0.35 and rh_lm.visibility > 0.35

    if hips_visible:
        LH_px = px(lh_lm)
        RH_px = px(rh_lm)
        hip_center = (LH_px + RH_px) / 2.0
        torso_height = float(np.linalg.norm(hip_center - shoulder_center))
    else:
        torso_height = shoulder_width * 1.5
        hip_center = shoulder_center + vertical_unit * torso_height

    torso_height = float(np.clip(torso_height, shoulder_width * 0.85, shoulder_width * 2.5))

    # ============================================================
    # 3. ARM VECTORS (For Sleeves)
    # ============================================================
    def get_arm_dir(shoulder_pt, elbow_lm, fallback_dir):
        if elbow_lm.visibility > 0.35:
            elbow_pt = px(elbow_lm)
            vec = elbow_pt - shoulder_pt
            length = np.linalg.norm(vec)
            if length > 20:
                return vec / length
        return fallback_dir

    arm_dir_L = get_arm_dir(RS_px, lms[RE], -horizontal_unit + vertical_unit * 0.5)
    arm_dir_R = get_arm_dir(LS_px, lms[LE], horizontal_unit + vertical_unit * 0.5)

    # ============================================================
    # 4. GARMENT PREPARATION & SIZING
    # ============================================================
    size_table = [0.90, 0.95, 1.00, 1.05, 1.10, 1.15, 1.20]
    size_idx = int(max(0, min(int(size_index), len(size_table) - 1)))
    size_factor = size_table[size_idx]

    shirt = crop_transparent(shirt_rgba)
    if shirt is None or len(shirt.shape) != 3 or shirt.shape[2] != 4:
        raise RuntimeError("Garment image must be a PNG with transparency.")

    sh, sw = shirt.shape[:2]

    garment_torso_w = min(sw, sh * 0.75)
    u_left = (sw - garment_torso_w) / 2.0
    u_right = (sw + garment_torso_w) / 2.0

    garment_height_px = torso_height * 1.10 * size_factor
    sleeve_scale = (shoulder_width * 1.2 * size_factor) / max(garment_torso_w, 1)

    # FIX 3: Lowered the neckline slightly so it sits naturally below the chin
    C0 = shoulder_center + vertical_unit * (shoulder_width * 0.08)

    # ============================================================
    # 5. GRID MESH GENERATION
    # ============================================================
    GRID_W = 16
    GRID_H = 16
    grid_src = np.zeros((GRID_H + 1, GRID_W + 1, 2), dtype=np.float32)
    grid_dst = np.zeros((GRID_H + 1, GRID_W + 1, 2), dtype=np.float32)

    for j in range(GRID_H + 1):
        V = j / float(GRID_H)
        v_px = V * (sh - 1)
        
        cv_pt = C0 + vertical_unit * (V * garment_height_px)
        
        # Smooth body contouring
        if V < 0.5:
            w_factor = 0.60 - 0.15 * V  # Tapers to waist
        else:
            w_factor = 0.525 + 0.10 * (V - 0.5) # Flares to hem
            
        half_w = shoulder_width * w_factor * size_factor
        
        lv_pt = cv_pt - horizontal_unit * half_w
        rv_pt = cv_pt + horizontal_unit * half_w
        
        for i in range(GRID_W + 1):
            U = i / float(GRID_W)
            u_px = U * (sw - 1)
            grid_src[j, i] = [u_px, v_px]
            
            if u_px < u_left:
                dist = u_left - u_px
                grid_dst[j, i] = lv_pt + arm_dir_L * (dist * sleeve_scale)
            elif u_px > u_right:
                dist = u_px - u_right
                grid_dst[j, i] = rv_pt + arm_dir_R * (dist * sleeve_scale)
            else:
                t = (u_px - u_left) / garment_torso_w
                if t < 0.5:
                    t2 = t * 2.0
                    grid_dst[j, i] = lv_pt * (1 - t2) + cv_pt * t2
                else:
                    t2 = (t - 0.5) * 2.0
                    grid_dst[j, i] = cv_pt * (1 - t2) + rv_pt * t2

    # ============================================================
    # 6. WARP MESH (PIECEWISE AFFINE)
    # ============================================================
    warped = np.zeros((H, W, 4), dtype=np.float32)

    def warp_triangle(img_src, src_tri, dst_tri, img_dst_rgba):
        rect = cv2.boundingRect(np.float32([dst_tri]))
        x, y, w, h = rect
        
        x_min, y_min = max(0, x), max(0, y)
        x_max, y_max = min(W, x + w), min(H, y + h)
        if x_max <= x_min or y_max <= y_min: return
            
        dst_tri_offset = np.float32([[pt[0] - x, pt[1] - y] for pt in dst_tri])
        matrix = cv2.getAffineTransform(np.float32(src_tri), dst_tri_offset)
        
        warped_t = cv2.warpAffine(img_src, matrix, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
        
        mask = np.zeros((h, w), dtype=np.uint8)
        cv2.fillConvexPoly(mask, np.int32(dst_tri_offset), 255)
        
        roi_x, roi_y = x_min - x, y_min - y
        roi_w, roi_h = x_max - x_min, y_max - y_min
        
        mask_roi = mask[roi_y:roi_y+roi_h, roi_x:roi_x+roi_w] == 255
        warped_roi = warped_t[roi_y:roi_y+roi_h, roi_x:roi_x+roi_w]
        
        dst_roi = img_dst_rgba[y_min:y_max, x_min:x_max]
        for c in range(4):
            dst_roi[:, :, c] = np.where(mask_roi, warped_roi[:, :, c], dst_roi[:, :, c])

    for j in range(GRID_H):
        for i in range(GRID_W):
            p00_s, p10_s = grid_src[j, i], grid_src[j, i+1]
            p01_s, p11_s = grid_src[j+1, i], grid_src[j+1, i+1]
            p00_d, p10_d = grid_dst[j, i], grid_dst[j, i+1]
            p01_d, p11_d = grid_dst[j+1, i], grid_dst[j+1, i+1]
            
            warp_triangle(shirt, [p00_s, p10_s, p01_s], [p00_d, p10_d, p01_d], warped)
            warp_triangle(shirt, [p10_s, p11_s, p01_s], [p10_d, p11_d, p01_d], warped)

    alpha = warped[:, :, 3] / 255.0
    alpha = np.clip(alpha, 0.0, 1.0)

    # ============================================================
    # 7. SUPPRESS ORIGINAL CLOTHING (FIX 2)
    # ============================================================
    torso_mask = np.zeros((H, W), dtype=np.float32)
    
    body_pts = []
    body_pts.append(LS_px + horizontal_unit * (shoulder_width * 0.15))
    body_pts.append(RS_px - horizontal_unit * (shoulder_width * 0.15))
    
    if hips_visible:
        body_pts.append(px(lh_lm) + horizontal_unit * (shoulder_width * 0.2))
        body_pts.append(px(rh_lm) - horizontal_unit * (shoulder_width * 0.2))
    else:
        body_pts.append(hip_center + horizontal_unit * (shoulder_width * 0.5))
        body_pts.append(hip_center - horizontal_unit * (shoulder_width * 0.5))

    cv2.fillConvexPoly(torso_mask, np.int32(body_pts), 1.0)
    torso_mask = cv2.GaussianBlur(torso_mask, (25, 25), 0)
    
    # Darken the original shirt heavily so it forms a natural shadow behind the garment
    bg_darkening = 1.0 - (torso_mask * 0.6)

    # ============================================================
    # 8. ARM / HAND OCCLUSION
    # ============================================================
    occ_mask = np.zeros((H, W), dtype=np.float32)

    def draw_arm(shoulder_lm, elbow_lm, wrist_lm, index_lm):
        if elbow_lm.visibility > 0.45 and wrist_lm.visibility > 0.45:
            E = px(elbow_lm)
            Wp = px(wrist_lm)
            thickness = max(2, int(shoulder_width * 0.06))
            cv2.line(occ_mask, (int(E[0]), int(E[1])), (int(Wp[0]), int(Wp[1])), 1.0, thickness=thickness)
            cv2.circle(occ_mask, (int(E[0]), int(E[1])), int(thickness/2), 1.0, -1)
            cv2.circle(occ_mask, (int(Wp[0]), int(Wp[1])), int(thickness/2), 1.0, -1)

        if wrist_lm.visibility > 0.45 and index_lm.visibility > 0.45:
            Wp = px(wrist_lm)
            I = px(index_lm)
            thickness = max(3, int(shoulder_width * 0.12))
            cv2.line(occ_mask, (int(Wp[0]), int(Wp[1])), (int(I[0]), int(I[1])), 1.0, thickness=thickness)
            cv2.circle(occ_mask, (int(Wp[0]), int(Wp[1])), int(thickness/2), 1.0, -1)
            cv2.circle(occ_mask, (int(I[0]), int(I[1])), int(thickness/2), 1.0, -1)

    draw_arm(lms[LS], lms[LE], lms[LW], lms[LI])
    draw_arm(lms[RS], lms[RE], lms[RW], lms[RI])

    # Head and Neck Occlusion
    head_points = []
    for idx in [mp_pose.PoseLandmark.NOSE.value, mp_pose.PoseLandmark.LEFT_EAR.value, mp_pose.PoseLandmark.RIGHT_EAR.value]:
        if lms[idx].visibility > 0.30:
            head_points.append(px(lms[idx]))
            
    neck_base = shoulder_center - vertical_unit * (shoulder_width * 0.03)
    head_points.append(neck_base)
    
    if len(head_points) >= 3:
        pts = np.array(head_points, dtype=np.int32)
        hull = cv2.convexHull(pts)
        cv2.fillConvexPoly(occ_mask, hull, 1.0)

    occ_mask = cv2.GaussianBlur(occ_mask, (9, 9), 0)
    occ_mask = np.clip(occ_mask, 0.0, 1.0)

    # ============================================================
    # 9. SHADING EFFECTS (FAKE 3D VOLUME)
    # ============================================================
    # We add a subtle vignette to the alpha mask to darken the edges of the clothing
    # This gives it a curved 3D feel!
    foreground = warped[:, :, :3].astype(np.float32)
    
    dist_transform = cv2.distanceTransform((alpha > 0).astype(np.uint8), cv2.DIST_L2, 3)
    cv2.normalize(dist_transform, dist_transform, 0, 1.0, cv2.NORM_MINMAX)
    
    # Edges (distance 0) get darkened slightly, center gets full brightness
    volume_shading = 0.8 + (dist_transform * 0.2)
    foreground = foreground * volume_shading[:, :, None]

    # ============================================================
    # 10. FINAL COMPOSITE
    # ============================================================
    final_alpha = alpha * (1.0 - occ_mask)
    alpha_3d = final_alpha[:, :, None]

    background = bgr_img.astype(np.float32) * bg_darkening[:, :, None]

    result = foreground * alpha_3d + background * (1.0 - alpha_3d)
    result = np.clip(result, 0, 255).astype(np.uint8)

    return result\n"""

lines = lines[:start_idx] + [new_func] + lines[end_idx:]
with open('app.py', 'w', encoding='utf-8') as f:
    f.writelines(lines)
