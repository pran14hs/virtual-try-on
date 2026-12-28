import sys
import os
sys.path.append(os.path.abspath("."))
import threading
import time
from playwright.sync_api import sync_playwright
import app

def start_server():
    app.app.run(host='127.0.0.1', port=5057, debug=False, use_reloader=False)

threading.Thread(target=start_server, daemon=True).start()
time.sleep(2)

with sync_playwright() as p:
    browser = p.chromium.launch(channel='chrome', headless=True)
    page = browser.new_page(viewport={'width': 1920, 'height': 1080})
    page.goto('http://127.0.0.1:5057/login')
    page.fill('#email', 'demo@virtualtryon.com')
    page.fill('#password', 'demo123')
    page.click('.submit-btn')
    page.wait_for_timeout(1200)
    page.goto('http://127.0.0.1:5057/orders/ORD-84920')
    page.wait_for_timeout(1200)
    page.screenshot(path='scratch/screens/17_order_details.png')
    browser.close()
    print('17_order_details.png captured successfully!')
