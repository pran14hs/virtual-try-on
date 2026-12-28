import cv2
import os

src_p5 = r"C:\Users\prana\.gemini\antigravity-ide\brain\7dcb90f5-8925-42aa-b234-c51459e35701\.user_uploaded\media_1792935363536.jpg"
src_p6 = r"C:\Users\prana\.gemini\antigravity-ide\brain\7dcb90f5-8925-42aa-b234-c51459e35701\.user_uploaded\media_1792935421412.jpg"
src_p7 = r"C:\Users\prana\.gemini\antigravity-ide\brain\7dcb90f5-8925-42aa-b234-c51459e35701\.user_uploaded\media_1792935828742.png"

samples_dir = os.path.join("static", "samples")
os.makedirs(samples_dir, exist_ok=True)

targets = [
    (src_p5, "person5_female.jpg"),
    (src_p6, "person6_female.jpg"),
    (src_p7, "person7_male.jpg")
]

for src, name in targets:
    img = cv2.imread(src)
    dest = os.path.join(samples_dir, name)
    cv2.imwrite(dest, img, [cv2.IMWRITE_JPEG_QUALITY, 95])
    print(f"Copied {src} -> {dest} ({img.shape})")
