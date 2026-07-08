import os
import subprocess
from PIL import Image, UnidentifiedImageError

# The "brightness ladder": characters ordered from DARKEST to LIGHTEST.
# "@" looks heavy/dark on screen, " " (space) looks empty/light.
RAMP = "@%#*+=-:. "


def brightness_to_char(brightness):
    """Turn one brightness value (0-255) into one character from the ramp."""
    # 0 = darkest -> first char (@),  255 = brightest -> last char (space).
    # We scale 0..255 down to an index 0..len(RAMP)-1.
    index = brightness * (len(RAMP) - 1) // 255
    return RAMP[index]


def colorize(char, r, g, b):
    """Wrap a character in ANSI codes so the terminal prints it in this RGB color.
    \\033[38;2;R;G;Bm  = 'switch text color to this R,G,B'
    \\033[0m           = 'reset back to normal' (so the color doesn't leak)."""
    return f"\033[38;2;{r};{g};{b}m{char}\033[0m"


def load_image(path):
    """Open an image. If Pillow doesn't recognize the format (AVIF, HEIC, ...),
    ask macOS's built-in 'sips' tool to convert it to PNG first."""
    try:
        # The happy path: Pillow reads normal JPG/PNG/etc. directly.
        return Image.open(path)
    except UnidentifiedImageError:
        # Pillow gave up. Convert to a temporary PNG using macOS, then open that.
        print(f"'{path}' is an unusual format — converting it automatically...")
        temp_png = path + ".tmp.png"
        subprocess.run(
            ["sips", "-s", "format", "png", path, "--out", temp_png],
            check=True,          # raise an error if the conversion itself fails
            capture_output=True,  # hide sips' chatty output from our terminal
        )
        img = Image.open(temp_png)
        img.load()               # fully read the pixels into memory now...
        os.remove(temp_png)      # ...so we can safely delete the temp file
        return img


def image_to_ascii(path, new_width=80):
    # 1. Open the image file from disk (auto-converting odd formats).
    img = load_image(path)

    # 2. Figure out a new height that keeps the picture from looking stretched.
    #    Terminal characters are about twice as tall as they are wide,
    #    so we multiply by 0.5 to squash the height back to normal.
    width, height = img.size
    ratio = height / width
    new_height = int(new_width * ratio * 0.5)

    # 3. Shrink the image but KEEP the color this time ("RGB" mode).
    img = img.resize((new_width, new_height))
    img = img.convert("RGB")

    # 4. Walk every pixel. Each one is now a (red, green, blue) trio.
    #    We still use brightness to pick the CHARACTER, but we paint it
    #    in the pixel's real color.
    pixels = img.getdata()
    chars = []
    for (r, g, b) in pixels:
        brightness = (r + g + b) // 3          # average of R,G,B = how light it is
        char = brightness_to_char(brightness)  # pick the stamp by brightness
        chars.append(colorize(char, r, g, b))  # ...but paint it the real color

    # 5. Chop that long list of chars into rows of `new_width`.
    lines = []
    for i in range(0, len(chars), new_width):
        row = chars[i:i + new_width]
        lines.append("".join(row))

    return "\n".join(lines)


if __name__ == "__main__":
    # Ask the user which file to use, right here in the terminal.
    path = input("Which image would you like to use? ")

    # Ask how wide (= how much detail). Bigger number = more pixels acknowledged.
    width_text = input("How wide? More = more detail. Try 80-250 [default 100]: ")
    # input() always gives us TEXT. If they typed something, turn it into a
    # whole number with int(); if they just hit Enter, fall back to 100.
    width = int(width_text) if width_text.strip() else 100

    try:
        art = image_to_ascii(path, width)
        print(art)
    except FileNotFoundError:
        print(f"Hmm, I couldn't find a file called '{path}'. Check the name and try again.")
