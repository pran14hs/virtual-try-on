import os
import sys
import subprocess
import imageio_ffmpeg
import numpy as np
import cv2

ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
print("Using ffmpeg:", ffmpeg_exe)

# Test raw video pipe
cmd = [
    ffmpeg_exe,
    "-y",
    "-f", "rawvideo",
    "-vcodec", "rawvideo",
    "-s", "1920x1080",
    "-pix_fmt", "bgr24",
    "-r", "30",
    "-i", "-",
    "-c:v", "libx264",
    "-preset", "veryfast",
    "-crf", "22",
    "-pix_fmt", "yuv420p",
    "scratch/pipeline_test.mp4"
]

proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
test_frame = np.zeros((1080, 1920, 3), dtype=np.uint8)
test_frame[:] = (40, 20, 15)
cv2.putText(test_frame, "PIPELINE TEST 1080P", (600, 540), cv2.FONT_HERSHEY_DUPLEX, 1.8, (255, 255, 255), 3)

for _ in range(60): # 2 seconds
    proc.stdin.write(test_frame.tobytes())

proc.stdin.close()
out, err = proc.communicate()
print("Return code:", proc.returncode)
print("Output file size:", os.path.getsize("scratch/pipeline_test.mp4") if os.path.exists("scratch/pipeline_test.mp4") else 0)
