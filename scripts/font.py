from PIL import Image, ImageDraw, ImageFont

font = ImageFont.truetype("DejaVuSansMono-Bold.ttf", 28)
print("static const unsigned int glyphs[][34]={")
for code in range(32, 127):
    image = Image.new("1", (18, 34))
    ImageDraw.Draw(image).text((0, 0), chr(code), font=font, fill=1)
    rows = [sum(image.getpixel((x, y)) << x for x in range(18)) for y in range(34)]
    print("{"+",".join(map(str, rows))+"},")
print("};")
