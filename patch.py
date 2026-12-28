import sys

def patch_app():
    with open('app.py', 'r', encoding='utf-8') as f:
        content = f.read()

    import re
    
    # 1. Patch perspective_overlay_on_photo
    new_vto_func = """def perspective_overlay_on_photo(
    bgr_img,
    shirt_rgba,
    size_index=2,
    kind="men"
):
    if bgr_img is None:
        raise RuntimeError("Could not read the uploaded image.")

    H, W = bgr_img.shape[:2]

    # Normalize image resolution for consistent pose processing if ultra high resolution
    max_dim = 1600
    if max(H, W) > max_dim:
        scale_down = max_dim / float(max(H, W))
        proc_w = int(W * scale_down)
        proc_h = int(H * scale_down)
        proc_img = cv2.resize(bgr_img, (proc_w, proc_h), interpolation=cv2.INTER_AREA)
    else:
        proc_img = bgr_img

    rgb = cv2.cvtColor(proc_img, cv2.COLOR_BGR2RGB)
    pose_res = pose.process(rgb)

    if not pose_res.pose_landmarks:
        raise RuntimeError("Could not detect a person. Please upload a clear front-facing photo.")

    lms = pose_res.pose_landmarks.landmark

    LS = mp_pose.PoseLandmark.LEFT_SHOULDER.value
    RS = mp_pose.PoseLandmark.RIGHT_SHOULDER.value
    LH = mp_pose.PoseLandmark.LEFT_HIP.value
    RH = mp_pose.PoseLandmark.RIGHT_HIP.value
    NOSE = mp_pose.PoseLandmark.NOSE.value
    L_EAR = mp_pose.PoseLandmark.LEFT_EAR.value
    R_EAR = mp_pose.PoseLandmark.RIGHT_EAR.value
    MOUTH_L = mp_pose.PoseLandmark.MOUTH_LEFT.value
    MOUTH_R = mp_pose.PoseLandmark.MOUTH_RIGHT.value

    ls_lm, rs_lm = lms[LS], lms[RS]
    lh_lm, rh_lm = lms[LH], lms[RH]

    if max(ls_lm.visibility, rs_lm.visibility) < 0.30:
        raise RuntimeError("Shoulders are not clearly visible. Please upload a front-facing photo showing upper body.")

    def px(lm):
        return np.array([lm.x * W, lm.y * H], dtype=np.float32)

    LS_px = px(ls_lm)
    RS_px = px(rs_lm)

    shoulder_vector = RS_px - LS_px
    shoulder_width = np.linalg.norm(shoulder_vector)
    
    nose_px = px(lms[NOSE])
    shoulder_center = (LS_px + RS_px) / 2.0
    face_dist = np.linalg.norm(nose_px - shoulder_center)
    
    # Stabilize effective shoulder width for side poses
    eff_shoulder_width = max(shoulder_width, face_dist * 1.8)

    if eff_shoulder_width < 25:
        raise RuntimeError("Person is too far from camera or shoulders are unclear.")

    shoulder_unit = shoulder_vector / max(shoulder_width, 1e-5)

    # Vertical direction pointing down torso (perpendicular to shoulder vector)
    vertical_unit = np.array([shoulder_unit[1], -shoulder_unit[0]], dtype=np.float32)
    if vertical_unit[1] < 0:
        vertical_unit = -vertical_unit

    # Check hip visibility & boundary
    hips_visible = (lh_lm.visibility > 0.35 and rh_lm.visibility > 0.35 and 0 <= lh_lm.y <= 1.2 and 0 <= rh_lm.y <= 1.2)

    if hips_visible:
        LH_px = px(lh_lm)
        RH_px = px(rh_lm)
        hip_center = (LH_px + RH_px) / 2.0
        torso_height = np.linalg.norm(hip_center - shoulder_center)
        if torso_height < 30:
            torso_height = eff_shoulder_width * 1.30
            hip_center = shoulder_center + vertical_unit * torso_height
    else:
        # Fallback torso height estimate based on stabilized shoulder width
        torso_height = eff_shoulder_width * 1.35
        hip_center = shoulder_center + vertical_unit * torso_height

    # Clothing size multiplier (XS=0.85 to XXXL=1.45)
    scale_table = [0.85, 0.95, 1.05, 1.15, 1.25, 1.35, 1.45]
    size_idx = max(0, min(size_index, len(scale_table) - 1))
    scale = scale_table[size_idx]

    shirt = crop_transparent(shirt_rgba)
    sh, sw = shirt.shape[:2]
    if sw < 10 or sh < 10:
        raise RuntimeError("Garment image is invalid or empty.")

    target_width = eff_shoulder_width * 2.2 * scale
    target_height = torso_height * 1.2 * scale

    # Align top collar slightly above shoulder line
    top_center = shoulder_center - vertical_unit * (torso_height * 0.15)
    bottom_center = shoulder_center + vertical_unit * (target_height - torso_height * 0.15)

    half_top = target_width * 0.50
    half_bottom = target_width * 0.48

    dst_tl = top_center - shoulder_unit * half_top
    dst_tr = top_center + shoulder_unit * half_top
    dst_br = bottom_center + shoulder_unit * half_bottom
    dst_bl = bottom_center - shoulder_unit * half_bottom
    
    # ADVANCED PIECEWISE AFFINE GRID WITH SLEEVES
    le_lm = lms[mp_pose.PoseLandmark.LEFT_ELBOW.value]
    re_lm = lms[mp_pose.PoseLandmark.RIGHT_ELBOW.value]
    
    P0 = dst_tl.copy()
    P2 = dst_tr.copy()
    P6 = dst_bl.copy()
    P8 = dst_br.copy()
    
    # Left Sleeve tracking (User's Right Arm in image)
    if le_lm.visibility > 0.35:
        LE_px = px(le_lm)
        arm_vec = LE_px - LS_px
        if np.linalg.norm(arm_vec) > 10:
            P0 = LS_px + arm_vec * (0.8 * scale) - vertical_unit * (torso_height * 0.15)
            
    # Right Sleeve tracking
    if re_lm.visibility > 0.35:
        RE_px = px(re_lm)
        arm_vec = RE_px - RS_px
        if np.linalg.norm(arm_vec) > 10:
            P2 = RS_px + arm_vec * (0.8 * scale) - vertical_unit * (torso_height * 0.15)
            
    P1 = (P0 + P2) / 2.0
    P7 = (P6 + P8) / 2.0
    P3 = (P0 + P6) / 2.0
    P5 = (P2 + P8) / 2.0
    P4 = (P0 + P2 + P6 + P8) / 4.0

    src_points = np.float32([
        [0, 0], [sw/2, 0], [sw-1, 0],
        [0, sh/2], [sw/2, sh/2], [sw-1, sh/2],
        [0, sh-1], [sw/2, sh-1], [sw-1, sh-1]
    ])
    dst_points = np.float32([P0, P1, P2, P3, P4, P5, P6, P7, P8])
    
    def piecewise_affine_warp(src_img, src_pts, dst_pts, out_shape):
        out = np.zeros((out_shape[0], out_shape[1], 4), dtype=np.uint8)
        triangles = [[0,1,3],[1,4,3],[1,2,4],[2,5,4],[3,4,6],[4,7,6],[4,5,7],[5,8,7]]
        for tri in triangles:
            pt_src = src_pts[tri]
            pt_dst = dst_pts[tri]
            x, y, w, h = cv2.boundingRect(pt_dst.astype(np.float32))
            if w <= 0 or h <= 0: continue
            
            mask = np.zeros((h, w), dtype=np.uint8)
            local_dst = pt_dst - [x, y]
            cv2.fillConvexPoly(mask, np.int32(local_dst), 255)
            
            M = cv2.getAffineTransform(pt_src, pt_dst)
            warped = cv2.warpAffine(src_img, M, (out_shape[1], out_shape[0]), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
            
            crop = warped[y:y+h, x:x+w]
            mask_3d = mask[:, :, None] / 255.0
            roi = out[y:y+h, x:x+w]
            
            out[y:y+h, x:x+w] = roi * (1 - mask_3d) + crop * mask_3d
            
        return out
        
    warped = piecewise_affine_warp(shirt, src_points, dst_points, (H, W))

    # ----------------------------------------------------
    # FOREARM & HAND OCCLUSION
    # ----------------------------------------------------
    occ_mask = np.zeros((H, W), dtype=np.float32)
    
    def draw_arm_occlusion(elbow_lm, wrist_lm, index_lm):
        if min(elbow_lm.visibility, wrist_lm.visibility) > 0.4:
            E_px = px(elbow_lm)
            W_px = px(wrist_lm)
            if np.linalg.norm(E_px - W_px) > 10:
                cv2.line(occ_mask, (int(E_px[0]), int(E_px[1])), (int(W_px[0]), int(W_px[1])), 1.0, thickness=int(eff_shoulder_width * 0.35))
        if min(wrist_lm.visibility, index_lm.visibility) > 0.4:
            W_px = px(wrist_lm)
            I_px = px(index_lm)
            if np.linalg.norm(W_px - I_px) > 10:
                cv2.line(occ_mask, (int(W_px[0]), int(W_px[1])), (int(I_px[0]), int(I_px[1])), 1.0, thickness=int(eff_shoulder_width * 0.25))

    draw_arm_occlusion(lms[mp_pose.PoseLandmark.LEFT_ELBOW.value], lms[mp_pose.PoseLandmark.LEFT_WRIST.value], lms[mp_pose.PoseLandmark.LEFT_INDEX.value])
    draw_arm_occlusion(lms[mp_pose.PoseLandmark.RIGHT_ELBOW.value], lms[mp_pose.PoseLandmark.RIGHT_WRIST.value], lms[mp_pose.PoseLandmark.RIGHT_INDEX.value])
    
    # ----------------------------------------------------
    # Head / Neck Occlusion Masking
    # ----------------------------------------------------
    head_points = []
    for lm_idx in [NOSE, L_EAR, R_EAR, MOUTH_L, MOUTH_R]:
        lm = lms[lm_idx]
        if lm.visibility > 0.25:
            head_points.append([int(lm.x * W), int(lm.y * H)])

    if lms[MOUTH_L].visibility > 0.25 and lms[MOUTH_R].visibility > 0.25:
        chin_y = int(max(lms[MOUTH_L].y, lms[MOUTH_R].y) * H + 0.02 * H)
        chin_x = int((lms[MOUTH_L].x + lms[MOUTH_R].x) / 2.0 * W)
        head_points.append([chin_x, chin_y])

    if len(head_points) >= 3:
        pts = np.array(head_points, dtype=np.int32)
        hull = cv2.convexHull(pts)
        cv2.fillConvexPoly(occ_mask, hull, 1.0)
        
    occ_mask = cv2.GaussianBlur(occ_mask, (15, 15), 0)

    # Alpha channel blending & edge smoothing
    alpha = (warped[:, :, 3].astype(np.float32) / 255.0)

    # Apply all occlusion masks
    alpha = alpha * (1.0 - occ_mask)
    alpha = cv2.GaussianBlur(alpha, (3, 3), 0)
    alpha_3d = alpha[:, :, None]

    fg = warped[:, :, :3].astype(np.float32)
    bg = bgr_img.astype(np.float32)

    result = fg * alpha_3d + bg * (1.0 - alpha_3d)
    result = np.clip(result, 0, 255).astype(np.uint8)

    return result"""

    pattern_vto = re.compile(r'def perspective_overlay_on_photo.*?return result\n', re.DOTALL)
    content = pattern_vto.sub(new_vto_func + '\n', content)
    
    # 2. Patch place_order for IST timezone
    new_place_order = """@app.route("/api/orders", methods=["POST"])
@login_required
def place_order():
    try:
        data = request.json
        cart_item_id = data.get('cart_item_id')
        
        if not cart_item_id:
             return jsonify({"success": False, "error": "No item specified"}), 400

        c_item = CartItem.query.filter_by(id=cart_item_id, user_id=current_user.id).first()
        if not c_item:
            return jsonify({"success": False, "error": "Item not found in cart"}), 404

        total_amount = c_item.price * c_item.quantity
        
        # Generate unique order ID: VTO-YYYYMMDD-ID
        import datetime
        now = datetime.datetime.utcnow() + datetime.timedelta(hours=5, minutes=30)
        date_str = now.strftime("%Y%m%d")
        unique_suffix = str(int(now.timestamp()))[-6:]
        order_identifier = f"VTO-{date_str}-{unique_suffix}"

        address = data.get('address', 'Dummy Address, India')

        new_order = Order(
            order_id=order_identifier,
            user_id=current_user.id,
            total_amount=total_amount,
            status="Order Placed",
            delivery_address=address,
            created_at=now
        )
        db.session.add(new_order)
        db.session.flush() # To get new_order.id

        o_item = OrderItem(
            order_id=new_order.id,
            garment_id=c_item.garment_id,
            garment_name=c_item.garment_name,
            garment_image=c_item.garment_image,
            size=c_item.selected_size,
            category=c_item.category,
            price=c_item.price,
            quantity=c_item.quantity
        )
        db.session.add(o_item)
        db.session.delete(c_item)

        notif = Notification(
            user_id=current_user.id,
            order_id=order_identifier,
            message=f"Your order #{order_identifier} has been placed successfully.",
            type="success",
            created_at=now
        )
        db.session.add(notif)

        db.session.commit()

        return jsonify({"success": True, "order_id": order_identifier})

    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "error": str(e)}), 500"""

    pattern_order = re.compile(r'@app\.route\("/api/orders", methods=\["POST"\]\).*?return jsonify\(\{"success": False, "error": str\(e\)\}\), 500', re.DOTALL)
    content = pattern_order.sub(new_place_order, content)
    
    with open('app.py', 'w', encoding='utf-8') as f:
        f.write(content)
        
    print("Patch script finished.")

if __name__ == '__main__':
    patch_app()
