import cv2
import numpy as np

for f in [
    r"C:\Users\prana\.gemini\antigravity-ide\brain\7dcb90f5-8925-42aa-b234-c51459e35701\.user_uploaded\media_1792935363536.jpg",
    r"C:\Users\prana\.gemini\antigravity-ide\brain\7dcb90f5-8925-42aa-b234-c51459e35701\.user_uploaded\media_1792935421412.jpg",
    r"C:\Users\prana\.gemini\antigravity-ide\brain\7dcb90f5-8925-42aa-b234-c51459e35701\.user_uploaded\media_1792935828742.png"
]:
    img = cv2.imread(f)
    # top-left corner color (background)
    bg = img[50, 50]
    # lower middle color (legs/pants)
    legs = img[700, 340]
    print(f, "Shape:", img.shape, "Corner BGR:", bg, "Legs BGR:", legs)
