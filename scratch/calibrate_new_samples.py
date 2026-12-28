import os
import sys
import cv2

sys.path.append(os.path.abspath("."))
import app

def test_samples():
    cases = [
        ("person5_female.jpg", "women", "top11.png", "top11"),
        ("person5_female.jpg", "women", "top3.png", "top3"),
        ("person6_female.jpg", "women", "top11.png", "top11"),
        ("person6_female.jpg", "women", "top3.png", "top3"),
        ("person7_male.jpg", "men", "shirt1.png", "shirt1"),
        ("person7_male.jpg", "men", "shirt2.png", "shirt2"),
    ]

    os.makedirs("static/output", exist_ok=True)

    for p, kind, garment_file, g_name in cases:
        img_path = os.path.join("static", "samples", p)
        g_path = app.image_path_for(kind, garment_file)
        
        bgr = cv2.imread(img_path)
        shirt_rgba = app.crop_transparent(app.load_png_with_alpha(g_path))

        out = app.overlay_on_photo(bgr, shirt_rgba, size_index=2, kind=kind, sample_key=p)
        
        base_s = p.split(".")[0]
        out_fname = f"output_{base_s}_{g_name}.jpg"
        out_path = os.path.join("static", "output", out_fname)
        cv2.imwrite(out_path, out)
        print(f"Generated {out_path}")

if __name__ == "__main__":
    test_samples()
