@app.route("/")
@login_required
def home():
    return render_template("index.html", active="home")

@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":

        name = request.form.get("name")
        gender = request.form.get("gender")
        email = request.form.get("email")
        password = request.form.get("password")

        user = User(
            name=name,
            gender=gender,
            email=email,
            password=generate_password_hash(password)
        )

        db.session.add(user)
        db.session.commit()

        flash("Account created successfully")
        return redirect(url_for("login"))

    return render_template("signup.html", active="signup")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":

        email = request.form.get("email")
        password = request.form.get("password")

        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password, password):
            login_user(user)
            return redirect(url_for("home"))

        flash("Invalid login")

    return render_template("login.html", active="login")

@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("login"))

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    gender = db.Column(db.String(20))
    email = db.Column(db.String(120), unique=True)
    password = db.Column(db.String(200))

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))



# Transparent, front-view PNGs in static/shirts/ and static/women/
CATALOG_MEN = [
    {"id": 1, "name": "Classic Navy Tee", "image": "shirt1.png"},
    {"id": 2, "name": "Casual White Tee", "image": "shirt2.png"},
    {"id": 3, "name": "Sky Blue Tee",     "image": "shirt3.png"},
    {"id": 4, "name": "Classic Navy Tee", "image": "shirt4.png"},
    {"id": 5, "name": "Casual White Tee", "image": "shirt5.png"},
    {"id": 6, "name": "Sky Blue Tee",     "image": "shirt6.png"},
    {"id": 7, "name": "Sky Blue Tee",     "image": "shirt7.png"},

]
CATALOG_WOMEN = [
    {"id": 101, "name": "Black Top", "image": "top1.png"},
    {"id": 103, "name": "Orange Top", "image": "top3.png"},
    {"id": 104, "name": "Top",  "image": "top4.png"},
    {"id": 105, "name": "Blazzer",   "image": "top5.png"},
    {"id": 106, "name": "Blazzer",   "image": "top6.png"},
    {"id": 107, "name": "Blazzer",   "image": "top7.png"},
    {"id": 108, "name": "Blazzer",   "image": "top8.png"},
    {"id": 109, "name": "Blazzer",   "image": "top9.png"},
    {"id": 111, "name": "Blazzer",   "image": "top11.png"},
    {"id": 112, "name": "Blazzer",   "image": "top12.png"},
    {"id": 113, "name": "Blazzer",   "image": "top13.png"},
    

]
SIZES = ["XS", "S", "M", "L", "XL", "XXL", "XXXL"]

# App state for live try-on
size_index = 2          # default M
selected_index = 0      # index within current catalog
active_catalog = "men"  # "men" or "women"

# ============== MediaPipe ==============
mp_pose = mp.solutions.pose
mp_hands = mp.solutions.hands
mp_draw = mp.solutions.drawing_utils
mp_style = mp.solutions.drawing_styles

pose = mp_pose.Pose(min_detection_confidence=0.6,
                    min_tracking_confidence=0.6,
                    model_complexity=1)
hands = mp_hands.Hands(max_num_hands=2,
                       min_detection_confidence=0.5,
                       min_tracking_confidence=0.5)

# ============== Size pills + smoothing ==============
PILL_X, PILL_Y0, PILL_R, PILL_PAD = 54, 60, 28, 18
pill_centers = []
SIZE_CLICK_COOLDOWN = 250
last_size_click_ms = 0

smooth_size_factor = 1.0
SMOOTH_ALPHA = 0.15

# Landmark smoothing for L/R/Collar anchors
_prev_pts = None
SMOOTH_LANDMARK_ALPHA = 0.22

# ============== Hover selection timing ==============
HOVER_RADIUS_PX = 42
HOVER_DWELL_MS = 550
last_hover_idx = None
hover_start_ms = 0

# ============== Nav buttons ==============
button_rects = {}  # {"prev": (x0,y0,x1,y1), "next": (x0,y0,x1,y1)}
BTN_HOVER_DWELL_MS = 600
last_btn_hover_key = None
btn_hover_start_ms = 0

# ================== Helpers ==================
def catalog_for(kind: str):
    return CATALOG_MEN if kind == "men" else CATALOG_WOMEN

def image_path_for(kind: str, filename: str):
    folder = "shirts" if kind == "men" else "women"
    return os.path.join("static", folder, filename)

def load_png_with_alpha(path):
    img = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if img is None:
        raise FileNotFoundError(path)
    if img.shape[2] == 3:
        alpha = np.full((img.shape[0], img.shape[1], 1), 255, dtype=np.uint8)
        img = np.concatenate([img, alpha], axis=2)
    return img

def crop_transparent(img):
    alpha = img[:, :, 3]
    coords = cv2.findNonZero(alpha)
    if coords is None:
        return img
    x, y, w, h = cv2.boundingRect(coords)
    return img[y:y+h, x:x+w]

def size_multiplier(idx):
    # XS..XXXL (0..6) ΓÇö tune if needed
    table = [0.95, 1.05, 1.15, 1.22, 1.30, 1.38, 1.45]
    return table[max(0, min(idx, len(table)-1))]

def women_size_multiplier(idx):
    # XS..XXXL (0..6) ΓÇö tune if needed
    table =[ 0.75, 0.85, 0.95, 1.02, 1.08, 1.15, 1.22]
    return table[max(0, min(idx, len(table)-1))]



def draw_nav_buttons(frame):
    """Draw 'Previous' & 'Next' buttons and record rectangles for hit-test."""
    global button_rects
    H, W = frame.shape[:2]

    # button sizes relative to frame
    bw = int(0.16 * W)
    bh = int(0.08 * H)
    pad = int(0.02 * W)

    # place them bottom right
    x_next = W - pad - bw
    y_next = H - pad - bh
    x_prev = x_next - pad - bw
    y_prev = y_next

    def _btn(x0, y0, w, h, label):
        x1, y1 = x0 + w, y0 + h
        cv2.rectangle(frame, (x0, y0), (x1, y1), (45, 45, 45), -1)
        cv2.rectangle(frame, (x0, y0), (x1, y1), (255, 255, 255), 2)
        (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.8, 2)
        cx = x0 + w // 2 - tw // 2
        cy = y0 + h // 2 + th // 3
        cv2.putText(frame, label, (cx, cy), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
        return (x0, y0, x1, y1)

    button_rects["prev"] = _btn(x_prev, y_prev, bw, bh, "Previous")
    button_rects["next"] = _btn(x_next, y_next, bw, bh, "Next")

def draw_size_pills(frame, active_idx):
    """Draw vertical size pills on left side, return centers for hit-test."""
    centers = []
    for i, s in enumerate(SIZES):
        cy = PILL_Y0 + i * (2 * PILL_R + PILL_PAD)
        centers.append((PILL_X, cy))
        fill  = (50, 205, 50) if i == active_idx else (210, 255, 255)
        border = (255, 255, 255) if i == active_idx else (210, 210, 210)
        cv2.circle(frame, (PILL_X, cy), PILL_R, fill, -1)
        cv2.circle(frame, (PILL_X, cy), PILL_R, border, 2)
        cv2.putText(frame, s, (PILL_X - 18, cy + 6),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (20, 40, 40), 2)
    return centers

def on_mouse(event, x, y, flags, userdata):
    """Mouse fallback: click on size pills OR on Previous/Next buttons."""
    global size_index, last_size_click_ms, smooth_size_factor, selected_index, shirt_rgba, _prev_pts
    if event != cv2.EVENT_LBUTTONDOWN:
        return

    # Buttons
    for key, (x0, y0, x1, y1) in button_rects.items():
        if x0 <= x <= x1 and y0 <= y <= y1:
            if key == "prev":
                selected_index = (selected_index - 1) % len(userdata["CATALOG"])
            elif key == "next":
                selected_index = (selected_index + 1) % len(userdata["CATALOG"])
            product = userdata["CATALOG"][selected_index]
            shirt_rgba = load_png_with_alpha(image_path_for(userdata["kind"], product["image"]))
            _prev_pts = None
            return

    # Size pills
    now = int(time.time() * 1000)
    if (now - last_size_click_ms) < SIZE_CLICK_COOLDOWN:
        return
    for i, (cx, cy) in enumerate(pill_centers):
        if (x - cx) ** 2 + (y - cy) ** 2 <= (PILL_R + 4) ** 2:
            size_index = i
            smooth_size_factor = size_multiplier(size_index)
            last_size_click_ms = now
            break

def count_extended_fingers(hand_landmarks):
    """Simple 4-finger counter (ignores thumb)."""
    if hand_landmarks is None or len(hand_landmarks) < 21:
        return 0
    tips = [8, 12, 16, 20]
    pips = [6, 10, 14, 18]
    cnt = 0
    for t, p in zip(tips, pips):
        if hand_landmarks[t].y < hand_landmarks[p].y:
            cnt += 1
    return cnt

def shoulder_metrics(lms, W, H):
    """Return ((Lx,Ly),(Rx,Ry),(mid_x,mid_y), dist, angle)."""
    L = mp_pose.PoseLandmark.LEFT_SHOULDER.value
    R = mp_pose.PoseLandmark.RIGHT_SHOULDER.value
    l = lms[L]; r = lms[R]
    lx, ly = int(l.x * W), int(l.y * H)
    rx, ry = int(r.x * W), int(r.y * H)
    cx, cy = (lx + rx) // 2, (ly + ry) // 2
    dist = float(np.hypot(rx - lx, ry - ly))
    angle = np.arctan2(ry - ly, rx - lx)  # radians
    if angle > np.pi/2: angle -= np.pi
    elif angle < -np.pi/2: angle += np.pi
    return (lx, ly), (rx, ry), (cx, cy), dist, angle

def ema_smooth(points):
    """EMA smoothing for a list of (x,y) pixel points."""
    global _prev_pts
    pts = np.array(points, dtype=np.float32)
    if _prev_pts is None or _prev_pts.shape != pts.shape:
        _prev_pts = pts.copy()
        return pts
    _prev_pts = (1 - SMOOTH_LANDMARK_ALPHA) * _prev_pts + SMOOTH_LANDMARK_ALPHA * pts
    return _prev_pts

def shirt_affine_warp_to_torso(canvas_bgr, shirt_rgba, L, R, C):
    """
    Affine-warp the shirt image to match three destination points:
    L: left shoulder (x,y), R: right shoulder (x,y), C: collar center (x,y)
    """
    Hc, Wc = canvas_bgr.shape[:2]
    Hs, Ws = shirt_rgba.shape[:2]

    # Source reference points inside the PNG (fractions of W/H)
    src_L = (0.23 * Ws, 0.18 * Hs)
    src_R = (0.77 * Ws, 0.18 * Hs)
    src_C = (0.50 * Ws, 0.08 * Hs)
    src = np.float32([src_L, src_R, src_C])

    dst = np.float32([L, R, C])

    M = cv2.getAffineTransform(src, dst)
    warped = cv2.warpAffine(
        shirt_rgba, M, (Wc, Hc),
        flags=cv2.INTER_LINEAR,
        borderMode=cv2.BORDER_TRANSPARENT
    )

    if warped.shape[2] == 3:
        alpha = np.ones((Hc, Wc, 1), dtype=np.float32)
        warped = np.concatenate([warped, (alpha * 255).astype(np.uint8)], axis=2)
    a = warped[:, :, 3:4].astype(np.float32) / 255.0
    canvas_bgr[:] = (a * warped[:, :, :3] + (1 - a) * canvas_bgr).astype(np.uint8)
    return canvas_bgr

def screen_left_right_centroids(hands_res, W, H):
    """
    Returns (left_xy, right_xy) as screen-side centroids, ignoring handedness labels.
    If only one hand is detected, both left_xy and right_xy will be that same hand.
    """
    if not (hands_res and hands_res.multi_hand_landmarks):
        return None, None

    cents = []
    for lm in hands_res.multi_hand_landmarks:
        xs = [p.x for p in lm.landmark]
        ys = [p.y for p in lm.landmark]
        cents.append((int(np.mean(xs) * W), int(np.mean(ys) * H)))

    if not cents:
        return None, None

    cents.sort(key=lambda c: c[0])          # smaller x = screen-left
    left_xy  = cents[0]
    right_xy = cents[-1] if len(cents) >= 2 else cents[0]
    return left_xy, right_xy

# ================== Live Try-on Loop ==================
def tryon_loop(initial_pid: int):
    global selected_index, size_index, smooth_size_factor, pill_centers, _prev_pts
    global last_hover_idx, hover_start_ms, button_rects, shirt_rgba
    global last_btn_hover_key, btn_hover_start_ms, active_catalog

    # pick the currently active catalog
    CATALOG = catalog_for(active_catalog)
    ids = [p["id"] for p in CATALOG]
    if initial_pid in ids:
        selected_index = ids.index(initial_pid)
    else:
        selected_index = 0

    def load_current():
        p = CATALOG[selected_index]
        return load_png_with_alpha(image_path_for(active_catalog, p["image"]))
    shirt_rgba = crop_transparent(load_current())

    smooth_size_factor = size_multiplier(size_index)
    _prev_pts = None  # reset EMA when starting
    last_hover_idx = None
    hover_start_ms = 0
    last_btn_hover_key = None
    btn_hover_start_ms = 0

    # --- Camera & Window size ---
    CAM_W, CAM_H = 1280, 720
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("ERROR: Cannot open camera")
        return
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, CAM_W)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAM_H)
    cap.set(cv2.CAP_PROP_FPS, 30)

    WIN = "Virtual Fitting Room"
    cv2.namedWindow(WIN, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(WIN, CAM_W, CAM_H)
    cv2.setMouseCallback(WIN, on_mouse, {"CATALOG": CATALOG, "kind": active_catalog})

    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break

            # selfie view
            frame = cv2.flip(frame, 1)
            H, W = frame.shape[:2]
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

            pose_res = pose.process(rgb)
            hands_res = hands.process(rgb)
            lh_xy, rh_xy = screen_left_right_centroids(hands_res, W, H)

            # (optional) draw pose for debugging
            if pose_res.pose_landmarks:
                mp_draw.draw_landmarks(
                    frame, pose_res.pose_landmarks, mp_pose.POSE_CONNECTIONS,
                    landmark_drawing_spec=mp_style.get_default_pose_landmarks_style()
                )

            # === Affine overlay anchored to torso ===
            if pose_res.pose_landmarks:
                lms = pose_res.pose_landmarks.landmark
                try:
                    (Lx, Ly), (Rx, Ry), (midx, midy), dist, _ = shoulder_metrics(lms, W, H)
                    mid = (midx, midy)

                    # Collar using nose -> shoulder-mid direction (keeps it at the neck)
                    nose = lms[mp_pose.PoseLandmark.NOSE.value]
                    nose_px = (int(nose.x * W), int(nose.y * H))
                    v_up = np.array([nose_px[0] - mid[0], nose_px[1] - mid[1]], dtype=np.float32)

                    t = 0.45  # controls collar height
                    min_off = -0.50 * dist
                    max_off = -0.15 * dist
                    C_guess = np.array(mid, dtype=np.float32) + t * v_up
                    dy = C_guess[1] - mid[1]
                    dy = np.clip(dy, min_off, max_off)
                    C = (int(mid[0]), int(mid[1] + dy))

                    L = (Lx, Ly)
                    R = (Rx, Ry)

                    # Smooth anchors
                    LRC = ema_smooth([L, R, C])
                    Ls_px = (float(LRC[0][0]), float(LRC[0][1]))
                    Rs_px = (float(LRC[1][0]), float(LRC[1][1]))
                    Cs_px = (float(LRC[2][0]), float(LRC[2][1]))

                    # Apply size scaling around collar
                    target = women_size_multiplier(size_index) if active_catalog == "women" else size_multiplier(size_index)
                    # (removed duplicate 'global smooth_size_factor')
                    smooth_size_factor = (1 - SMOOTH_ALPHA) * smooth_size_factor + SMOOTH_ALPHA * target

                    vL = np.array([Ls_px[0] - Cs_px[0], Ls_px[1] - Cs_px[1]], dtype=np.float32)
                    vR = np.array([Rs_px[0] - Cs_px[0], Rs_px[1] - Cs_px[1]], dtype=np.float32)
                    Ls_px = (Cs_px[0] + vL[0] * smooth_size_factor, Cs_px[1] + vL[1] * smooth_size_factor)
                    Rs_px = (Cs_px[0] + vR[0] * smooth_size_factor, Cs_px[1] + vR[1] * smooth_size_factor)

                    # Warp & blend
                    frame = shirt_affine_warp_to_torso(frame, shirt_rgba, Ls_px, Rs_px, Cs_px)

                except Exception:
                    pass

            # Draw size pills (updates centers for hit-testing)
            pill_centers = draw_size_pills(frame, size_index)

            now_ms = int(time.time() * 1000)
            # --- LEFT hand hover-to-select SIZE (no click) ---
            if lh_xy:
                hx, hy = lh_xy
                nearest_idx = None
                nearest_d2 = 1e9
                for i, (cx, cy) in enumerate(pill_centers):
                    d2 = (hx - cx) ** 2 + (hy - cy) ** 2
                    if d2 < nearest_d2:
                        nearest_d2 = d2
                        nearest_idx = i
                if nearest_idx is not None and nearest_d2 <= (HOVER_RADIUS_PX ** 2):
                    if last_hover_idx != nearest_idx:
                        last_hover_idx = nearest_idx
                        hover_start_ms = now_ms
                    else:
                        if (now_ms - hover_start_ms) >= HOVER_DWELL_MS:
                            if size_index != nearest_idx:
                                size_index = nearest_idx
                                smooth_size_factor = size_multiplier(size_index)
                            hover_start_ms = now_ms
                    # visual feedback ring
                    cx, cy = pill_centers[nearest_idx]
                    cv2.circle(frame, (cx, cy), PILL_R + 8, (40, 200, 255), 2)
                else:
                    last_hover_idx = None
            else:
                last_hover_idx = None

            # Draw navigation buttons
            draw_nav_buttons(frame)

            # --- RIGHT hand hover-to-trigger PREV/NEXT ---
            if rh_xy and button_rects:
                hx, hy = rh_xy
                hover_key = None
                for key, (x0, y0, x1, y1) in button_rects.items():
                    if x0 <= hx <= x1 and y0 <= hy <= y1:
                        hover_key = key
                        break

                if hover_key is not None:
                    if last_btn_hover_key != hover_key:
                        last_btn_hover_key = hover_key
                        btn_hover_start_ms = now_ms
                    else:
                        if (now_ms - btn_hover_start_ms) >= BTN_HOVER_DWELL_MS:
                            if hover_key == "prev":
                                selected_index = (selected_index - 1) % len(CATALOG)
                            else:
                                selected_index = (selected_index + 1) % len(CATALOG)
                            product = CATALOG[selected_index]
                            shirt_rgba = load_png_with_alpha(image_path_for(active_catalog, product["image"]))
                            _prev_pts = None
                            btn_hover_start_ms = now_ms
                    # highlight hovered button
                    (x0, y0, x1, y1) = button_rects[hover_key]
                    cv2.rectangle(frame, (x0, y0), (x1, y1), (40, 200, 255), 3)
                else:
                    last_btn_hover_key = None
            else:
                last_btn_hover_key = None

            cv2.putText(frame, "Screen-left hand: sizes ΓÇó Screen-right hand: Prev/Next",
                        (30, H - 24), cv2.FONT_HERSHEY_SIMPLEX, 0.52, (255, 255, 255), 1)

            cv2.imshow(WIN, frame)
            key = cv2.waitKey(1) & 0xFF
            if key in (27, ord('q')):  # ESC or q
                break
            if key == ord(']') or key == ord('n'):  # keyboard next
                selected_index = (selected_index + 1) % len(CATALOG)
                product = CATALOG[selected_index]
                shirt_rgba = load_png_with_alpha(image_path_for(active_catalog, product["image"]))
                _prev_pts = None
            if key == ord('[') or key == ord('p'):  # keyboard prev
                selected_index = (selected_index - 1) % len(CATALOG)
                product = CATALOG[selected_index]
                shirt_rgba = load_png_with_alpha(image_path_for(active_catalog, product["image"]))
                _prev_pts = None
            if key in [ord(ch) for ch in "0123456"]:  # 0..6 sizes
                size_index = int(chr(key))
                smooth_size_factor = size_multiplier(size_index)

    finally:
        cap.release()
        cv2.destroyAllWindows()

# ================== Photo Upload Try-on ==================
def allowed_file(fname: str):
    return "." in fname and fname.rsplit(".", 1)[1].lower() in ALLOWED_EXTS

def overlay_on_photo(bgr_img: np.ndarray, shirt_rgba: np.ndarray) -> np.ndarray:
    rgb = cv2.cvtColor(bgr_img, cv2.COLOR_BGR2RGB)
    pose_res = pose.process(rgb)
    if not pose_res.pose_landmarks:
        raise RuntimeError("Could not detect a person/pose in the photo.")

    lms = pose_res.pose_landmarks.landmark
    H, W = bgr_img.shape[:2]
    (Lx, Ly), (Rx, Ry), (midx, midy), dist, _ = shoulder_metrics(lms, W, H)
    mid = (midx, midy)

    nose = lms[mp_pose.PoseLandmark.NOSE.value]
    nose_px = (int(nose.x * W), int(nose.y * H))
    v_up = np.array([nose_px[0] - mid[0], nose_px[1] - mid[1]], dtype=np.float32)

    t = 0.30
    min_off = -0.50 * dist
    max_off = -0.15 * dist
    C_guess = np.array(mid, dtype=np.float32) + t * v_up
    dy = C_guess[1] - mid[1]
    dy = np.clip(dy, min_off, max_off)
    C = (int(mid[0]), int(mid[1] + dy))

    L = (Lx, Ly)
    R = (Rx, Ry)
    LRC = ema_smooth([L, R, C])
    Ls_px = (float(LRC[0][0]), float(LRC[0][1]))
    Rs_px = (float(LRC[1][0]), float(LRC[1][1]))
    Cs_px = (float(LRC[2][0]), float(LRC[2][1]))

    # M size by default for photos
    target = 1.11
    vL = np.array([Ls_px[0] - Cs_px[0], Ls_px[1] - Cs_px[1]], dtype=np.float32)
    vR = np.array([Rs_px[0] - Cs_px[0], Rs_px[1] - Cs_px[1]], dtype=np.float32)
    Ls_px = (Cs_px[0] + vL[0] * target, Cs_px[1] + vL[1] * target)
    Rs_px = (Cs_px[0] + vR[0] * target, Cs_px[1] + vR[1] * target)

    return shirt_affine_warp_to_torso(bgr_img, shirt_rgba, Ls_px, Rs_px, Cs_px)

# ================== Routes ==================
@app.route("/men")
def men():
    return render_template("men.html", products=CATALOG_MEN, active="men")

@app.route("/women")
def women():
    return render_template("women.html", products=CATALOG_WOMEN, active="women")

@app.route("/men/tryon/<int:pid>")
def try_on_men(pid):
    global active_catalog
    active_catalog = "men"
    tryon_loop(pid)
    return redirect(url_for("men"))

@app.route("/women/tryon/<int:pid>")
def try_on_women(pid):
    global active_catalog
    active_catalog = "women"
    tryon_loop(pid)
    return redirect(url_for("women"))

