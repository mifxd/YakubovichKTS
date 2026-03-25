import os
from PIL import Image, ImageDraw, ImageFont

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))

def generate_certificate(name: str):
    template_path = os.path.join(CURRENT_DIR, "certificate.jpg")
    font_path = os.path.join(CURRENT_DIR, "fonts", "Montserrat-MediumItalic.ttf")

    if not os.path.exists(template_path):
        raise FileNotFoundError(f"Шаблон не найден по пути: {template_path}")

    img = Image.open(template_path).convert("RGB")
    draw = ImageDraw.Draw(img)

    font_size = 35
    try:
        font = ImageFont.truetype(font_path, font_size)
    except IOError:
        print(f"Шрифт {font_path} не найден. Использую стандартный.")
        font = ImageFont.load_default()

    text_x = (135 + 650) / 2
    text_y = 590
    text_color = (255, 255, 255)

    draw.text((text_x, text_y), name, font=font, fill=text_color, anchor="mm")
    return img


if __name__ == "__main__":
    name_to_print = "Name"
    certificate = generate_certificate(name_to_print)

    certificate.show()