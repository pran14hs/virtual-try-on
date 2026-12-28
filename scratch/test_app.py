import os
import sys
import cv2
import numpy as np

# Add project root to sys.path
sys.path.append(os.path.abspath("."))

import app

def test_cart_functionality():
    print("--- Testing Cart APIs ---")
    with app.app.app_context():
        app.db.create_all()
        # Ensure test user
        user = app.User.query.filter_by(email="testuser@example.com").first()
        if not user:
            user = app.User(
                name="Test User",
                gender="men",
                email="testuser@example.com",
                password=app.generate_password_hash("password123")
            )
            app.db.session.add(user)
            app.db.session.commit()
        
        # Test adding item to cart
        cart_item = app.CartItem(
            user_id=user.id,
            garment_id=1,
            garment_name="Classic Navy Tee",
            garment_image="shirt1.png",
            selected_size="L",
            category="men",
            price=799.0
        )
        app.db.session.add(cart_item)
        app.db.session.commit()

        # Query user cart
        user_cart = app.CartItem.query.filter_by(user_id=user.id).all()
        print(f"User cart item count: {len(user_cart)}")
        assert len(user_cart) > 0, "Cart item was not saved!"
        print("Item in cart:", user_cart[-1].garment_name, "Size:", user_cart[-1].selected_size, "Price: INR", user_cart[-1].price)

        # Cleanup test cart item
        app.db.session.delete(user_cart[-1])
        app.db.session.commit()
        print("Cart API test passed!")

def test_perspective_tryon():
    print("--- Testing Perspective Overlay ---")
    # Create dummy person image (white canvas with dark silhouette or test image)
    dummy_person = np.ones((600, 600, 3), dtype=np.uint8) * 200
    
    # Load garment image
    garment_path = os.path.join("static", "shirts", "shirt1.png")
    if os.path.exists(garment_path):
        garment = app.load_png_with_alpha(garment_path)
        print("Garment loaded successfully, shape:", garment.shape)
    else:
        print("Garment image path not found:", garment_path)

if __name__ == "__main__":
    test_cart_functionality()
    test_perspective_tryon()
