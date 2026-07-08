import os
import subprocess
import tempfile
from PIL import Image, UnidentifiedImageError

# The "brightness ladder": characters ordered from DARKEST to LIGHTEST.
# "@" looks heavy/dark on screen, " " (space) looks empty/light.
RAMP = "@%#*+=-:. "

# Terminal characters are about twice as tall as they are wide, so we
# sample the vertical axis at half rate to keep squares looking square.
CHAR_ASPECT = 0.5


def brightness_to_char(brightness):
    """Turn one brightness value (0-255) into one character from the ramp."""
    # 0 = darkest -> first char (@),  255 = brightest -> last char (space).
    # We scale 0..255 down to an index 0..len(RAMP)-1.
    index = brightness * (len(RAMP) - 1) // 255
    return RAMP[index]


def perceived_brightness(r, g, b):
    """How bright a colour LOOKS to the eye, 0-255.
    A plain average would score pure green and pure blue the same, but green
    looks about five times brighter — so we use the standard ITU-R 601
    weights (the same ones Pillow's grayscale conversion uses)."""
    return (299 * r + 587 * g + 114 * b) // 1000


def load_image(path):
    """Open an image. If Pillow doesn't recognize the format (AVIF, HEIC, ...),
    ask macOS's built-in 'sips' tool to convert it to PNG first."""
    try:
        # The happy path: Pillow reads normal JPG/PNG/etc. directly.
        return Image.open(path)
    except UnidentifiedImageError:
        # Pillow gave up. Convert to a temporary PNG using macOS, then open that.
        print(f"'{path}' is an unusual format — converting it automatically...")
        # A real temp file (in the system temp folder) can never collide with
        # the user's own files and works even if the image's folder is read-only.
        fd, temp_png = tempfile.mkstemp(suffix=".png")
        os.close(fd)
        try:
            try:
                result = subprocess.run(
                    ["sips", "-s", "format", "png", path, "--out", temp_png],
                    capture_output=True,
                    text=True,
                )
            except FileNotFoundError:
                # subprocess raises this when the 'sips' BINARY is missing —
                # i.e. we're not on macOS. Don't confuse it with a missing image.
                raise SystemExit(
                    f"'{path}' needs macOS's 'sips' tool to convert it, and this "
                    "system doesn't have it. Convert the image to PNG or JPG first."
                )
            if result.returncode != 0:
                # Pass sips' own explanation along instead of hiding it.
                detail = result.stderr.strip() or "unknown error"
                raise SystemExit(f"Sorry, '{path}' couldn't be converted: {detail}")
            img = Image.open(temp_png)
            img.load()  # read all the pixels now, before the temp file vanishes
            return img
        finally:
            # runs on every path — success or failure — so no temp file leaks
            if os.path.exists(temp_png):
                os.remove(temp_png)


def image_to_ascii(path, new_width=100):
    # 1. Open the image file from disk (auto-converting odd formats).
    img = load_image(path)

    # 2. Make sure we have plain RGB pixels BEFORE resizing — Pillow silently
    #    uses blocky nearest-neighbour resampling on palette-mode images.
    img = img.convert("RGB")

    # 3. Figure out a new height that keeps the picture from looking stretched.
    #    max(1, ...) so an extremely wide panorama can't round down to 0 rows.
    width, height = img.size
    ratio = height / width
    new_height = max(1, int(new_width * ratio * CHAR_ASPECT))

    # 4. Shrink the image down to terminal size.
    img = img.resize((new_width, new_height))

    # 5. Walk the pixels row by row. Brightness picks the CHARACTER, and the
    #    pixel's real colour paints it — but we only emit a new ANSI colour
    #    code when the colour actually changes, and spaces stay plain (a
    #    space is invisible no matter what colour it is).
    pixels = list(img.getdata())
    lines = []
    for row_start in range(0, len(pixels), new_width):
        pieces = []
        last_color = None
        for (r, g, b) in pixels[row_start:row_start + new_width]:
            char = brightness_to_char(perceived_brightness(r, g, b))
            if char == " ":
                pieces.append(" ")
                continue
            if (r, g, b) != last_color:
                # \033[38;2;R;G;Bm = "switch text colour to this R,G,B"
                pieces.append(f"\033[38;2;{r};{g};{b}m")
                last_color = (r, g, b)
            pieces.append(char)
        # one reset per line, so the colour never leaks past the picture
        pieces.append("\033[0m")
        lines.append("".join(pieces))

    return "\n".join(lines)


if __name__ == "__main__":
    # Ask the user which file to use, right here in the terminal.
    path = input("Which image would you like to use? ").strip()

    # Ask how wide (= how much detail). Bigger number = more pixels acknowledged.
    width_text = input("How wide? More = more detail. Try 80-250 [default 100]: ").strip()
    # input() always gives us TEXT. Turn it into a whole number if we can;
    # anything unusable (words, zero, negatives) falls back to the default.
    try:
        width = int(width_text) if width_text else 100
    except ValueError:
        print(f"'{width_text}' isn't a number — using the default of 100.")
        width = 100
    if width < 1:
        print(f"{width} columns won't fit a picture — using the default of 100.")
        width = 100

    try:
        art = image_to_ascii(path, width)
        print(art)
    except FileNotFoundError:
        print(f"Hmm, I couldn't find a file called '{path}'. Check the name and try again.")
