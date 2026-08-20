"""
oled_status.py -- shows a quick status message on the tiny I2C OLED display.

Run it once as a standalone test: venv/bin/python oled_status.py

How it works: the display doesn't understand text directly -- it only understands "turn
these individual pixels on or off." So the flow is: draw text onto a blank image in memory
using Pillow (the same image library used for photos), then hand that whole image to the
display driver, which pushes it to the screen pixel-by-pixel over I2C.
"""

import subprocess
import board
import busio
from adafruit_ssd1306 import SSD1306_I2C
from PIL import Image, ImageDraw

WIDTH = 128
HEIGHT = 64  # if the display only fills the top half or looks squished, change this to 32

i2c = busio.I2C(board.SCL, board.SDA)
oled = SSD1306_I2C(WIDTH, HEIGHT, i2c)

oled.fill(0)
oled.show()

image = Image.new("1", (WIDTH, HEIGHT))  # "1" = 1-bit color, on or off, all this display supports
draw = ImageDraw.Draw(image)


def get_ip():
    try:
        result = subprocess.run(["hostname", "-I"], capture_output=True, text=True, timeout=3)
        return result.stdout.strip().split()[0]
    except Exception:
        return "no IP"


draw.text((0, 0), "JARVIS", fill=255)
draw.text((0, 16), "ONLINE", fill=255)
draw.text((0, 40), get_ip(), fill=255)

oled.image(image)
oled.show()

print("Pushed to display. Should show JARVIS / ONLINE / an IP address.")
