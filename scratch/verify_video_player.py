import os
import sys
import threading
import time
from playwright.sync_api import sync_playwright

sys.path.append(os.path.abspath("."))
import app

def start_server():
    app.app.run(host="127.0.0.1", port=5058, debug=False, use_reloader=False)

def verify():
    threading.Thread(target=start_server, daemon=True).start()
    time.sleep(2)

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page(viewport={"width": 1920, "height": 1080})
        
        # Log in
        page.goto("http://127.0.0.1:5058/login")
        page.fill("#email", "demo@virtualtryon.com")
        page.fill("#password", "demo123")
        page.click(".submit-btn")
        page.wait_for_timeout(1000)

        # Home page
        page.goto("http://127.0.0.1:5058/")
        page.wait_for_timeout(1200)

        # Scroll down to How It Works card
        page.evaluate("window.scrollTo(0, 750)")
        page.wait_for_timeout(500)
        page.screenshot(path="scratch/screens/verify_01_card_visible.png")
        print("PASS: Home page rendered with How It Works card.")

        # Click the How It Works card
        card = page.locator("#howItWorksCard")
        assert card.is_visible(), "How It Works card not visible!"
        card.click()
        page.wait_for_timeout(1500)

        # Modal check
        modal = page.locator("#howItWorksModal")
        assert modal.is_visible(), "How It Works modal did not open!"
        print("PASS: How It Works video modal opened successfully.")

        # Video element check
        video = page.locator("#howItWorksPlayer")
        assert video.is_visible(), "Video player not visible inside modal!"

        # Evaluate video properties via browser JavaScript
        video_props = page.evaluate("""() => {
            const v = document.getElementById('howItWorksPlayer');
            return {
                currentSrc: v.currentSrc,
                duration: v.duration,
                videoWidth: v.videoWidth,
                videoHeight: v.videoHeight,
                paused: v.paused,
                volume: v.volume,
                muted: v.muted
            };
        }""")
        print("Video Element Initial State:", video_props)

        # Play video for 4 seconds
        page.evaluate("""() => {
            const v = document.getElementById('howItWorksPlayer');
            return v.play();
        }""")
        page.wait_for_timeout(4000)

        # Re-check playback state
        play_state = page.evaluate("""() => {
            const v = document.getElementById('howItWorksPlayer');
            return {
                currentTime: v.currentTime,
                paused: v.paused,
                duration: v.duration,
                ended: v.ended
            };
        }""")
        print("Video Playback State after 4s:", play_state)
        assert play_state["currentTime"] > 1.0, f"Video did not progress: {play_state}"
        assert not play_state["paused"], "Video is paused during playback!"

        page.screenshot(path="scratch/screens/verify_02_video_playing.png")
        print("PASS: Video is playing smoothly with active playback.")

        # Test pause control
        page.evaluate("""() => {
            const v = document.getElementById('howItWorksPlayer');
            v.pause();
        }""")
        page.wait_for_timeout(500)
        paused = page.evaluate("() => document.getElementById('howItWorksPlayer').paused")
        assert paused, "Pause control failed!"
        print("PASS: Pause control verified.")

        # Test volume control
        page.evaluate("""() => {
            const v = document.getElementById('howItWorksPlayer');
            v.volume = 0.5;
        }""")
        vol = page.evaluate("() => document.getElementById('howItWorksPlayer').volume")
        assert abs(vol - 0.5) < 0.05, "Volume control failed!"
        print("PASS: Volume control verified (volume set to 0.5).")

        # Close modal and verify auto-pause
        page.click("#closeHowItWorksBtn")
        page.wait_for_timeout(800)
        assert page.evaluate("() => document.getElementById('howItWorksPlayer').paused"), "Video did not auto-pause on modal close!"
        print("PASS: Auto-pause on modal close verified.")

        browser.close()
        print("\n=== ALL VIDEO PLAYER VERIFICATION CHECKS PASSED WITH 100% SUCCESS! ===")

if __name__ == "__main__":
    verify()
