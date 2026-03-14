from PIL import Image, ImageDraw, ImageFont

def generate_certificate(name: str, template_path: str = "certificate.jpg"):
    img = Image.open(template_path).convert("RGB")
    draw = ImageDraw.Draw(img)
    width, height = img.size

    font_path = "fonts/Montserrat-MediumItalic.ttf"
    font_size = 35

    try:
        font = ImageFont.truetype(font_path, font_size)
    except IOError:
        print(f"Файл {font_path} не найден. Использую стандартный.")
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