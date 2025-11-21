from xm232_camera import XM232Camera
import cv2

cam = XM232Camera()
cap = cam.low_res_stream()

# Take a full-res photo immediately
frame = cam.get_high_res_frame()
cv2.imwrite("full_8MP_photo.jpg", frame)
print("8MP photo saved")

#Go to position
cam.move_continuous(pan=0.5, tilt=-0.2, duration = 0.5,zoom = 0.8) # look right-down
# Always returns to the exact same position – guaranteed
cam.go_home()

# Go to custom repeatable positions
#cam.look_at(pan_seconds_from_left=0.8, tilt_seconds_from_down=1.2)   # e.g. front door
#cam.look_at(pan_seconds_from_left=2.3, tilt_seconds_from_down=0.3)   # e.g. driveway
#cam.look_at(pan_seconds_from_left=1.18, tilt_seconds_from_down=0.95, zoom_level_0_to_1=0.4)

while True:
    ret, frame = cap.read()
    if not ret: break
    cv2.imshow("XM232 – 704×576 Real Sub-stream (q=quit, c=snapshot)", frame)

    k = cv2.waitKey(1) & 0xFF
    if k == ord('q'): break
    if k == ord('c'):
        snap = cam.instant_snapshot()
        cv2.imwrite("snapshot.jpg", snap)
        print("Snapshot saved!")

    # Arrow keys or WASD
    if k == ord('a'): cam.move_continuous(pan=-0.6, duration=0.3)
    if k == ord('d'): cam.move_continuous(pan= 0.6, duration=0.3)
    if k == ord('w'): cam.move_continuous(tilt= 0.6, duration=0.3)
    if k == ord('s'): cam.move_continuous(tilt=-0.6, duration=0.3)

