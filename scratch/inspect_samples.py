import os
import cv2

for p in ["person1_male.jpg", "person2_female.jpg", "person3_male.jpg", "person4_female.jpg"]:
    path = os.path.join("static", "samples", p)
    img = cv2.imread(path)
    print(p, img.shape if img is not None else "None")
