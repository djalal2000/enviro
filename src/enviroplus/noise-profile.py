import st7735
from PIL import Image, ImageDraw

from enviroplus.noise import Noise
import math
import time

print("""noise-profile.py - Get a simple noise profile.

This example grabs a basic 3-bin noise profile of low, medium and high frequency noise, plotting the noise characteristics as coloured bars.

Press Ctrl+C to exit!

""")

noise = Noise()

disp = st7735.ST7735(
    port=0,
    cs=1,
    dc="GPIO9",
    backlight="GPIO12",
    rotation=270,
    spi_speed_hz=10000000
)

disp.begin()

img = Image.new("RGB", (disp.width, disp.height), color=(0, 0, 0))
draw = ImageDraw.Draw(img)


db_values = []
start_time = time.time()

while True:
    low, mid, high, amp = noise.get_noise_profile()
    low *= 128
    mid *= 128
    high *= 128
    amp *= 64

    # Calculate dB SPL (Sound Pressure Level)
    if amp > 0:
        db = 20 * math.log10(amp)
    else:
        db = -float('inf')

    db_values.append(db)

    # Remove values older than 60 seconds
    current_time = time.time()
    if current_time - start_time >= 60:
        avg_db = sum(db_values) / len(db_values)
        print(f"Average dB SPL over last 60 seconds: {avg_db:.2f}")
        db_values = []
        start_time = current_time

    print(f"low: {low}, mid: {mid}, high: {high}, amp: {amp}, dB: {db:.2f}")

    img2 = img.copy()
    draw.rectangle((0, 0, disp.width, disp.height), (0, 0, 0))
    img.paste(img2, (1, 0))
    draw.line((0, 0, 0, amp), fill=(int(low), int(mid), int(high)))

    disp.display(img)
