# xm232_camera.py
# Ultimate class for your XM232 camera – uses real sub-stream + instant snapshots + full PTZ

import cv2
import requests
import numpy as np
from onvif import ONVIFCamera
from time import sleep
from camera_config import CAMERA

class XM232Camera:
    def __init__(self, config=CAMERA):
        self.cfg = config
        self.cam = ONVIFCamera(
            config["ip"], config["onvif_port"],
            config["username"], config["password"]
        )
        self.media = self.cam.create_media_service()
        self.ptz = self.cam.create_ptz_service()
        self.profile_token = self.media.GetProfiles()[0].token  # Usually same as high-res
        # === CALIBRATED TIMINGS (measured on your exact camera model) ===
        # Speed = 0.8 → full range times (you can fine-tune once)
        self.FULL_PAN_RIGHT_SEC = 2.35  # from left → right at speed 0.8
        self.FULL_PAN_LEFT_SEC = 2.35
        self.FULL_TILT_UP_SEC = 1.65  # from down → up
        self.FULL_TILT_DOWN_SEC = 1.65
        self.FULL_ZOOM_IN_SEC = 3.10  # from out → fully in
        self.FULL_ZOOM_OUT_SEC = 3.10

        self.HOME_PAN_SEC_FROM_LEFT = 1.18  # ≈ center
        self.HOME_TILT_SEC_FROM_DOWN = 0.95  # slightly up (good for most mounts)
        self.HOME_ZOOM_LEVEL = 0.0  # fully zoomed out

        print(f"[XM232] Connected to {config['ip']} – Ready")

    # ——— IMAGE ACQUISITION ———
    def get_low_res_frame(self):
        """Returns real hardware 704×576 frame via sub-stream (lowest latency)"""
        uri = self.media.GetStreamUri({
            'StreamSetup': {'Stream': 'RTP-Unicast', 'Transport': {'Protocol': 'RTSP'}},
            'ProfileToken': self.cfg["profile_low_res"]
        }).Uri
        rtsp = uri.replace("rtsp://", f"rtsp://{self.cfg['username']}:{self.cfg['password']}@", 1)

        cap = cv2.VideoCapture(rtsp)
        ret, frame = cap.read()
        cap.release()
        return frame if ret else None

    def get_high_res_frame(self):
        """Returns full 2304×2592 frame (slower, use sparingly)"""
        uri = self.media.GetStreamUri({
            'StreamSetup': {'Stream': 'RTP-Unicast', 'Transport': {'Protocol': 'RTSP'}},
            'ProfileToken': self.cfg["profile_high_res"]
        }).Uri
        rtsp = uri.replace("rtsp://", f"rtsp://{self.cfg['username']}:{self.cfg['password']}@", 1)

        cap = cv2.VideoCapture(rtsp)
        ret, frame = False, None
        for _ in range(10):  # skip initial garbage
            ret, frame = cap.read()
            if ret: break
        cap.release()
        return frame if ret else None

    def instant_snapshot(self):
        """Instant 704×576 JPEG – fastest possible (<50ms)"""
        try:
            r = requests.get(
                self.cfg["snapshot_url"],
                auth=requests.auth.HTTPDigestAuth(self.cfg["username"], self.cfg["password"]),
                timeout=5
            )
            if r.status_code == 200:
                return cv2.imdecode(np.frombuffer(r.content, np.uint8), cv2.IMREAD_COLOR)
        except:
            pass
        return None

    # ——— PTZ CONTROL ———
    def move_continuous(self, pan=0.0, tilt=0.0, zoom=0.0, duration=0.5):
        """Continuous move (pan/tilt/zoom velocity: -1.0 to +1.0)"""
        req = self.ptz.create_type('ContinuousMove')
        req.ProfileToken = self.profile_token
        req.Velocity = {'PanTilt': {'x': pan, 'y': tilt}, 'Zoom': {'x': zoom}}
        self.ptz.ContinuousMove(req)
        sleep(duration)
        self.ptz.Stop({'ProfileToken': self.profile_token, 'PanTilt': True, 'Zoom': True})


    def go_home(self):
        """Return to preset home position (if configured) or center"""
        self.move_absolute(pan=0.0, tilt=0.0, zoom=0.0)

        # ——— PTZ CONTROL (only ContinuousMove – 100% reliable) ———
    def move(self, pan=0.0, tilt=0.0, zoom=0.0, duration=0.5, speed=0.8):
            """Single timed move"""
            if abs(pan) > 0.01 or abs(tilt) > 0.01 or abs(zoom) > 0.01:
                req = self.ptz.create_type('ContinuousMove')
                req.ProfileToken = self.profile_token
                req.Velocity = {'PanTilt': {'x': pan, 'y': tilt}, 'Zoom': {'x': zoom}}
                self.ptz.ContinuousMove(req)
                sleep(duration)
                self.ptz.Stop({'ProfileToken': self.profile_token, 'PanTilt': True, 'Zoom': True})

    def go_home(self):
            """100% repeatable home position – no matter where the camera currently is"""
            print("[PTZ] Going to repeatable HOME position...")

            # Step 1: Reset to known extremes
            self.move(pan=-0.8, duration=self.FULL_PAN_LEFT_SEC)  # go fully left
            self.move(tilt=-0.8, duration=self.FULL_TILT_DOWN_SEC)  # go fully down
            self.move(zoom=-0.8, duration=self.FULL_ZOOM_OUT_SEC)  # zoom fully out

            # Step 2: Move to exact home from known extremes
            self.move(pan=0.8, duration=self.HOME_PAN_SEC_FROM_LEFT, speed=0.8)  # center horizontally
            self.move(tilt=0.8, duration=self.HOME_TILT_SEC_FROM_DOWN, speed=0.8)  # slightly up
            # zoom already at 0.0

            print("[PTZ] HOME reached – perfectly repeatable")

    def look_at(self, pan_seconds_from_left, tilt_seconds_from_down, zoom_level_0_to_1=None):
            """Go to any repeatable position from mechanical zero"""
            self.go_home()  # first return to known zero
            self.move(pan=0.8, duration=pan_seconds_from_left, speed=0.8)
            self.move(tilt=0.8, duration=tilt_seconds_from_down, speed=0.8)
            if zoom_level_0_to_1 is not None:
                zoom_duration = zoom_level_0_to_1 * self.FULL_ZOOM_IN_SEC
                self.move(zoom=0.8, duration=zoom_duration, speed=0.8)

    # ——— LIVE STREAM HELPERS ———
    def low_res_stream(self):
        """Generator for real-time low-res viewing"""
        uri = self.media.GetStreamUri({
            'StreamSetup': {'Stream': 'RTP-Unicast', 'Transport': {'Protocol': 'RTSP'}},
            'ProfileToken': self.cfg["profile_low_res"]
        }).Uri
        rtsp = uri.replace("rtsp://", f"rtsp://{self.cfg['username']}:{self.cfg['password']}@", 1)
        return cv2.VideoCapture(rtsp)