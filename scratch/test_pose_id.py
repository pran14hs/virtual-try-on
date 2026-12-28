import cv2
import mediapipe as mp

mp_pose = mp.solutions.pose
pose = mp_pose.Pose(static_image_mode=True, min_detection_confidence=0.5)

files = [
    r"C:\Users\prana\.gemini\antigravity-ide\brain\7dcb90f5-8925-42aa-b234-c51459e35701\.user_uploaded\media_1792935363536.jpg",
    r"C:\Users\prana\.gemini\antigravity-ide\brain\7dcb90f5-8925-42aa-b234-c51459e35701\.user_uploaded\media_1792935421412.jpg",
    r"C:\Users\prana\.gemini\antigravity-ide\brain\7dcb90f5-8925-42aa-b234-c51459e35701\.user_uploaded\media_1792935828742.png"
]

for f in files:
    img = cv2.imread(f)
    rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    res = pose.process(rgb)
    if res.pose_landmarks:
        lms = res.pose_landmarks.landmark
        H, W = img.shape[:2]
        nose = lms[mp_pose.PoseLandmark.NOSE.value]
        ls = lms[mp_pose.PoseLandmark.LEFT_SHOULDER.value]
        rs = lms[mp_pose.PoseLandmark.RIGHT_SHOULDER.value]
        print(f"File: {f.split(chr(92))[-1]}")
        print(f"  Nose: ({int(nose.x*W)}, {int(nose.y*H)})")
        print(f"  Shoulder width: {abs(int(ls.x*W - rs.x*W))}")
        # Crop head to distinguish
        head = img[max(0, int(nose.y*H - 100)):int(nose.y*H + 100), max(0, int(nose.x*W - 75)):int(nose.x*W + 75)]
        out_name = f"scratch/{f.split(chr(92))[-1]}_head.jpg"
        cv2.imwrite(out_name, head)
