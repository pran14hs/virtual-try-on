import glob
import os
import cv2

folder = r"C:\Users\prana\.gemini\antigravity-ide\brain\7dcb90f5-8925-42aa-b234-c51459e35701\.user_uploaded"
files = sorted(glob.glob(os.path.join(folder, "*")))
for f in files:
    img = cv2.imread(f)
    print(f, img.shape if img is not None else "None")
