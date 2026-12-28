import os
import sys

sys.path.append(os.path.abspath("."))
import app

def test_routes():
    print("--- Testing Flask Routes with Test Client ---")
    client = app.app.test_client()
    
    with app.app.app_context():
        # Create test user
        user = app.User.query.filter_by(email="clientuser@example.com").first()
        if not user:
            user = app.User(
                name="Client Test User",
                gender="men",
                email="clientuser@example.com",
                password=app.generate_password_hash("password123")
            )
            app.db.session.add(user)
            app.db.session.commit()

        # Simulate login
        with client.session_transaction() as sess:
            sess['_user_id'] = str(user.id)
            sess['_fresh'] = True

        # GET /men
        res = client.get('/men')
        print("GET /men status:", res.status_code)
        assert res.status_code == 200

        # GET /women
        res = client.get('/women')
        print("GET /women status:", res.status_code)
        assert res.status_code == 200

        # POST /api/cart
        res = client.post('/api/cart', json={
            "garment_id": 1,
            "selected_size": "M",
            "category": "men"
        })
        print("POST /api/cart status:", res.status_code, "data:", res.get_json())
        assert res.status_code == 200
        assert res.get_json()["success"] == True

        # GET /api/cart/count
        res = client.get('/api/cart/count')
        print("GET /api/cart/count status:", res.status_code, "data:", res.get_json())
        assert res.get_json()["count"] >= 1

        # GET /cart
        res = client.get('/cart')
        print("GET /cart status:", res.status_code)
        assert res.status_code == 200
        assert b"Classic Navy Tee" in res.data

        # DELETE item
        cart_items = app.CartItem.query.filter_by(user_id=user.id).all()
        if cart_items:
            item_id = cart_items[0].id
            res = client.delete(f'/api/cart/{item_id}')
            print(f"DELETE /api/cart/{item_id} status:", res.status_code, "data:", res.get_json())
            assert res.get_json()["success"] == True

    print("ALL FLASK ROUTE & CART INTEGRATION TESTS PASSED SUCCESSFULLY!")

if __name__ == "__main__":
    test_routes()
