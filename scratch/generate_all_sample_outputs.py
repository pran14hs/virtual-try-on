import os
import sys
import cv2

sys.path.append(os.path.abspath("."))
import app

def generate_all():
    print("=== GENERATING TRY-ON FOR ALL CLOTHES ON ALL SAMPLE MODELS ===")

    men_samples = ["person1_male.jpg", "person3_male.jpg", "person7_male.jpg"]
    women_samples = ["person2_female.jpg", "person4_female.jpg", "person5_female.jpg", "person6_female.jpg"]

    os.makedirs("static/output", exist_ok=True)
    total_generated = 0

    # Men Try-on
    for sample_name in men_samples:
        person_path = os.path.join("static", "samples", sample_name)
        bgr = cv2.imread(person_path)
        base_s = sample_name.split(".")[0]

        for p in app.CATALOG_MEN:
            garment_img = p["image"]
            garment_path = app.image_path_for("men", garment_img)
            base_g = garment_img.split(".")[0]
            out_fname = f"output_{base_s}_{base_g}.jpg"
            out_path = os.path.join("static", "output", out_fname)

            shirt_rgba = app.crop_transparent(app.load_png_with_alpha(garment_path))
            out = app.overlay_on_photo(bgr, shirt_rgba, size_index=2, kind="men", sample_key=sample_name)
            cv2.imwrite(out_path, out)
            total_generated += 1
            print(f"[{total_generated}] Generated: {out_fname}")

    # Women Try-on
    for sample_name in women_samples:
        person_path = os.path.join("static", "samples", sample_name)
        bgr = cv2.imread(person_path)
        base_s = sample_name.split(".")[0]

        for p in app.CATALOG_WOMEN:
            garment_img = p["image"]
            garment_path = app.image_path_for("women", garment_img)
            base_g = garment_img.split(".")[0]
            out_fname = f"output_{base_s}_{base_g}.jpg"
            out_path = os.path.join("static", "output", out_fname)

            shirt_rgba = app.crop_transparent(app.load_png_with_alpha(garment_path))
            out = app.overlay_on_photo(bgr, shirt_rgba, size_index=2, kind="women", sample_key=sample_name)
            cv2.imwrite(out_path, out)
            total_generated += 1
            print(f"[{total_generated}] Generated: {out_fname}")

    print(f"\nSuccessfully generated {total_generated} try-on outputs in static/output/!")

if __name__ == "__main__":
    generate_all()
