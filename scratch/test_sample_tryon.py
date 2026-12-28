import os
import sys
import cv2
import numpy as np

# Ensure root directory is in sys.path
sys.path.append(os.path.abspath("."))
import app

def run_tests():
    print("=== TESTING COMPREHENSIVE SUITE FOR ALL 7 SAMPLE PHOTOS ===")

    test_cases = [
        # Person 1 Male
        ("person1_male.jpg", "men", 1, "shirt1.png", "Classic Navy Shirt"),
        ("person1_male.jpg", "men", 2, "shirt2.png", "Forest Green Shirt"),

        # Person 2 Female
        ("person2_female.jpg", "women", 111, "top11.png", "Peach Denim Button Top"),
        ("person2_female.jpg", "women", 103, "top3.png", "Denim Blue Button Top"),

        # Person 3 Male
        ("person3_male.jpg", "men", 2, "shirt2.png", "Forest Green Shirt"),
        ("person3_male.jpg", "men", 1, "shirt1.png", "Classic Navy Shirt"),

        # Person 4 Female
        ("person4_female.jpg", "women", 103, "top3.png", "Denim Blue Button Top"),
        ("person4_female.jpg", "women", 111, "top11.png", "Peach Denim Button Top"),

        # Person 5 Female (New)
        ("person5_female.jpg", "women", 111, "top11.png", "Peach Denim Button Top"),
        ("person5_female.jpg", "women", 103, "top3.png", "Denim Blue Button Top"),

        # Person 6 Female (New)
        ("person6_female.jpg", "women", 111, "top11.png", "Peach Denim Button Top"),
        ("person6_female.jpg", "women", 103, "top3.png", "Denim Blue Button Top"),

        # Person 7 Male (New)
        ("person7_male.jpg", "men", 1, "shirt1.png", "Classic Navy Shirt"),
        ("person7_male.jpg", "men", 2, "shirt2.png", "Forest Green Shirt")
    ]

    os.makedirs("static/output", exist_ok=True)
    passed = 0

    for sample_name, kind, pid, garment_img, garment_name in test_cases:
        person_path = os.path.join("static", "samples", sample_name)
        garment_path = app.image_path_for(kind, garment_img)

        assert os.path.exists(person_path), f"Missing {person_path}"
        assert os.path.exists(garment_path), f"Missing {garment_path}"

        bgr = cv2.imread(person_path)
        shirt_rgba = app.crop_transparent(app.load_png_with_alpha(garment_path))

        out = app.overlay_on_photo(bgr, shirt_rgba, size_index=2, kind=kind, sample_key=sample_name)

        assert out is not None and out.shape == bgr.shape, "Output shape mismatch!"

        base_s = sample_name.split(".")[0]
        base_g = garment_img.split(".")[0]
        out_fname = f"output_{base_s}_{base_g}.jpg"
        out_path = os.path.join("static", "output", out_fname)
        cv2.imwrite(out_path, out)

        print(f"PASS: {sample_name} with {garment_name} -> {out_path}")
        passed += 1

    print(f"\nTotal tests executed: {len(test_cases)}, Passed: {passed}")

    # Also test the Flask test_client
    with app.app.test_client() as client:
        # Test GET upload page
        resp = client.get("/upload")
        assert resp.status_code == 200, f"Upload page GET failed: {resp.status_code}"
        assert b"Sample Photos for Virtual Try-On" in resp.data
        assert b"person1_male.jpg" in resp.data
        assert b"person2_female.jpg" in resp.data
        assert b"person3_male.jpg" in resp.data
        assert b"person4_female.jpg" in resp.data
        assert b"person5_female.jpg" in resp.data
        assert b"person6_female.jpg" in resp.data
        assert b"person7_male.jpg" in resp.data
        print("PASS: Flask GET /upload renders all 7 sample person thumbnails correctly.")

        # Test POST upload page with sample photo selection (men)
        resp_post = client.post("/upload", data={
            "kind": "men",
            "pid": 1,
            "size": "2",
            "sample_photo": "person7_male.jpg"
        }, follow_redirects=True)
        assert resp_post.status_code == 200, f"Upload page POST failed: {resp_post.status_code}"
        assert b"Virtual Try-On Result" in resp_post.data
        print("PASS: Flask POST /upload with new model person7_male.jpg successfully generated tryon result.")

        # Test POST upload page with sample photo selection (women)
        resp_post_w = client.post("/upload", data={
            "kind": "women",
            "pid": 103,
            "size": "2",
            "sample_photo": "person6_female.jpg"
        }, follow_redirects=True)
        assert resp_post_w.status_code == 200, f"Upload page POST failed: {resp_post_w.status_code}"
        assert b"Virtual Try-On Result" in resp_post_w.data
        print("PASS: Flask POST /upload with new model person6_female.jpg successfully generated tryon result.")

if __name__ == "__main__":
    run_tests()
