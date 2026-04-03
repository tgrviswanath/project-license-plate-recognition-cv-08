"""
Generate sample images for cv-08 License Plate Recognition.
Run: pip install Pillow && python generate_samples.py
Output: 5 images — cars with clearly drawn license plates.
"""
from PIL import Image, ImageDraw, ImageFont
import os

OUT = os.path.dirname(__file__)


def make_font(size):
    try:
        return ImageFont.truetype("arial.ttf", size)
    except Exception:
        return ImageFont.load_default()


def save(img, name):
    img.save(os.path.join(OUT, name))
    print(f"  created: {name}")


def draw_plate(d, x, y, w, h, text, bg=(255, 255, 200), fg=(20, 20, 20)):
    d.rectangle([x, y, x + w, y + h], fill=bg, outline=(100, 100, 100), width=2)
    d.rectangle([x + 3, y + 3, x + w - 3, y + h - 3], outline=(150, 150, 150), width=1)
    f = make_font(max(12, h - 10))
    d.text((x + 8, y + 4), text, fill=fg, font=f)


def car_with_plate(body_color, plate_text, label):
    img = Image.new("RGB", (600, 400), (180, 210, 240))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 300, 600, 400], fill=(80, 80, 80))
    # body
    d.rectangle([60, 200, 540, 320], fill=body_color)
    # roof
    d.polygon([(130, 200), (160, 120), (440, 120), (470, 200)], fill=body_color)
    # windows
    d.rectangle([170, 128, 290, 198], fill=(180, 220, 255, 200))
    d.rectangle([310, 128, 430, 198], fill=(180, 220, 255, 200))
    # wheels
    for wx in [140, 460]:
        d.ellipse([wx - 50, 285, wx + 50, 370], fill=(30, 30, 30))
        d.ellipse([wx - 30, 305, wx + 30, 350], fill=(150, 150, 150))
    # headlights
    d.ellipse([65, 220, 110, 260], fill=(255, 240, 180))
    d.ellipse([490, 220, 535, 260], fill=(255, 100, 100))
    # license plate
    draw_plate(d, 220, 290, 160, 40, plate_text)
    d.text((10, 10), label, fill=(40, 40, 40), font=make_font(14))
    return img


if __name__ == "__main__":
    print("Generating cv-08 samples...")
    save(car_with_plate((200, 50, 50), "AB12 CDE", "Red Car"), "sample_red_car.jpg")
    save(car_with_plate((50, 80, 200), "XY34 FGH", "Blue Car"), "sample_blue_car.jpg")
    save(car_with_plate((50, 160, 80), "MN56 JKL", "Green Car"), "sample_green_car.jpg")
    save(car_with_plate((60, 60, 60), "PQ78 RST", "Black Car"), "sample_black_car.jpg")
    save(car_with_plate((220, 200, 60), "UV90 WXY", "Yellow Car"), "sample_yellow_car.jpg")
    print("Done — 5 images in samples/")
