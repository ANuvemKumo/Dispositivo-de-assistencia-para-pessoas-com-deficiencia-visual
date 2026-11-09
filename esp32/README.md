# ESP32-S3 / ESP32-CAM

Use Arduino IDE with the ESP32-S3 board profile that matches your camera carrier. The sketch in [exemplos/camera_post](exemplos/camera_post/camera_post.ino) has the GPIO map for Freenove ESP32-S3-WROOM with OV5640 and prints boot, camera, Wi-Fi, and HTTP diagnostics at 115200 baud. Configure Wi-Fi credentials and the server URL with the computer's LAN address. Camera GPIO maps vary by board; verify the manufacturer and pinout before flashing. Keep both devices on the same trusted network; the prototype uses HTTP.
