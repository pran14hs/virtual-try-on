import os
import time

import cv2
import numpy as np
import mediapipe as mp

from flask import (
    Flask,
    render_template,
    url_for,
    redirect,
    request,
    flash,
    jsonify
)

from flask_cors import CORS
from werkzeug.utils import secure_filename
from flask_sqlalchemy import SQLAlchemy
from flask_login import (
    LoginManager,
    UserMixin,
    login_user,
    login_required,
    logout_user,
    current_user
)
from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)


# ============================================================
# CONFIGURATION
# ============================================================

SELFIE_VIEW = True

UPLOAD_DIR = os.path.join("static", "uploads")

ALLOWED_EXTS = {"png", "jpg", "jpeg"}

SIZES = [
    "XS",
    "S",
    "M",
    "L",
    "XL",
    "XXL",
    "XXXL"
]


# ============================================================
# FLASK
# ============================================================

app = Flask(__name__)

app.secret_key = "dev-secret"

CORS(app)

# Maximum uploaded image size = 5 MB
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024


# ============================================================
# DATABASE
# ============================================================

os.makedirs(app.instance_path, exist_ok=True)

db_path = os.path.join(
    app.instance_path,
    "users.db"
)

app.config["SQLALCHEMY_DATABASE_URI"] = (
    "sqlite:///" + db_path.replace("\\", "/")
)

app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)


# ============================================================
# LOGIN
# ============================================================

login_manager = LoginManager()

login_manager.init_app(app)

login_manager.login_view = "login"


# ============================================================
# USER MODEL & CART MODEL
# ============================================================

class User(UserMixin, db.Model):

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    name = db.Column(
        db.String(100),
        nullable=False
    )

    gender = db.Column(
        db.String(20),
        nullable=False
    )

    email = db.Column(
        db.String(120),
        unique=True,
        nullable=False
    )

    password = db.Column(
        db.String(255),
        nullable=False
    )


class CartItem(db.Model):

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey('user.id'),
        nullable=False
    )

    garment_id = db.Column(
        db.Integer,
        nullable=False
    )

    garment_name = db.Column(
        db.String(120),
        nullable=False
    )

    garment_image = db.Column(
        db.String(250),
        nullable=False
    )

    selected_size = db.Column(
        db.String(20),
        nullable=False
    )

    category = db.Column(
        db.String(20),
        nullable=False
    )

    price = db.Column(
        db.Float,
        nullable=False,
        default=0.0
    )

    quantity = db.Column(
        db.Integer,
        default=1,
        nullable=False
    )

    created_at = db.Column(
        db.DateTime,
        default=db.func.current_timestamp()
    )

    user = db.relationship('User', backref=db.backref('cart_items', lazy=True, cascade="all, delete-orphan"))


class WishlistItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    garment_id = db.Column(db.Integer, nullable=False)
    garment_name = db.Column(db.String(120), nullable=False)
    garment_image = db.Column(db.String(250), nullable=False)
    category = db.Column(db.String(20), nullable=False)
    price = db.Column(db.Float, nullable=False, default=0.0)
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())

    user = db.relationship('User', backref=db.backref('wishlist_items', lazy=True, cascade="all, delete-orphan"))
class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.String(50), unique=True, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    total_amount = db.Column(db.Float, nullable=False, default=0.0)
    status = db.Column(db.String(50), default="Order Placed")
    delivery_address = db.Column(db.String(500), nullable=True)
    phone_number = db.Column(db.String(20), nullable=True)
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())

    user = db.relationship('User', backref=db.backref('orders', lazy=True, cascade="all, delete-orphan"))
    items = db.relationship('OrderItem', backref='order', lazy=True, cascade="all, delete-orphan")


class OrderItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('order.id'), nullable=False)
    garment_id = db.Column(db.Integer, nullable=False)
    garment_name = db.Column(db.String(120), nullable=False)
    garment_image = db.Column(db.String(250), nullable=False)
    size = db.Column(db.String(20), nullable=False)
    category = db.Column(db.String(20), nullable=False)
    price = db.Column(db.Float, nullable=False, default=0.0)
    quantity = db.Column(db.Integer, default=1)


class Notification(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    order_id = db.Column(db.String(50), nullable=True)
    message = db.Column(db.String(255), nullable=False)
    type = db.Column(db.String(50), default="info")
    status = db.Column(db.String(50), nullable=True)
    phone_number = db.Column(db.String(20), nullable=True)
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())

    user = db.relationship('User', backref=db.backref('notifications', lazy=True, cascade="all, delete-orphan"))



@login_manager.user_loader
def load_user(user_id):

    return User.query.get(
        int(user_id)
    )


# ============================================================
# CATALOG
# ============================================================

CATALOG_MEN = [

    {
        "id": 1,
        "name": "Classic Navy Shirt",
        "image": "shirt1.png",
        "category": "shirt",
        "gender": "men",
        "color": "navy",
        "price": 299.0,
        "searchKeywords": ["men", "navy", "blue", "classic", "tee", "t-shirt"]
    },

    {
        "id": 2,
        "name": "Forest Green Shirt",
        "image": "shirt2.png",
        "category": "shirt",
        "gender": "men",
        "color": "white",
        "price": 299.0,
        "searchKeywords": ["men", "white", "casual", "tee", "t-shirt"]
    },

    {
        "id": 3,
        "name": "Charcoal Grey Shirt",
        "image": "shirt3.png",
        "category": "shirt",
        "gender": "men",
        "color": "sky blue",
        "price": 399.0,
        "searchKeywords": ["men", "sky", "blue", "tee", "t-shirt"]
    },

    {
        "id": 4,
        "name": "Sky Blue Check Shirt",
        "image": "shirt4.png",
        "category": "polo",
        "gender": "men",
        "color": "navy",
        "price": 199.0,
        "searchKeywords": ["men", "navy", "polo", "shirt"]
    },

    {
        "id": 5,
        "name": "Peach Casual Shirt",
        "image": "shirt5.png",
        "category": "shirt",
        "gender": "men",
        "color": "white",
        "price": 299.0,
        "searchKeywords": ["men", "white", "formal", "shirt"]
    },

    {
        "id": 6,
        "name": "Classic Red Tee",
        "image": "shirt6.png",
        "category": "shirt",
        "gender": "men",
        "color": "sky blue",
        "price": 199.0,
        "searchKeywords": ["men", "sky", "blue", "formal", "shirt"]
    },

    {
        "id": 7,
        "name": "Classic Blue Tee",
        "image": "shirt7.png",
        "category": "shirt",
        "gender": "men",
        "color": "blue",
        "price": 199.0,
        "searchKeywords": ["men", "denim", "blue", "shirt"]
    }
]


CATALOG_WOMEN = [

    {
        "id": 101,
        "name": "Classic Black Top",
        "image": "top1.png",
        "category": "top",
        "gender": "women",
        "color": "black",
        "price": 250.0,
        "searchKeywords": ["women", "black", "top"]
    },

    {
        "id": 103,
        "name": "Denim Blue Button Top",
        "image": "top3.png",
        "category": "top",
        "gender": "women",
        "color": "orange",
        "price": 399.0,
        "searchKeywords": ["women", "blue", "button", "top"]
    },

    {
        "id": 104,
        "name": "Ruby Red Elegant Top",
        "image": "top4.png",
        "category": "top",
        "gender": "women",
        "color": "black",
        "price": 350.0,
        "searchKeywords": ["women", "red", "elegant", "top"]
    },

    {
        "id": 105,
        "name": "Floral White Dress",
        "image": "top5.png",
        "category": "blazer",
        "gender": "women",
        "color": "white",
        "price": 300.0,
        "searchKeywords": ["women", "floral", "white", "dress"]
    },

    {
        "id": 106,
        "name": "Collared Top",
        "image": "top6.png",
        "category": "top",
        "gender": "women",
        "color": "white",
        "price": 299.0,
        "searchKeywords": ["women", "white", "collar", "top"]
    },

    {
        "id": 107,
        "name": "Sky Blue Embroidered Kurta",
        "image": "top7.png",
        "category": "top",
        "gender": "women",
        "color": "sky blue",
        "price": 399.0,
        "searchKeywords": ["women", "blue", "embroidered", "kurta"]
    },

    {
        "id": 108,
        "name": "Blush Pink Crop Top",
        "image": "top8.png",
        "category": "blazer",
        "gender": "women",
        "color": "beige",
        "price": 299.0,
        "searchKeywords": ["women", "pink", "crop", "top"]
    },

    {
        "id": 109,
        "name": "Lavender Embroidered Kurta",
        "image": "top9.png",
        "category": "top",
        "gender": "women",
        "color": "red",
        "price": 399.0,
        "searchKeywords": ["women", "lavender", "Embroidered", "kurta"]
    },

    {
        "id": 111,
        "name": "Peach Denim Button Top",
        "image": "top11.png",
        "category": "top",
        "gender": "women",
        "color": "blue",
        "price": 350.0,
        "searchKeywords": ["women", "peach", "denim", "button", "top"]
    },

    {
        "id": 112,
        "name": "Classic White Shirt",
        "image": "top12.png",
        "category": "blazer",
        "gender": "women",
        "color": "black",
        "price": 300.0,
        "searchKeywords": ["women", "white", "shirtr"]
    },

    {
        "id": 113,
        "name": "Classic White Fullsleeve Shirt",
        "image": "top13.png",
        "category": "top",
        "gender": "women",
        "color": "white",
        "price": 600.0,
        "searchKeywords": ["women", "white", "fullsleeve", "shirt"]
    }
]

# ============================================================
# LIVE TRY-ON STATE
# ============================================================

size_index = 2

selected_index = 0

active_catalog = "men"


# ============================================================
# MEDIAPIPE
# ============================================================

mp_pose = mp.solutions.pose

mp_hands = mp.solutions.hands

mp_draw = mp.solutions.drawing_utils

mp_style = mp.solutions.drawing_styles


pose = mp_pose.Pose(
    static_image_mode=True,
    min_detection_confidence=0.6,
    min_tracking_confidence=0.6,
    model_complexity=1
)


hands = mp_hands.Hands(
    max_num_hands=2,
    min_detection_confidence=0.5,
    min_tracking_confidence=0.5
)


# ============================================================
# LIVE CAMERA SETTINGS
# ============================================================

PILL_X = 54
PILL_Y0 = 60
PILL_R = 28
PILL_PAD = 18

pill_centers = []

SIZE_CLICK_COOLDOWN = 250

last_size_click_ms = 0

smooth_size_factor = 1.0

SMOOTH_ALPHA = 0.08

_prev_pts = None

SMOOTH_LANDMARK_ALPHA = 0.22


# ============================================================
# HOVER SETTINGS
# ============================================================

HOVER_RADIUS_PX = 42

HOVER_DWELL_MS = 550

last_hover_idx = None

hover_start_ms = 0


# ============================================================
# NAVIGATION BUTTONS
# ============================================================

button_rects = {}

BTN_HOVER_DWELL_MS = 600

last_btn_hover_key = None

btn_hover_start_ms = 0


# ============================================================
# HELPERS
# ============================================================

def catalog_for(kind):

    if kind == "women":
        return CATALOG_WOMEN

    return CATALOG_MEN


def filter_and_sort_products(catalog, query="", sort_by=""):
    products = list(catalog)

    # 1. Search / filter
    if query:
        q = str(query).strip().lower()
        tokens = q.split()
        filtered = []
        for p in products:
            name = str(p.get("name", "")).lower()
            category = str(p.get("category", "")).lower()
            color = str(p.get("color", "")).lower()
            pid = str(p.get("id", ""))
            keywords = [str(k).lower() for k in p.get("searchKeywords", [])]
            searchable_text = f"{name} {category} {color} {pid} " + " ".join(keywords)

            # Match if full query appears or all words/tokens appear in searchable text
            if q in searchable_text or (tokens and all(tok in searchable_text for tok in tokens)):
                filtered.append(p)
        products = filtered

    # 2. Sorting
    sort_by = str(sort_by or "").strip().lower()

    if sort_by in ["price_asc", "price_low_high", "low_to_high"]:
        products.sort(key=lambda p: float(p.get("price") or 0.0))
    elif sort_by in ["price_desc", "price_high_low", "high_to_low"]:
        products.sort(key=lambda p: float(p.get("price") or 0.0), reverse=True)
    elif sort_by in ["name_asc", "name_a_z", "a_z"]:
        products.sort(key=lambda p: str(p.get("name") or "").lower())
    elif sort_by in ["name_desc", "name_z_a", "z_a"]:
        products.sort(key=lambda p: str(p.get("name") or "").lower(), reverse=True)
    elif sort_by == "id_asc":
        products.sort(key=lambda p: int(p.get("id") or 0))
    elif sort_by == "id_desc":
        products.sort(key=lambda p: int(p.get("id") or 0), reverse=True)
    # "default", "", None: keep original catalog order

    return products


def image_path_for(kind, filename):

    folder = "shirts" if kind == "men" else "women"

    return os.path.join(
        "static",
        folder,
        filename
    )


def load_png_with_alpha(path):

    img = cv2.imread(
        path,
        cv2.IMREAD_UNCHANGED
    )

    if img is None:
        raise FileNotFoundError(
            f"Garment image not found: {path}"
        )

    # Grayscale
    if len(img.shape) == 2:

        img = cv2.cvtColor(
            img,
            cv2.COLOR_GRAY2BGRA
        )

    # BGR
    elif img.shape[2] == 3:

        alpha = np.full(
            (img.shape[0], img.shape[1], 1),
            255,
            dtype=np.uint8
        )

        img = np.concatenate(
            [img, alpha],
            axis=2
        )

    return img


def crop_transparent(img):

    alpha = img[:, :, 3]

    coords = cv2.findNonZero(alpha)

    if coords is None:
        return img

    x, y, w, h = cv2.boundingRect(coords)

    return img[
        y:y + h,
        x:x + w
    ]


# ============================================================
# SIZE MULTIPLIERS
# ============================================================

def size_multiplier(idx):

    """
    Visual size multiplier for uploaded photos.

    XS = smaller
    M  = normal
    XXXL = larger
    """

    table = [
        0.84,   # XS
        0.92,   # S
        1.00,   # M
        1.08,   # L
        1.16,   # XL
        1.24,   # XXL
        1.32    # XXXL
    ]

    idx = max(
        0,
        min(
            idx,
            len(table) - 1
        )
    )

    return table[idx]


def women_size_multiplier(idx):

    table = [
        0.84,
        0.92,
        1.00,
        1.08,
        1.16,
        1.24,
        1.32
    ]

    idx = max(
        0,
        min(
            idx,
            len(table) - 1
        )
    )

    return table[idx]


# ============================================================
# LIVE CAMERA UI
# ============================================================

def draw_nav_buttons(frame):

    global button_rects

    H, W = frame.shape[:2]

    bw = int(0.16 * W)

    bh = int(0.08 * H)

    pad = int(0.02 * W)

    x_next = W - pad - bw

    y_next = H - pad - bh

    x_prev = x_next - pad - bw

    y_prev = y_next


    def _btn(
        x0,
        y0,
        w,
        h,
        label
    ):

        x1 = x0 + w

        y1 = y0 + h

        cv2.rectangle(
            frame,
            (x0, y0),
            (x1, y1),
            (45, 45, 45),
            -1
        )

        cv2.rectangle(
            frame,
            (x0, y0),
            (x1, y1),
            (255, 255, 255),
            2
        )

        (
            tw,
            th
        ), _ = cv2.getTextSize(
            label,
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            2
        )

        cx = x0 + w // 2 - tw // 2

        cy = y0 + h // 2 + th // 3

        cv2.putText(
            frame,
            label,
            (cx, cy),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (255, 255, 255),
            2
        )

        return (
            x0,
            y0,
            x1,
            y1
        )


    button_rects["prev"] = _btn(
        x_prev,
        y_prev,
        bw,
        bh,
        "Previous"
    )

    button_rects["next"] = _btn(
        x_next,
        y_next,
        bw,
        bh,
        "Next"
    )


def draw_size_pills(
    frame,
    active_idx
):

    centers = []

    for i, s in enumerate(SIZES):

        cy = (
            PILL_Y0
            + i * (
                2 * PILL_R
                + PILL_PAD
            )
        )

        centers.append(
            (
                PILL_X,
                cy
            )
        )

        if i == active_idx:

            fill = (
                50,
                205,
                50
            )

            border = (
                255,
                255,
                255
            )

        else:

            fill = (
                210,
                255,
                255
            )

            border = (
                210,
                210,
                210
            )

        cv2.circle(
            frame,
            (PILL_X, cy),
            PILL_R,
            fill,
            -1
        )

        cv2.circle(
            frame,
            (PILL_X, cy),
            PILL_R,
            border,
            2
        )

        cv2.putText(
            frame,
            s,
            (
                PILL_X - 18,
                cy + 6
            ),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (20, 40, 40),
            2
        )

    return centers


def on_mouse(
    event,
    x,
    y,
    flags,
    userdata
):

    global size_index

    global last_size_click_ms

    global smooth_size_factor

    global selected_index

    global shirt_rgba

    global _prev_pts


    if event != cv2.EVENT_LBUTTONDOWN:
        return


    # Previous / Next buttons

    for key, rect in button_rects.items():

        x0, y0, x1, y1 = rect

        if (
            x0 <= x <= x1
            and
            y0 <= y <= y1
        ):

            if key == "prev":

                selected_index = (
                    selected_index - 1
                ) % len(
                    userdata["CATALOG"]
                )

            else:

                selected_index = (
                    selected_index + 1
                ) % len(
                    userdata["CATALOG"]
                )


            product = userdata["CATALOG"][
                selected_index
            ]

            shirt_rgba = crop_transparent(
                load_png_with_alpha(
                    image_path_for(
                        userdata["kind"],
                        product["image"]
                    )
                )
            )

            _prev_pts = None

            return


    # Size pills

    now = int(
        time.time() * 1000
    )

    if (
        now - last_size_click_ms
    ) < SIZE_CLICK_COOLDOWN:

        return


    for i, (
        cx,
        cy
    ) in enumerate(pill_centers):

        if (
            (x - cx) ** 2
            +
            (y - cy) ** 2
            <= (PILL_R + 4) ** 2
        ):

            size_index = i

            smooth_size_factor = (
                size_multiplier(size_index)
            )

            last_size_click_ms = now

            break


def count_extended_fingers(
    hand_landmarks
):

    if (
        hand_landmarks is None
        or len(hand_landmarks) < 21
    ):

        return 0


    tips = [
        8,
        12,
        16,
        20
    ]

    pips = [
        6,
        10,
        14,
        18
    ]

    cnt = 0

    for t, p in zip(
        tips,
        pips
    ):

        if (
            hand_landmarks[t].y
            <
            hand_landmarks[p].y
        ):

            cnt += 1

    return cnt


def shoulder_metrics(
    lms,
    W,
    H
):

    L = mp_pose.PoseLandmark.LEFT_SHOULDER.value

    R = mp_pose.PoseLandmark.RIGHT_SHOULDER.value

    l = lms[L]

    r = lms[R]

    lx = int(l.x * W)

    ly = int(l.y * H)

    rx = int(r.x * W)

    ry = int(r.y * H)

    cx = (lx + rx) // 2

    cy = (ly + ry) // 2

    dist = float(
        np.hypot(
            rx - lx,
            ry - ly
        )
    )

    angle = np.arctan2(
        ry - ly,
        rx - lx
    )

    if angle > np.pi / 2:

        angle -= np.pi

    elif angle < -np.pi / 2:

        angle += np.pi

    return (
        (lx, ly),
        (rx, ry),
        (cx, cy),
        dist,
        angle
    )


def ema_smooth(points):

    global _prev_pts

    pts = np.array(
        points,
        dtype=np.float32
    )

    if (
        _prev_pts is None
        or
        _prev_pts.shape != pts.shape
    ):

        _prev_pts = pts.copy()

        return pts


    _prev_pts = (
        (1 - SMOOTH_LANDMARK_ALPHA)
        * _prev_pts
        +
        SMOOTH_LANDMARK_ALPHA
        * pts
    )

    return _prev_pts


# ============================================================
# OLD LIVE CAMERA AFFINE WARP
# ============================================================

def shirt_affine_warp_to_torso(
    canvas_bgr,
    shirt_rgba,
    L,
    R,
    C
):
    Hc, Wc = canvas_bgr.shape[:2]
    Hs, Ws = shirt_rgba.shape[:2]

    src_L = (
        0.23 * Ws,
        0.18 * Hs
    )

    src_R = (
        0.77 * Ws,
        0.18 * Hs
    )

    src_C = (
        0.50 * Ws,
        0.08 * Hs
    )

    src = np.float32([
        src_L,
        src_R,
        src_C
    ])

    dst = np.float32([
        L,
        R,
        C
    ])

    M = cv2.getAffineTransform(
        src,
        dst
    )

    warped = cv2.warpAffine(
        shirt_rgba,
        M,
        (Wc, Hc),
        flags=cv2.INTER_LINEAR,
        borderMode=cv2.BORDER_TRANSPARENT
    )

    if warped.shape[2] == 3:
        alpha = np.ones(
            (Hc, Wc, 1),
            dtype=np.float32
        )
        warped = np.concatenate(
            [
                warped,
                (alpha * 255).astype(np.uint8)
            ],
            axis=2
        )

    a = (
        warped[:, :, 3:4]
        .astype(np.float32)
        / 255.0
    )

    canvas_bgr[:] = (
        a * warped[:, :, :3]
        +
        (1 - a) * canvas_bgr
    ).astype(np.uint8)

    return canvas_bgr


# ============================================================
# HAND POSITION
# ============================================================

def screen_left_right_centroids(
    hands_res,
    W,
    H
):

    if not (
        hands_res
        and
        hands_res.multi_hand_landmarks
    ):

        return None, None


    cents = []


    for lm in hands_res.multi_hand_landmarks:

        xs = [
            p.x
            for p in lm.landmark
        ]

        ys = [
            p.y
            for p in lm.landmark
        ]

        cents.append(
            (
                int(np.mean(xs) * W),
                int(np.mean(ys) * H)
            )
        )


    if not cents:

        return None, None


    cents.sort(
        key=lambda c: c[0]
    )


    left_xy = cents[0]

    right_xy = (
        cents[-1]
        if len(cents) >= 2
        else cents[0]
    )


    return (
        left_xy,
        right_xy
    )


# ============================================================
# LIVE CAMERA TRY-ON
# ============================================================

def tryon_loop(
    initial_pid: int
):

    global selected_index

    global size_index

    global smooth_size_factor

    global pill_centers

    global _prev_pts

    global last_hover_idx

    global hover_start_ms

    global button_rects

    global shirt_rgba

    global last_btn_hover_key

    global btn_hover_start_ms

    global active_catalog


    CATALOG = catalog_for(
        active_catalog
    )


    ids = [
        p["id"]
        for p in CATALOG
    ]


    if initial_pid in ids:

        selected_index = ids.index(
            initial_pid
        )

    else:

        selected_index = 0


    def load_current():

        p = CATALOG[
            selected_index
        ]

        return load_png_with_alpha(
            image_path_for(
                active_catalog,
                p["image"]
            )
        )


    shirt_rgba = crop_transparent(
        load_current()
    )


    smooth_size_factor = (
        size_multiplier(size_index)
    )


    _prev_pts = None

    last_hover_idx = None

    hover_start_ms = 0

    last_btn_hover_key = None

    btn_hover_start_ms = 0


    CAM_W = 1280

    CAM_H = 720


    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)


    if not cap.isOpened():

        print(
            "ERROR: Cannot open camera"
        )

        return


    cap.set(
        cv2.CAP_PROP_FRAME_WIDTH,
        CAM_W
    )

    cap.set(
        cv2.CAP_PROP_FRAME_HEIGHT,
        CAM_H
    )

    cap.set(
        cv2.CAP_PROP_FPS,
        30
    )


    WIN = "Virtual Fitting Room"


    cv2.namedWindow(
        WIN,
        cv2.WINDOW_NORMAL
    )

    cv2.resizeWindow(
        WIN,
        CAM_W,
        CAM_H
    )


    cv2.setMouseCallback(
        WIN,
        on_mouse,
        {
            "CATALOG": CATALOG,
            "kind": active_catalog
        }
    )


    try:

        while True:

            ok, frame = cap.read()

            if not ok:
                break


            if SELFIE_VIEW:

                frame = cv2.flip(
                    frame,
                    1
                )


            H, W = frame.shape[:2]


            rgb = cv2.cvtColor(
                frame,
                cv2.COLOR_BGR2RGB
            )


            pose_res = pose.process(
                rgb
            )

            hands_res = hands.process(
                rgb
            )


            lh_xy, rh_xy = (
                screen_left_right_centroids(
                    hands_res,
                    W,
                    H
                )
            )


            if pose_res.pose_landmarks:

                mp_draw.draw_landmarks(
                    frame,
                    pose_res.pose_landmarks,
                    mp_pose.POSE_CONNECTIONS,
                    landmark_drawing_spec=
                    mp_style.get_default_pose_landmarks_style()
                )


            # =================================================
            # LIVE OVERLAY
            # =================================================

            if pose_res.pose_landmarks:

                lms = (
                    pose_res.pose_landmarks.landmark
                )


                try:

                    (
                        (Lx, Ly),
                        (Rx, Ry),
                        (midx, midy),
                        dist,
                        _
                    ) = shoulder_metrics(
                        lms,
                        W,
                        H
                    )


                    mid = (
                        midx,
                        midy
                    )


                    nose = lms[
                        mp_pose.PoseLandmark.NOSE.value
                    ]


                    nose_px = (
                        int(nose.x * W),
                        int(nose.y * H)
                    )


                    v_up = np.array(
                        [
                            nose_px[0] - mid[0],
                            nose_px[1] - mid[1]
                        ],
                        dtype=np.float32
                    )


                    t = 0.45


                    min_off = -0.50 * dist

                    max_off = -0.15 * dist


                    C_guess = (
                        np.array(
                            mid,
                            dtype=np.float32
                        )
                        +
                        t * v_up
                    )


                    dy = (
                        C_guess[1]
                        -
                        mid[1]
                    )


                    dy = np.clip(
                        dy,
                        min_off,
                        max_off
                    )


                    C = (
                        int(mid[0]),
                        int(mid[1] + dy)
                    )


                    L = (
                        Lx,
                        Ly
                    )

                    R = (
                        Rx,
                        Ry
                    )


                    LRC = ema_smooth(
                        [
                            L,
                            R,
                            C
                        ]
                    )


                    Ls_px = (
                        float(LRC[0][0]),
                        float(LRC[0][1])
                    )


                    Rs_px = (
                        float(LRC[1][0]),
                        float(LRC[1][1])
                    )


                    Cs_px = (
                        float(LRC[2][0]),
                        float(LRC[2][1])
                    )


                    if active_catalog == "women":

                        target = women_size_multiplier(
                            size_index
                        )

                    else:

                        target = size_multiplier(
                            size_index
                        )


                    smooth_size_factor = (
                        (1 - SMOOTH_ALPHA)
                        * smooth_size_factor
                        +
                        SMOOTH_ALPHA
                        * target
                    )


                    vL = np.array(
                        [
                            Ls_px[0] - Cs_px[0],
                            Ls_px[1] - Cs_px[1]
                        ],
                        dtype=np.float32
                    )


                    vR = np.array(
                        [
                            Rs_px[0] - Cs_px[0],
                            Rs_px[1] - Cs_px[1]
                        ],
                        dtype=np.float32
                    )


                    Ls_px = (
                        Cs_px[0]
                        +
                        vL[0]
                        * smooth_size_factor,

                        Cs_px[1]
                        +
                        vL[1]
                        * smooth_size_factor
                    )


                    Rs_px = (
                        Cs_px[0]
                        +
                        vR[0]
                        * smooth_size_factor,

                        Cs_px[1]
                        +
                        vR[1]
                        * smooth_size_factor
                    )


                    frame = shirt_affine_warp_to_torso(
                        frame,
                        shirt_rgba,
                        Ls_px,
                        Rs_px,
                        Cs_px
                    )


                except Exception:

                    pass


            # Size pills

            pill_centers = draw_size_pills(
                frame,
                size_index
            )


            now_ms = int(
                time.time() * 1000
            )


            # LEFT HAND SIZE CONTROL

            if lh_xy:

                hx, hy = lh_xy

                nearest_idx = None

                nearest_d2 = 1e9


                for i, (
                    cx,
                    cy
                ) in enumerate(
                    pill_centers
                ):

                    d2 = (
                        hx - cx
                    ) ** 2 + (
                        hy - cy
                    ) ** 2


                    if d2 < nearest_d2:

                        nearest_d2 = d2

                        nearest_idx = i


                if (
                    nearest_idx is not None
                    and
                    nearest_d2
                    <= HOVER_RADIUS_PX ** 2
                ):

                    if (
                        last_hover_idx
                        != nearest_idx
                    ):

                        last_hover_idx = (
                            nearest_idx
                        )

                        hover_start_ms = (
                            now_ms
                        )

                    else:

                        if (
                            now_ms
                            -
                            hover_start_ms
                            >= HOVER_DWELL_MS
                        ):

                            if (
                                size_index
                                != nearest_idx
                            ):

                                size_index = (
                                    nearest_idx
                                )

                                smooth_size_factor = (
                                    size_multiplier(
                                        size_index
                                    )
                                )


                            hover_start_ms = (
                                now_ms
                            )


                    cx, cy = pill_centers[
                        nearest_idx
                    ]


                    cv2.circle(
                        frame,
                        (
                            cx,
                            cy
                        ),
                        PILL_R + 8,
                        (
                            40,
                            200,
                            255
                        ),
                        2
                    )

                else:

                    last_hover_idx = None

            else:

                last_hover_idx = None


            # Navigation

            draw_nav_buttons(
                frame
            )


            # RIGHT HAND NAVIGATION

            if (
                rh_xy
                and
                button_rects
            ):

                hx, hy = rh_xy

                hover_key = None


                for key, (
                    x0,
                    y0,
                    x1,
                    y1
                ) in button_rects.items():

                    if (
                        x0 <= hx <= x1
                        and
                        y0 <= hy <= y1
                    ):

                        hover_key = key

                        break


                if hover_key is not None:

                    if (
                        last_btn_hover_key
                        != hover_key
                    ):

                        last_btn_hover_key = (
                            hover_key
                        )

                        btn_hover_start_ms = (
                            now_ms
                        )

                    else:

                        if (
                            now_ms
                            -
                            btn_hover_start_ms
                            >= BTN_HOVER_DWELL_MS
                        ):

                            if hover_key == "prev":

                                selected_index = (
                                    selected_index - 1
                                ) % len(CATALOG)

                            else:

                                selected_index = (
                                    selected_index + 1
                                ) % len(CATALOG)


                            product = CATALOG[
                                selected_index
                            ]


                            shirt_rgba = crop_transparent(
                                load_png_with_alpha(
                                    image_path_for(
                                        active_catalog,
                                        product["image"]
                                    )
                                )
                            )


                            _prev_pts = None

                            btn_hover_start_ms = (
                                now_ms
                            )


                    (
                        x0,
                        y0,
                        x1,
                        y1
                    ) = button_rects[
                        hover_key
                    ]


                    cv2.rectangle(
                        frame,
                        (x0, y0),
                        (x1, y1),
                        (40, 200, 255),
                        3
                    )

                else:

                    last_btn_hover_key = None

            else:

                last_btn_hover_key = None


            top_info = f"Size: {SIZES[size_index]} | {CATALOG[selected_index]['name']} | Rs {int(CATALOG[selected_index]['price'])}"
            (tw, th), _ = cv2.getTextSize(top_info, cv2.FONT_HERSHEY_SIMPLEX, 0.7, 2)
            cv2.putText(frame, top_info, (W - tw - 20, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2)

            cv2.putText(
                frame,
                "Screen-left hand: sizes | Screen-right hand: Prev/Next",
                (
                    30,
                    H - 24
                ),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.52,
                (255, 255, 255),
                1
            )


            cv2.imshow(
                WIN,
                frame
            )


            key = cv2.waitKey(1) & 0xFF


            if key in (
                27,
                ord("q")
            ):

                break


            if key in (
                ord("]"),
                ord("n")
            ):

                selected_index = (
                    selected_index + 1
                ) % len(CATALOG)


                product = CATALOG[
                    selected_index
                ]


                shirt_rgba = crop_transparent(
                    load_png_with_alpha(
                        image_path_for(
                            active_catalog,
                            product["image"]
                        )
                    )
                )


                _prev_pts = None


            if key in (
                ord("["),
                ord("p")
            ):

                selected_index = (
                    selected_index - 1
                ) % len(CATALOG)


                product = CATALOG[
                    selected_index
                ]


                shirt_rgba = crop_transparent(
                    load_png_with_alpha(
                        image_path_for(
                            active_catalog,
                            product["image"]
                        )
                    )
                )


                _prev_pts = None


            if key in [
                ord(ch)
                for ch in "0123456"
            ]:

                size_index = int(
                    chr(key)
                )

                smooth_size_factor = (
                    size_multiplier(
                        size_index
                    )
                )


    finally:

        cap.release()

        cv2.destroyAllWindows()


# ============================================================
# UPLOAD HELPERS
# ============================================================

def allowed_file(fname):

    return (
        "."
        in fname
        and
        fname.rsplit(
            ".",
            1
        )[1].lower()
        in ALLOWED_EXTS
    )


# ============================================================
# NEW 4-POINT PERSPECTIVE OVERLAY (ENHANCED ACCURACY)
# ============================================================

# Calibration for sample test photos to optimize upper-body clothing overlay
SAMPLE_CALIBRATION = {
    "person1_male.jpg":   {"w_scale": 1.88, "y_top_shift": 0.165, "h_scale": 1.00},
    "person2_female.jpg": {"w_scale": 1.85, "y_top_shift": 0.170, "h_scale": 1.05},
    "person3_male.jpg":   {"w_scale": 1.82, "y_top_shift": 0.165, "h_scale": 1.00},
    "person4_female.jpg": {"w_scale": 1.95, "y_top_shift": 0.170, "h_scale": 1.05},
    "person5_female.jpg": {"w_scale": 1.88, "y_top_shift": 0.170, "h_scale": 1.05},
    "person6_female.jpg": {"w_scale": 1.85, "y_top_shift": 0.170, "h_scale": 1.05},
    "person7_male.jpg":   {"w_scale": 1.88, "y_top_shift": 0.165, "h_scale": 1.00},
}

SAMPLE_PERSONS = [
    {"filename": "person1_male.jpg", "gender": "men", "label": "Model 1 (Men)"},
    {"filename": "person2_female.jpg", "gender": "women", "label": "Model 2 (Women)"},
    {"filename": "person3_male.jpg", "gender": "men", "label": "Model 3 (Men)"},
    {"filename": "person4_female.jpg", "gender": "women", "label": "Model 4 (Women)"},
    {"filename": "person5_female.jpg", "gender": "women", "label": "Model 5 (Women)"},
    {"filename": "person6_female.jpg", "gender": "women", "label": "Model 6 (Women)"},
    {"filename": "person7_male.jpg", "gender": "men", "label": "Model 7 (Men)"},
]

def clean_garment_mask(rgba: np.ndarray) -> np.ndarray:
    """Removes disconnected background noise and artifacts from the alpha channel."""
    if rgba.shape[2] < 4:
        return rgba
    a = rgba[:, :, 3]
    binary = (a > 20).astype(np.uint8)
    num_labels, labels, stats, _ = cv2.connectedComponentsWithStats(binary)
    if num_labels <= 2:
        return rgba
    max_label = 1 + np.argmax(stats[1:, cv2.CC_STAT_AREA])
    cleaned_rgba = rgba.copy()
    cleaned_rgba[labels != max_label, 3] = 0
    return cleaned_rgba

def overlay_on_photo(
    bgr_img: np.ndarray,
    shirt_rgba: np.ndarray,
    size_index=2,
    kind="men",
    sample_key=None
) -> np.ndarray:
    """
    Overlays a clothing garment onto a person photograph using MediaPipe pose detection.
    Aligns shoulders, neck, and torso while preserving aspect ratio and rotation.
    """
    rgb = cv2.cvtColor(bgr_img, cv2.COLOR_BGR2RGB)
    pose_res = pose.process(rgb)
    if not pose_res.pose_landmarks:
        raise RuntimeError("Could not detect a person/pose in the photo. Please use a clear, front-facing image.")

    lms = pose_res.pose_landmarks.landmark
    H, W = bgr_img.shape[:2]

    ls = lms[mp_pose.PoseLandmark.LEFT_SHOULDER.value]
    rs = lms[mp_pose.PoseLandmark.RIGHT_SHOULDER.value]
    lh = lms[mp_pose.PoseLandmark.LEFT_HIP.value]
    rh = lms[mp_pose.PoseLandmark.RIGHT_HIP.value]

    rx, ry = rs.x * W, rs.y * H
    lx, ly = ls.x * W, ls.y * H
    hx, hy = (lh.x + rh.x) * 0.5 * W, (lh.y + rh.y) * 0.5 * H

    mid_sx, mid_sy = (rx + lx) * 0.5, (ry + ly) * 0.5
    s_dist = float(np.hypot(lx - rx, ly - ry))
    angle_deg = float(np.degrees(np.arctan2(ly - ry, lx - rx)))

    torso_len = max(hy - mid_sy, s_dist * 1.25)

    # Clean garment transparency mask and crop bounding box
    shirt_clean = clean_garment_mask(shirt_rgba)
    garment = crop_transparent(shirt_clean)
    gh, gw = garment.shape[:2]

    # Garment neckline analysis
    mid_strip = garment[:, int(gw * 0.45):int(gw * 0.55), 3]
    collar_ys = np.where(mid_strip > 25)[0]
    collar_y_frac = float(collar_ys[0] / gh) if len(collar_ys) > 0 else 0.08

    # Size selection multiplier
    if kind == "women":
        size_mult = women_size_multiplier(size_index)
    else:
        size_mult = size_multiplier(size_index)

    # Calibration parameters
    cfg = SAMPLE_CALIBRATION.get(sample_key, {"w_scale": 1.85, "y_top_shift": 0.165, "h_scale": 1.02})

    target_w = int(s_dist * cfg["w_scale"] * size_mult)
    target_h = int(target_w * (gh / gw) * cfg["h_scale"])

    # Ensure garment adequately covers the torso down towards waist
    min_h = int(torso_len * 1.10)
    if target_h < min_h:
        target_h = min_h
        target_w = int(target_h * (gw / gh))

    resized = cv2.resize(garment, (target_w, target_h), interpolation=cv2.INTER_AREA)

    # Match body rotation / tilt if shoulders are slightly angled
    if abs(angle_deg) > 0.5:
        M_rot = cv2.getRotationMatrix2D((target_w * 0.5, target_h * 0.15), -angle_deg, 1.0)
        resized = cv2.warpAffine(
            resized, M_rot, (target_w, target_h),
            borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0)
        )

    top_y = int(mid_sy - target_h * cfg["y_top_shift"])
    left_x = int(mid_sx - target_w * 0.5)

    x1, y1 = left_x, top_y
    x2, y2 = x1 + target_w, y1 + target_h

    cx1, cy1 = max(0, x1), max(0, y1)
    cx2, cy2 = min(W, x2), min(H, y2)
    gx1, gy1 = cx1 - x1, cy1 - y1
    gx2, gy2 = gx1 + (cx2 - cx1), gy1 + (cy2 - cy1)

    out = bgr_img.copy()
    if cx2 > cx1 and cy2 > cy1:
        crop_shirt = resized[gy1:gy2, gx1:gx2]
        alpha = crop_shirt[:, :, 3:4].astype(np.float32) / 255.0

        # Subtle alpha edge feathering for smooth contour blending
        alpha = cv2.GaussianBlur(alpha, (3, 3), 0)
        if len(alpha.shape) == 2:
            alpha = alpha[:, :, np.newaxis]

        bg = out[cy1:cy2, cx1:cx2].astype(np.float32)
        fg = crop_shirt[:, :, :3].astype(np.float32)
        out[cy1:cy2, cx1:cx2] = (alpha * fg + (1.0 - alpha) * bg).astype(np.uint8)

    return out



@app.route("/")
@login_required
def home():
    return render_template("index.html", active="home")

@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":

        name = request.form.get("name", "").strip()
        gender = request.form.get("gender", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not gender or not email or not password:
            flash("Please fill in all required fields.", "danger")
            return render_template("signup.html", active="signup")

        existing_user = User.query.filter(
            db.func.lower(User.email) == email
        ).first()
        if existing_user:
            flash("An account with this email already exists. Please sign in.", "danger")
            return render_template("signup.html", active="signup")

        try:
            user = User(
                name=name,
                gender=gender,
                email=email,
                password=generate_password_hash(password)
            )
            db.session.add(user)
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            flash(f"Could not create account: {e}", "danger")
            return render_template("signup.html", active="signup")

        flash("Account created successfully! Please sign in.", "success")
        return redirect(url_for("login", email=email))

    return render_template("signup.html", active="signup")


@app.route("/login", methods=["GET", "POST"])
def login():
    prefill_email = request.args.get("email", "").strip().lower()
    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not email or not password:
            flash("Please enter both email and password.", "danger")
            return render_template("login.html", active="login", prefill_email=email)

        user = User.query.filter(
            db.func.lower(User.email) == email
        ).first()

        if user is None:
            flash("No account found with this email address.", "danger")
            return render_template("login.html", active="login", prefill_email=email)

        if not check_password_hash(user.password, password):
            flash("Incorrect password. Please try again.", "danger")
            return render_template("login.html", active="login", prefill_email=email)

        login_user(user)
        return redirect(url_for("home"))

    return render_template("login.html", active="login", prefill_email=prefill_email)

@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("login"))

@app.route("/men")
def men():
    q = request.args.get("q", "").strip()
    sort_by = request.args.get("sort", "").strip()
    products = filter_and_sort_products(CATALOG_MEN, query=q, sort_by=sort_by)
    return render_template("men.html", products=products, active="men")

@app.route("/women")
def women():
    q = request.args.get("q", "").strip()
    sort_by = request.args.get("sort", "").strip()
    products = filter_and_sort_products(CATALOG_WOMEN, query=q, sort_by=sort_by)
    return render_template("women.html", products=products, active="women")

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


@app.route(
    "/upload",
    methods=["GET", "POST"]
)
def upload_page():

    kind = request.args.get("kind", "men")

    if kind not in ["men", "women"]:
        kind = "men"

    cat = catalog_for(kind)

    pid = request.args.get("pid", type=int)

    if pid is None:
        pid = cat[0]["id"]

    if request.method == "POST":

        kind = request.form.get("kind", "men")
        if kind not in ["men", "women"]:
            kind = "men"

        cat = catalog_for(kind)

        try:
            pid = int(request.form.get("pid", cat[0]["id"]))
        except (TypeError, ValueError):
            pid = cat[0]["id"]

        try:
            size_index = int(request.form.get("size", "2"))
        except (TypeError, ValueError):
            size_index = 2

        size_index = max(0, min(size_index, len(SIZES) - 1))
        selected_size = SIZES[size_index]

        sample_photo = request.form.get("sample_photo", "").strip()
        sample_key = None

        if sample_photo:
            # User selected one of the curated sample photos
            allowed_samples = [
                "person1_male.jpg", "person2_female.jpg", "person3_male.jpg", "person4_female.jpg",
                "person5_female.jpg", "person6_female.jpg", "person7_male.jpg"
            ]
            if sample_photo in allowed_samples:
                sample_path = os.path.join(app.root_path, "static", "samples", sample_photo)
                bgr = cv2.imread(sample_path)
                sample_key = sample_photo
            else:
                flash("Invalid sample photograph selected.")
                return redirect(request.url)
        else:
            # User uploaded a custom photograph
            file = request.files.get("photo")

            if not file or file.filename == "":
                flash("Please choose a photo or select one of the sample photographs.")
                return redirect(request.url)

            if not allowed_file(file.filename):
                flash("Allowed file types: PNG/JPG/JPEG")
                return redirect(request.url)

            os.makedirs(UPLOAD_DIR, exist_ok=True)
            fname = secure_filename(file.filename)
            raw_path = os.path.join(UPLOAD_DIR, f"raw_{int(time.time())}_{fname}")
            file.save(raw_path)

            bgr = cv2.imread(raw_path)

        if bgr is None:
            flash("Could not read the photograph.")
            return redirect(request.url)

        product = next((p for p in cat if p["id"] == pid), cat[0])
        garment_path = image_path_for(kind, product["image"])

        try:
            shirt_rgba = crop_transparent(load_png_with_alpha(garment_path))
        except Exception as e:
            flash(f"Could not load garment: {e}")
            return redirect(request.url)

        try:
            out = overlay_on_photo(
                bgr,
                shirt_rgba,
                size_index=size_index,
                kind=kind,
                sample_key=sample_key
            )
        except Exception as e:
            flash(str(e))
            return redirect(request.url)

        out_name = f"tryon_{int(time.time())}.png"
        out_path = os.path.join(UPLOAD_DIR, out_name)
        cv2.imwrite(out_path, out)

        return redirect(
            url_for(
                "upload_result",
                filename=out_name,
                kind=kind,
                pid=pid,
                size=selected_size
            )
        )

    return render_template(
        "upload.html",
        kind=kind,
        catalogs={
            "men": CATALOG_MEN,
            "women": CATALOG_WOMEN
        },
        pid=pid,
        sizes=SIZES,
        selected_size_index=2,
        active="upload",
        samples=SAMPLE_PERSONS
    )


# ============================================================
# UPLOAD RESULT
# ============================================================

@app.route("/upload/result/<filename>")
def upload_result(filename):

    kind = request.args.get("kind", "men")
    pid = request.args.get("pid", type=int)
    size = request.args.get("size", "M")

    cat = catalog_for(kind)
    product = next((p for p in cat if p["id"] == pid), cat[0] if cat else None)

    return render_template(
        "upload_result.html",
        image_url=url_for("static", filename=f"uploads/{filename}"),
        product=product,
        kind=kind,
        size=size,
        active="upload"
    )


# ============================================================
# ============================================================
# WISHLIST ROUTES
# ============================================================

@app.route("/wishlist")
@login_required
def wishlist_page():
    items = WishlistItem.query.filter_by(user_id=current_user.id).order_by(WishlistItem.created_at.desc()).all()
    return render_template("wishlist.html", wishlist_items=items, active="wishlist")


@app.route("/api/wishlist", methods=["POST"])
@login_required
def add_to_wishlist():
    try:
        data = request.get_json(silent=True) or request.form
        garment_id = int(data.get("garment_id"))
        category = str(data.get("category", "men")).strip().lower()

        cat = catalog_for(category)
        product = next((p for p in cat if p["id"] == garment_id), None)
        if not product:
            return jsonify({"success": False, "error": "Garment not found"}), 404

        existing = WishlistItem.query.filter_by(user_id=current_user.id, garment_id=product["id"], category=category).first()
        if existing:
            return jsonify({"success": True, "message": "Already in wishlist"})

        item = WishlistItem(
            user_id=current_user.id,
            garment_id=product["id"],
            garment_name=product["name"],
            garment_image=product["image"],
            category=category,
            price=product.get("price", 999.0)
        )
        db.session.add(item)
        db.session.commit()
        return jsonify({"success": True, "message": "Item added to wishlist"})
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "error": str(e)}), 400


@app.route("/api/wishlist/<int:item_id>", methods=["DELETE"])
@login_required
def remove_from_wishlist(item_id):
    try:
        item = WishlistItem.query.filter_by(id=item_id, user_id=current_user.id).first()
        if not item:
            return jsonify({"success": False, "error": "Item not found"}), 404
        db.session.delete(item)
        db.session.commit()
        return jsonify({"success": True})
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "error": str(e)}), 400


# ============================================================
# CART ROUTES & APIS
# ============================================================

@app.route("/cart")
@login_required
def cart_page():

    cart_items = CartItem.query.filter_by(user_id=current_user.id).order_by(CartItem.created_at.desc()).all()
    total_price = sum(item.price * item.quantity for item in cart_items)

    return render_template(
        "cart.html",
        cart_items=cart_items,
        total_price=total_price,
        active="cart"
    )


@app.route("/api/cart", methods=["POST"])
@login_required
def add_to_cart():

    try:
        data = request.get_json(silent=True) or request.form
        garment_id = int(data.get("garment_id"))
        selected_size = str(data.get("selected_size", "M")).strip()
        category = str(data.get("category", "men")).strip().lower()

        cat = catalog_for(category)
        product = next((p for p in cat if p["id"] == garment_id), None)
        if not product:
            return jsonify({"success": False, "error": "Garment not found"}), 404

        existing = CartItem.query.filter_by(
            user_id=current_user.id,
            garment_id=product["id"],
            category=category,
            selected_size=selected_size
        ).first()

        if existing:
            existing.quantity += 1
        else:
            cart_item = CartItem(
                user_id=current_user.id,
                garment_id=product["id"],
                garment_name=product["name"],
                garment_image=product["image"],
                selected_size=selected_size,
                category=category,
                price=product.get("price", 999.0),
                quantity=1
            )
            db.session.add(cart_item)

        # If adding from wishlist, we should ideally remove it, but let's handle that in frontend API calls if needed.
        
        db.session.commit()

        count = CartItem.query.filter_by(user_id=current_user.id).count()
        return jsonify({"success": True, "message": "Item added to cart", "cart_count": count})

    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "error": str(e)}), 400


@app.route("/api/cart/<int:item_id>", methods=["DELETE", "POST"])
@login_required
def remove_from_cart(item_id):

    try:
        item = CartItem.query.filter_by(id=item_id, user_id=current_user.id).first()
        if not item:
            return jsonify({"success": False, "error": "Item not found in your cart"}), 404

        db.session.delete(item)
        db.session.commit()

        count = CartItem.query.filter_by(user_id=current_user.id).count()
        return jsonify({"success": True, "message": "Item removed from cart", "cart_count": count})

    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "error": str(e)}), 400


@app.route("/api/cart/count")
def cart_count():

    if not current_user.is_authenticated:
        return jsonify({"count": 0})

    count = CartItem.query.filter_by(user_id=current_user.id).count()
    return jsonify({"count": count})

@app.route("/api/cart/<int:item_id>/quantity", methods=["POST"])
@login_required
def update_cart_quantity(item_id):
    try:
        data = request.get_json(silent=True)
        quantity = int(data.get("quantity", 1))
        if quantity < 1:
            quantity = 1
            
        item = CartItem.query.filter_by(id=item_id, user_id=current_user.id).first()
        if not item:
            return jsonify({"success": False, "error": "Item not found"}), 404
            
        item.quantity = quantity
        db.session.commit()
        return jsonify({"success": True})
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "error": str(e)}), 400


# ============================================================
# NOTIFICATIONS CONTEXT PROCESSOR
# ============================================================

@app.context_processor
def inject_notifications():
    if current_user.is_authenticated:
        unread_count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
        return dict(unread_notifications=unread_count)
    return dict(unread_notifications=0)


# ============================================================
# ORDER ROUTES & APIS
# ============================================================

@app.route("/api/orders", methods=["POST"])
@login_required
def place_order():
    try:
        data = request.json
        cart_item_ids = data.get('cart_item_ids')
        
        if not cart_item_ids and data.get('cart_item_id'):
            cart_item_ids = [data.get('cart_item_id')]

        if not cart_item_ids or not isinstance(cart_item_ids, list):
             return jsonify({"success": False, "error": "No items specified"}), 400

        c_items = CartItem.query.filter(CartItem.id.in_(cart_item_ids), CartItem.user_id == current_user.id).all()
        if not c_items:
            return jsonify({"success": False, "error": "Items not found in cart"}), 404

        subtotal = sum(c.price * c.quantity for c in c_items)
        delivery_charge = 50.0
        total_amount = subtotal + delivery_charge
        
        # Generate unique order ID: VTO-YYYYMMDD-ID
        import datetime
        now = datetime.datetime.utcnow() + datetime.timedelta(hours=5, minutes=30)
        date_str = now.strftime("%Y%m%d")
        unique_suffix = str(int(now.timestamp()))[-6:]
        order_identifier = f"VTO-{date_str}-{unique_suffix}"

        address = data.get('address', 'Dummy Address, India')
        phone = data.get('phone', '')

        new_order = Order(
            order_id=order_identifier,
            user_id=current_user.id,
            total_amount=total_amount,
            status="Order Placed",
            delivery_address=address,
            phone_number=phone,
            created_at=now
        )
        db.session.add(new_order)
        db.session.flush() # To get new_order.id

        item_names = []
        for c_item in c_items:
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
            item_names.append(c_item.garment_name)
            db.session.delete(c_item)

        import os
        
        twilio_account_sid = os.environ.get('TWILIO_ACCOUNT_SID')
        twilio_auth_token = os.environ.get('TWILIO_AUTH_TOKEN')
        twilio_from_number = os.environ.get('TWILIO_FROM_NUMBER')
        
        if twilio_account_sid and twilio_auth_token and twilio_from_number and phone:
            try:
                from twilio.rest import Client
                products_str = ", ".join(item_names)
                sms_body = f"SMARTFIT: Your order has been placed successfully. Products: {products_str} | Total: ₹{int(total_amount)} | Order ID: {order_identifier}. This is a simulated order. No payment has been charged."
                client = Client(twilio_account_sid, twilio_auth_token)
                target_phone = phone if phone.startswith('+') else f"+91{phone}"
                client.messages.create(
                    body=sms_body,
                    from_=twilio_from_number,
                    to=target_phone
                )
            except Exception as sms_err:
                print("SMS sending failed:", sms_err)

        notif = Notification(
            user_id=current_user.id,
            order_id=order_identifier,
            message=f"Your order #{order_identifier} has been placed successfully.",
            type="ORDER_PLACED",
            status="SIMULATED_SENT",
            phone_number=phone,
            created_at=now
        )
        db.session.add(notif)

        db.session.commit()

        return jsonify({"success": True, "order_id": order_identifier, "total": total_amount})

    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/orders/<string:order_id>/cancel", methods=["POST"])
@login_required
def cancel_order(order_id):
    order = Order.query.filter_by(order_id=order_id, user_id=current_user.id).first()
    if not order:
        return jsonify({"success": False, "error": "Order not found"}), 404
    
    if order.status == "Cancelled":
        return jsonify({"success": False, "error": "Order already cancelled"}), 400
        
    order.status = "Cancelled"
    
    # Create notification for cancellation
    notif = Notification(
        user_id=current_user.id,
        order_id=order.order_id,
        message=f"Your order #{order.order_id} has been cancelled successfully.",
        type="warning"
    )
    db.session.add(notif)
    db.session.commit()
    
    return jsonify({"success": True})


@app.route("/orders")
@login_required
def my_orders():
    orders = Order.query.filter_by(user_id=current_user.id).order_by(Order.created_at.desc()).all()
    return render_template("orders.html", orders=orders, active="orders")


@app.route("/orders/<string:order_id>")
@login_required
def order_details(order_id):
    order = Order.query.filter_by(order_id=order_id, user_id=current_user.id).first_or_404()
    return render_template("order_details.html", order=order, active="orders")


# ============================================================
# NOTIFICATIONS ROUTES
# ============================================================

@app.route("/notifications")
@login_required
def notifications():
    notifs = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.created_at.desc()).all()
    # Mark as read
    for n in notifs:
        if not n.is_read:
            n.is_read = True
    db.session.commit()
    return render_template("notifications.html", notifications=notifs, active="notifications")


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":

    os.makedirs(
        "static/shirts",
        exist_ok=True
    )

    os.makedirs(
        "static/women",
        exist_ok=True
    )

    os.makedirs(
        UPLOAD_DIR,
        exist_ok=True
    )


    with app.app_context():

        db.create_all()

        print(
            "Database location:",
            db_path
        )

        print(
            "Tables:",
            db.metadata.tables.keys()
        )


    app.run(
        host="127.0.0.1",
        port=5003,
        debug=True
    )






































# import os
# import time
# from collections import deque

# import cv2
# import numpy as np
# from flask import Flask, render_template, url_for, redirect, request, flash
# from flask_cors import CORS
# from werkzeug.utils import secure_filename
# from flask_sqlalchemy import SQLAlchemy
# from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
# from werkzeug.security import generate_password_hash, check_password_hash
# import mediapipe as mp

# # ================== Config ==================
# SELFIE_VIEW = True
# UPLOAD_DIR = os.path.join("static", "uploads")
# ALLOWED_EXTS = {"png", "jpg", "jpeg"}

# # ============== Flask ==============
# app = Flask(__name__)
# app.secret_key = "dev-secret"  # for flash messages
# CORS(app)

# #configuration of database
# # ================== Database Configuration ==================
# os.makedirs(app.instance_path, exist_ok=True)

# db_path = os.path.join(app.instance_path, "users.db")

# app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + db_path.replace("\\", "/")
# app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# db = SQLAlchemy(app)

# login_manager = LoginManager()
# login_manager.init_app(app)
# login_manager.login_view = "login"

# @app.route("/")
# @login_required
# def home():
#     return render_template("index.html", active="home")

# @app.route("/signup", methods=["GET", "POST"])
# def signup():
#     if request.method == "POST":

#         name = request.form.get("name")
#         gender = request.form.get("gender")
#         email = request.form.get("email")
#         password = request.form.get("password")

#         user = User(
#             name=name,
#             gender=gender,
#             email=email,
#             password=generate_password_hash(password)
#         )

#         db.session.add(user)
#         db.session.commit()

#         flash("Account created successfully")
#         return redirect(url_for("login"))

#     return render_template("signup.html", active="signup")


# @app.route("/login", methods=["GET", "POST"])
# def login():

#     if request.method == "POST":

#         email = request.form.get("email", "").strip()
#         password = request.form.get("password", "")

#         # Check whether email exists
#         user = User.query.filter_by(email=email).first()

#         # ❌ Email does not exist
#         if user is None:
#             flash(
#                 "Incorrect email. Please enter a registered email address.",
#                 "danger"
#             )
#             return render_template("login.html", active="login")

#         # ❌ Email exists, but password is wrong
#         if not check_password_hash(user.password, password):
#             flash(
#                 "Incorrect password. Please enter the correct password.",
#                 "danger"
#             )
#             return render_template("login.html", active="login")

#         # ✅ Email AND password are correct
#         login_user(user)

#         return redirect(url_for("home"))

#     return render_template("login.html", active="login")

# @app.route("/logout")
# @login_required
# def logout():
#     logout_user()
#     return redirect(url_for("login"))

# class User(UserMixin, db.Model):
#     id = db.Column(db.Integer, primary_key=True)
#     name = db.Column(db.String(100))
#     gender = db.Column(db.String(20))
#     email = db.Column(db.String(120), unique=True)
#     password = db.Column(db.String(200))

# @login_manager.user_loader
# def load_user(user_id):
#     return User.query.get(int(user_id))



# # Transparent, front-view PNGs in static/shirts/ and static/women/
# CATALOG_MEN = [
#     {"id": 1, "name": "Classic Navy Tee", "image": "shirt1.png"},
#     {"id": 2, "name": "Casual White Tee", "image": "shirt2.png"},
#     {"id": 3, "name": "Sky Blue Tee",     "image": "shirt3.png"},
#     {"id": 4, "name": "Classic Navy Tee", "image": "shirt4.png"},
#     {"id": 5, "name": "Casual White Tee", "image": "shirt5.png"},
#     {"id": 6, "name": "Sky Blue Tee",     "image": "shirt6.png"},
#     {"id": 7, "name": "Sky Blue Tee",     "image": "shirt7.png"},

# ]
# CATALOG_WOMEN = [
#     {"id": 101, "name": "Black Top", "image": "top1.png"},
#     {"id": 103, "name": "Orange Top", "image": "top3.png"},
#     {"id": 104, "name": "Top",  "image": "top4.png"},
#     {"id": 105, "name": "Blazzer",   "image": "top5.png"},
#     {"id": 106, "name": "Blazzer",   "image": "top6.png"},
#     {"id": 107, "name": "Blazzer",   "image": "top7.png"},
#     {"id": 108, "name": "Blazzer",   "image": "top8.png"},
#     {"id": 109, "name": "Blazzer",   "image": "top9.png"},
#     {"id": 111, "name": "Blazzer",   "image": "top11.png"},
#     {"id": 112, "name": "Blazzer",   "image": "top12.png"},
#     {"id": 113, "name": "Blazzer",   "image": "top13.png"},
    

# ]
# SIZES = ["XS", "S", "M", "L", "XL", "XXL", "XXXL"]

# # App state for live try-on
# size_index = 2          # default M
# selected_index = 0      # index within current catalog
# active_catalog = "men"  # "men" or "women"

# # ============== MediaPipe ==============
# mp_pose = mp.solutions.pose
# mp_hands = mp.solutions.hands
# mp_draw = mp.solutions.drawing_utils
# mp_style = mp.solutions.drawing_styles

# pose = mp_pose.Pose(min_detection_confidence=0.6,
#                     min_tracking_confidence=0.6,
#                     model_complexity=1)
# hands = mp_hands.Hands(max_num_hands=2,
#                        min_detection_confidence=0.5,
#                        min_tracking_confidence=0.5)

# # ============== Size pills + smoothing ==============
# PILL_X, PILL_Y0, PILL_R, PILL_PAD = 54, 60, 28, 18
# pill_centers = []
# SIZE_CLICK_COOLDOWN = 250
# last_size_click_ms = 0

# smooth_size_factor = 1.0
# SMOOTH_ALPHA = 0.05

# # Landmark smoothing for L/R/Collar anchors
# _prev_pts = None
# SMOOTH_LANDMARK_ALPHA = 0.22

# # ============== Hover selection timing ==============
# HOVER_RADIUS_PX = 42
# HOVER_DWELL_MS = 550
# last_hover_idx = None
# hover_start_ms = 0

# # ============== Nav buttons ==============
# button_rects = {}  # {"prev": (x0,y0,x1,y1), "next": (x0,y0,x1,y1)}
# BTN_HOVER_DWELL_MS = 600
# last_btn_hover_key = None
# btn_hover_start_ms = 0

# # ================== Helpers ==================
# def catalog_for(kind: str):
#     return CATALOG_MEN if kind == "men" else CATALOG_WOMEN

# def image_path_for(kind: str, filename: str):
#     folder = "shirts" if kind == "men" else "women"
#     return os.path.join("static", folder, filename)

# def load_png_with_alpha(path):
#     img = cv2.imread(path, cv2.IMREAD_UNCHANGED)
#     if img is None:
#         raise FileNotFoundError(path)
#     if img.shape[2] == 3:
#         alpha = np.full((img.shape[0], img.shape[1], 1), 255, dtype=np.uint8)
#         img = np.concatenate([img, alpha], axis=2)
#     return img

# def crop_transparent(img):
#     alpha = img[:, :, 3]
#     coords = cv2.findNonZero(alpha)
#     if coords is None:
#         return img
#     x, y, w, h = cv2.boundingRect(coords)
#     return img[y:y+h, x:x+w]

# def size_multiplier(idx):
#     # XS..XXXL (0..6) — tune if needed
#     table = [0.95, 1.05, 1.15, 1.22, 1.30, 1.38, 1.45]
#     return table[max(0, min(idx, len(table)-1))]

# def women_size_multiplier(idx):
#     # XS..XXXL (0..6) — tune if needed
#     table =[ 0.75, 0.85, 0.95, 1.02, 1.08, 1.15, 1.22]
#     return table[max(0, min(idx, len(table)-1))]



# def draw_nav_buttons(frame):
#     """Draw 'Previous' & 'Next' buttons and record rectangles for hit-test."""
#     global button_rects
#     H, W = frame.shape[:2]

#     # button sizes relative to frame
#     bw = int(0.16 * W)
#     bh = int(0.08 * H)
#     pad = int(0.02 * W)

#     # place them bottom right
#     x_next = W - pad - bw
#     y_next = H - pad - bh
#     x_prev = x_next - pad - bw
#     y_prev = y_next

#     def _btn(x0, y0, w, h, label):
#         x1, y1 = x0 + w, y0 + h
#         cv2.rectangle(frame, (x0, y0), (x1, y1), (45, 45, 45), -1)
#         cv2.rectangle(frame, (x0, y0), (x1, y1), (255, 255, 255), 2)
#         (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.8, 2)
#         cx = x0 + w // 2 - tw // 2
#         cy = y0 + h // 2 + th // 3
#         cv2.putText(frame, label, (cx, cy), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
#         return (x0, y0, x1, y1)

#     button_rects["prev"] = _btn(x_prev, y_prev, bw, bh, "Previous")
#     button_rects["next"] = _btn(x_next, y_next, bw, bh, "Next")

# def draw_size_pills(frame, active_idx):
#     """Draw vertical size pills on left side, return centers for hit-test."""
#     centers = []
#     for i, s in enumerate(SIZES):
#         cy = PILL_Y0 + i * (2 * PILL_R + PILL_PAD)
#         centers.append((PILL_X, cy))
#         fill  = (50, 205, 50) if i == active_idx else (210, 255, 255)
#         border = (255, 255, 255) if i == active_idx else (210, 210, 210)
#         cv2.circle(frame, (PILL_X, cy), PILL_R, fill, -1)
#         cv2.circle(frame, (PILL_X, cy), PILL_R, border, 2)
#         cv2.putText(frame, s, (PILL_X - 18, cy + 6),
#                     cv2.FONT_HERSHEY_SIMPLEX, 0.6, (20, 40, 40), 2)
#     return centers

# def on_mouse(event, x, y, flags, userdata):
#     """Mouse fallback: click on size pills OR on Previous/Next buttons."""
#     global size_index, last_size_click_ms, smooth_size_factor, selected_index, shirt_rgba, _prev_pts
#     if event != cv2.EVENT_LBUTTONDOWN:
#         return

#     # Buttons
#     for key, (x0, y0, x1, y1) in button_rects.items():
#         if x0 <= x <= x1 and y0 <= y <= y1:
#             if key == "prev":
#                 selected_index = (selected_index - 1) % len(userdata["CATALOG"])
#             elif key == "next":
#                 selected_index = (selected_index + 1) % len(userdata["CATALOG"])
#             product = userdata["CATALOG"][selected_index]
#             shirt_rgba = load_png_with_alpha(image_path_for(userdata["kind"], product["image"]))
#             _prev_pts = None
#             return

#     # Size pills
#     now = int(time.time() * 1000)
#     if (now - last_size_click_ms) < SIZE_CLICK_COOLDOWN:
#         return
#     for i, (cx, cy) in enumerate(pill_centers):
#         if (x - cx) ** 2 + (y - cy) ** 2 <= (PILL_R + 4) ** 2:
#             size_index = i
#             smooth_size_factor = size_multiplier(size_index)
#             last_size_click_ms = now
#             break

# def count_extended_fingers(hand_landmarks):
#     """Simple 4-finger counter (ignores thumb)."""
#     if hand_landmarks is None or len(hand_landmarks) < 21:
#         return 0
#     tips = [8, 12, 16, 20]
#     pips = [6, 10, 14, 18]
#     cnt = 0
#     for t, p in zip(tips, pips):
#         if hand_landmarks[t].y < hand_landmarks[p].y:
#             cnt += 1
#     return cnt

# def shoulder_metrics(lms, W, H):
#     """Return ((Lx,Ly),(Rx,Ry),(mid_x,mid_y), dist, angle)."""
#     L = mp_pose.PoseLandmark.LEFT_SHOULDER.value
#     R = mp_pose.PoseLandmark.RIGHT_SHOULDER.value
#     l = lms[L]; r = lms[R]
#     lx, ly = int(l.x * W), int(l.y * H)
#     rx, ry = int(r.x * W), int(r.y * H)
#     cx, cy = (lx + rx) // 2, (ly + ry) // 2
#     dist = float(np.hypot(rx - lx, ry - ly))
#     angle = np.arctan2(ry - ly, rx - lx)  # radians
#     if angle > np.pi/2: angle -= np.pi
#     elif angle < -np.pi/2: angle += np.pi
#     return (lx, ly), (rx, ry), (cx, cy), dist, angle

# def ema_smooth(points):
#     """EMA smoothing for a list of (x,y) pixel points."""
#     global _prev_pts
#     pts = np.array(points, dtype=np.float32)
#     if _prev_pts is None or _prev_pts.shape != pts.shape:
#         _prev_pts = pts.copy()
#         return pts
#     _prev_pts = (1 - SMOOTH_LANDMARK_ALPHA) * _prev_pts + SMOOTH_LANDMARK_ALPHA * pts
#     return _prev_pts

# def shirt_affine_warp_to_torso(canvas_bgr, shirt_rgba, L, R, C):
#     """
#     Affine-warp the shirt image to match three destination points:
#     L: left shoulder (x,y), R: right shoulder (x,y), C: collar center (x,y)
#     """
#     Hc, Wc = canvas_bgr.shape[:2]
#     Hs, Ws = shirt_rgba.shape[:2]

#     # Source reference points inside the PNG (fractions of W/H)
#     src_L = (0.23 * Ws, 0.18 * Hs)
#     src_R = (0.77 * Ws, 0.18 * Hs)
#     src_C = (0.50 * Ws, 0.08 * Hs)
#     src = np.float32([src_L, src_R, src_C])

#     dst = np.float32([L, R, C])

#     M = cv2.getAffineTransform(src, dst)
#     warped = cv2.warpAffine(
#         shirt_rgba, M, (Wc, Hc),
#         flags=cv2.INTER_LINEAR,
#         borderMode=cv2.BORDER_TRANSPARENT
#     )

#     if warped.shape[2] == 3:
#         alpha = np.ones((Hc, Wc, 1), dtype=np.float32)
#         warped = np.concatenate([warped, (alpha * 255).astype(np.uint8)], axis=2)
#     a = warped[:, :, 3:4].astype(np.float32) / 255.0
#     canvas_bgr[:] = (a * warped[:, :, :3] + (1 - a) * canvas_bgr).astype(np.uint8)
#     return canvas_bgr

# def screen_left_right_centroids(hands_res, W, H):
#     """
#     Returns (left_xy, right_xy) as screen-side centroids, ignoring handedness labels.
#     If only one hand is detected, both left_xy and right_xy will be that same hand.
#     """
#     if not (hands_res and hands_res.multi_hand_landmarks):
#         return None, None

#     cents = []
#     for lm in hands_res.multi_hand_landmarks:
#         xs = [p.x for p in lm.landmark]
#         ys = [p.y for p in lm.landmark]
#         cents.append((int(np.mean(xs) * W), int(np.mean(ys) * H)))

#     if not cents:
#         return None, None

#     cents.sort(key=lambda c: c[0])          # smaller x = screen-left
#     left_xy  = cents[0]
#     right_xy = cents[-1] if len(cents) >= 2 else cents[0]
#     return left_xy, right_xy

# # ================== Live Try-on Loop ==================
# def tryon_loop(initial_pid: int):
#     global selected_index, size_index, smooth_size_factor, pill_centers, _prev_pts
#     global last_hover_idx, hover_start_ms, button_rects, shirt_rgba
#     global last_btn_hover_key, btn_hover_start_ms, active_catalog

#     # pick the currently active catalog
#     CATALOG = catalog_for(active_catalog)
#     ids = [p["id"] for p in CATALOG]
#     if initial_pid in ids:
#         selected_index = ids.index(initial_pid)
#     else:
#         selected_index = 0

#     def load_current():
#         p = CATALOG[selected_index]
#         return load_png_with_alpha(image_path_for(active_catalog, p["image"]))
#     shirt_rgba = crop_transparent(load_current())

#     smooth_size_factor = size_multiplier(size_index)
#     _prev_pts = None  # reset EMA when starting
#     last_hover_idx = None
#     hover_start_ms = 0
#     last_btn_hover_key = None
#     btn_hover_start_ms = 0

#     # --- Camera & Window size ---
#     CAM_W, CAM_H = 1280, 720
#     cap = cv2.VideoCapture(0)
#     if not cap.isOpened():
#         print("ERROR: Cannot open camera")
#         return
#     cap.set(cv2.CAP_PROP_FRAME_WIDTH, CAM_W)
#     cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAM_H)
#     cap.set(cv2.CAP_PROP_FPS, 30)

#     WIN = "Virtual Fitting Room"
#     cv2.namedWindow(WIN, cv2.WINDOW_NORMAL)
#     cv2.resizeWindow(WIN, CAM_W, CAM_H)
#     cv2.setMouseCallback(WIN, on_mouse, {"CATALOG": CATALOG, "kind": active_catalog})

#     try:
#         while True:
#             ok, frame = cap.read()
#             if not ok:
#                 break

#             # selfie view
#             frame = cv2.flip(frame, 1)
#             H, W = frame.shape[:2]
#             rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

#             pose_res = pose.process(rgb)
#             hands_res = hands.process(rgb)
#             lh_xy, rh_xy = screen_left_right_centroids(hands_res, W, H)

#             # (optional) draw pose for debugging
#             if pose_res.pose_landmarks:
#                 mp_draw.draw_landmarks(
#                     frame, pose_res.pose_landmarks, mp_pose.POSE_CONNECTIONS,
#                     landmark_drawing_spec=mp_style.get_default_pose_landmarks_style()
#                 )

#             # === Affine overlay anchored to torso ===
#             if pose_res.pose_landmarks:
#                 lms = pose_res.pose_landmarks.landmark
#                 try:
#                     (Lx, Ly), (Rx, Ry), (midx, midy), dist, _ = shoulder_metrics(lms, W, H)
#                     mid = (midx, midy)

#                     # Collar using nose -> shoulder-mid direction (keeps it at the neck)
#                     nose = lms[mp_pose.PoseLandmark.NOSE.value]
#                     nose_px = (int(nose.x * W), int(nose.y * H))
#                     v_up = np.array([nose_px[0] - mid[0], nose_px[1] - mid[1]], dtype=np.float32)

#                     t = 0.45  # controls collar height
#                     min_off = -0.50 * dist
#                     max_off = -0.15 * dist
#                     C_guess = np.array(mid, dtype=np.float32) + t * v_up
#                     dy = C_guess[1] - mid[1]
#                     dy = np.clip(dy, min_off, max_off)
#                     C = (int(mid[0]), int(mid[1] + dy))

#                     L = (Lx, Ly)
#                     R = (Rx, Ry)

#                     # Smooth anchors
#                     LRC = ema_smooth([L, R, C])
#                     Ls_px = (float(LRC[0][0]), float(LRC[0][1]))
#                     Rs_px = (float(LRC[1][0]), float(LRC[1][1]))
#                     Cs_px = (float(LRC[2][0]), float(LRC[2][1]))

#                     # Apply size scaling around collar
#                     target = women_size_multiplier(size_index) if active_catalog == "women" else size_multiplier(size_index)
#                     # (removed duplicate 'global smooth_size_factor')
#                     smooth_size_factor = (1 - SMOOTH_ALPHA) * smooth_size_factor + SMOOTH_ALPHA * target

#                     vL = np.array([Ls_px[0] - Cs_px[0], Ls_px[1] - Cs_px[1]], dtype=np.float32)
#                     vR = np.array([Rs_px[0] - Cs_px[0], Rs_px[1] - Cs_px[1]], dtype=np.float32)
#                     Ls_px = (Cs_px[0] + vL[0] * smooth_size_factor, Cs_px[1] + vL[1] * smooth_size_factor)
#                     Rs_px = (Cs_px[0] + vR[0] * smooth_size_factor, Cs_px[1] + vR[1] * smooth_size_factor)

#                     # Warp & blend
#                     frame = shirt_affine_warp_to_torso(frame, shirt_rgba, Ls_px, Rs_px, Cs_px)

#                 except Exception:
#                     pass

#             # Draw size pills (updates centers for hit-testing)
#             pill_centers = draw_size_pills(frame, size_index)

#             now_ms = int(time.time() * 1000)
#             # --- LEFT hand hover-to-select SIZE (no click) ---
#             if lh_xy:
#                 hx, hy = lh_xy
#                 nearest_idx = None
#                 nearest_d2 = 1e9
#                 for i, (cx, cy) in enumerate(pill_centers):
#                     d2 = (hx - cx) ** 2 + (hy - cy) ** 2
#                     if d2 < nearest_d2:
#                         nearest_d2 = d2
#                         nearest_idx = i
#                 if nearest_idx is not None and nearest_d2 <= (HOVER_RADIUS_PX ** 2):
#                     if last_hover_idx != nearest_idx:
#                         last_hover_idx = nearest_idx
#                         hover_start_ms = now_ms
#                     else:
#                         if (now_ms - hover_start_ms) >= HOVER_DWELL_MS:
#                             if size_index != nearest_idx:
#                                 size_index = nearest_idx
#                                 smooth_size_factor = size_multiplier(size_index)
#                             hover_start_ms = now_ms
#                     # visual feedback ring
#                     cx, cy = pill_centers[nearest_idx]
#                     cv2.circle(frame, (cx, cy), PILL_R + 8, (40, 200, 255), 2)
#                 else:
#                     last_hover_idx = None
#             else:
#                 last_hover_idx = None

#             # Draw navigation buttons
#             draw_nav_buttons(frame)

#             # --- RIGHT hand hover-to-trigger PREV/NEXT ---
#             if rh_xy and button_rects:
#                 hx, hy = rh_xy
#                 hover_key = None
#                 for key, (x0, y0, x1, y1) in button_rects.items():
#                     if x0 <= hx <= x1 and y0 <= hy <= y1:
#                         hover_key = key
#                         break

#                 if hover_key is not None:
#                     if last_btn_hover_key != hover_key:
#                         last_btn_hover_key = hover_key
#                         btn_hover_start_ms = now_ms
#                     else:
#                         if (now_ms - btn_hover_start_ms) >= BTN_HOVER_DWELL_MS:
#                             if hover_key == "prev":
#                                 selected_index = (selected_index - 1) % len(CATALOG)
#                             else:
#                                 selected_index = (selected_index + 1) % len(CATALOG)
#                             product = CATALOG[selected_index]
#                             shirt_rgba = load_png_with_alpha(image_path_for(active_catalog, product["image"]))
#                             _prev_pts = None
#                             btn_hover_start_ms = now_ms
#                     # highlight hovered button
#                     (x0, y0, x1, y1) = button_rects[hover_key]
#                     cv2.rectangle(frame, (x0, y0), (x1, y1), (40, 200, 255), 3)
#                 else:
#                     last_btn_hover_key = None
#             else:
#                 last_btn_hover_key = None

#             cv2.putText(frame, "Screen-left hand: sizes • Screen-right hand: Prev/Next",
#                         (30, H - 24), cv2.FONT_HERSHEY_SIMPLEX, 0.52, (255, 255, 255), 1)

        
#             cv2.imshow(WIN, frame)
#             key = cv2.waitKey(1) & 0xFF
#             if key in (27, ord('q')):  # ESC or q
#                 break
#             if key == ord(']') or key == ord('n'):  # keyboard next
#                 selected_index = (selected_index + 1) % len(CATALOG)
#                 product = CATALOG[selected_index]
#                 shirt_rgba = load_png_with_alpha(image_path_for(active_catalog, product["image"]))
#                 _prev_pts = None
#             if key == ord('[') or key == ord('p'):  # keyboard prev
#                 selected_index = (selected_index - 1) % len(CATALOG)
#                 product = CATALOG[selected_index]
#                 shirt_rgba = load_png_with_alpha(image_path_for(active_catalog, product["image"]))
#                 _prev_pts = None
#             if key in [ord(ch) for ch in "0123456"]:  # 0..6 sizes
#                 size_index = int(chr(key))
#                 smooth_size_factor = size_multiplier(size_index)

#     finally:
#         cap.release()
#         cv2.destroyAllWindows()

# # ================== Photo Upload Try-on ==================
# def allowed_file(fname: str):
#     return "." in fname and fname.rsplit(".", 1)[1].lower() in ALLOWED_EXTS

# def overlay_on_photo(bgr_img: np.ndarray, shirt_rgba: np.ndarray) -> np.ndarray:
#     rgb = cv2.cvtColor(bgr_img, cv2.COLOR_BGR2RGB)
#     pose_res = pose.process(rgb)
#     if not pose_res.pose_landmarks:
#         raise RuntimeError("Could not detect a person/pose in the photo.")

#     lms = pose_res.pose_landmarks.landmark
#     H, W = bgr_img.shape[:2]
#     (Lx, Ly), (Rx, Ry), (midx, midy), dist, _ = shoulder_metrics(lms, W, H)
#     mid = (midx, midy)

#     nose = lms[mp_pose.PoseLandmark.NOSE.value]
#     nose_px = (int(nose.x * W), int(nose.y * H))
#     v_up = np.array([nose_px[0] - mid[0], nose_px[1] - mid[1]], dtype=np.float32)

#     t = 0.30
#     min_off = -0.50 * dist
#     max_off = -0.15 * dist
#     C_guess = np.array(mid, dtype=np.float32) + t * v_up
#     dy = C_guess[1] - mid[1]
#     dy = np.clip(dy, min_off, max_off)
#     C = (int(mid[0]), int(mid[1] + dy))

#     L = (Lx, Ly)
#     R = (Rx, Ry)
#     LRC = ema_smooth([L, R, C])
#     Ls_px = (float(LRC[0][0]), float(LRC[0][1]))
#     Rs_px = (float(LRC[1][0]), float(LRC[1][1]))
#     Cs_px = (float(LRC[2][0]), float(LRC[2][1]))

#     # M size by default for photos
#     target = 1.11
#     vL = np.array([Ls_px[0] - Cs_px[0], Ls_px[1] - Cs_px[1]], dtype=np.float32)
#     vR = np.array([Rs_px[0] - Cs_px[0], Rs_px[1] - Cs_px[1]], dtype=np.float32)
#     Ls_px = (Cs_px[0] + vL[0] * target, Cs_px[1] + vL[1] * target)
#     Rs_px = (Cs_px[0] + vR[0] * target, Cs_px[1] + vR[1] * target)

#     return shirt_affine_warp_to_torso(bgr_img, shirt_rgba, Ls_px, Rs_px, Cs_px)

# # ================== Routes ==================
# @app.route("/men")
# def men():
#     return render_template("men.html", products=CATALOG_MEN, active="men")

# @app.route("/women")
# def women():
#     return render_template("women.html", products=CATALOG_WOMEN, active="women")

# @app.route("/men/tryon/<int:pid>")
# def try_on_men(pid):
#     global active_catalog
#     active_catalog = "men"
#     tryon_loop(pid)
#     return redirect(url_for("men"))

# @app.route("/women/tryon/<int:pid>")
# def try_on_women(pid):
#     global active_catalog
#     active_catalog = "women"
#     tryon_loop(pid)
#     return redirect(url_for("women"))

# @app.route("/upload", methods=["GET", "POST"])
# def upload_page():
#     # Choose default catalog (men) and product id via querystring if provided
#     kind = request.args.get("kind", "men")
#     cat = catalog_for(kind)
#     pid = request.args.get("pid", type=int) or cat[0]["id"]

#     if request.method == "POST":
#         kind = request.form.get("kind", kind)
#         cat = catalog_for(kind)
#         pid = int(request.form.get("pid", pid))
#         file = request.files.get("photo")
#         if not file or file.filename == "":
#             flash("Please choose an image file.")
#             return redirect(request.url)
#         if not allowed_file(file.filename):
#             flash("Allowed file types: PNG/JPG/JPEG")
#             return redirect(request.url)

#         os.makedirs(UPLOAD_DIR, exist_ok=True)
#         fname = secure_filename(file.filename)
#         raw_path = os.path.join(UPLOAD_DIR, f"raw_{int(time.time())}_{fname}")
#         file.save(raw_path)

#         # Load person image and garment
#         bgr = cv2.imread(raw_path)
#         product = next((p for p in cat if p["id"] == pid), cat[0])
#         garment_path = image_path_for(kind, product["image"])
#         shirt_rgba = crop_transparent(load_png_with_alpha(garment_path))

#         try:
#             out = overlay_on_photo(bgr, shirt_rgba)
#         except Exception as e:
#             flash(str(e))
#             return redirect(request.url)

#         out_name = f"tryon_{int(time.time())}.png"
#         out_path = os.path.join(UPLOAD_DIR, out_name)
#         cv2.imwrite(out_path, out)
#         return redirect(url_for("upload_result", filename=out_name))
#     return render_template("upload.html",
#                            kind=kind,
#                            catalogs={"men": CATALOG_MEN, "women": CATALOG_WOMEN},
#                            pid=pid, active="upload")

# @app.route("/upload/result/<filename>")
# def upload_result(filename):
#     return render_template("upload_result.html",
#                            image_url=url_for('static', filename=f"uploads/{filename}"),
#                            active="upload")

# # ============== Main ==============
# if __name__ == "__main__":
#     os.makedirs("static/shirts", exist_ok=True)
#     os.makedirs("static/women", exist_ok=True)
#     os.makedirs(UPLOAD_DIR, exist_ok=True)

#     with app.app_context():
#         db.create_all()
#         print("Database location:", db_path)
#         print("Tables:", db.metadata.tables.keys())


#     app.run(host="127.0.0.1", port=5003, debug=True)

#     with app.app_context():
#         db.create_all()
#         print("Database location:", db_path)
#         print("Tables:", db.metadata.tables.keys())


#     app.run(host="127.0.0.1", port=5003, debug=True)

