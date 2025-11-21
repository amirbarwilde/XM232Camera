# camera_config.py
# Central configuration – change only this file if you move the camera

CAMERA = {
    "name": "XM232_PTZ",
    "ip": "192.168.1.179",
    "onvif_port": 8899,
    "rtsp_port": 554,
    "username": "dthr",
    "password": "yf3hxr",

    # These are fixed on your camera (confirmed by your web UI)
    "profile_high_res": "000",   # Main stream → 2304×2592 (or 6M)
    "profile_low_res":  "001",   # Sub stream → HD1 = 704×576 (real hardware low-res)

    # Hidden fast JPEG snapshot endpoint (instant 704×576)
    "snapshot_url": "http://192.168.1.179/webcapture.jpg?command=snap&channel=0"
}