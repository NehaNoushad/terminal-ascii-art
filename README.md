# terminal-ascii-art

An ASCII image generator that runs in the terminal, built with Python and Pillow — with macOS's built-in `sips` command handling unusual image formats (AVIF, HEIC, …) automatically.

Give it an image and it:

1. **Shrinks** the image to a chosen width (80–250 columns) so it fits the terminal
2. **Corrects the aspect ratio** by ×0.5 — terminal characters are about twice as tall as they are wide, so without this every circle comes out as an egg
3. **Measures each pixel's perceived brightness** (0–255, weighting green > red > blue the way the eye does)
4. **Maps 256 brightness levels down to 10 ASCII symbols** — `@` for the darkest, space for the lightest:

   ```
   @%#*+=-:. 
   ```

5. **Paints every symbol in the pixel's original colour** using ANSI escape codes (`\033[38;2;R;G;Bm`)

The result is the same picture, redrawn out of thousands of individually coloured characters.

## Usage

```
python3 ascii_art.py
```

The program asks two questions:

```
Which image would you like to use? your-image.jpg
How wide? More = more detail. Try 80-250 [default 100]: 250
```

Bigger widths give more detail — zoom your terminal out (⌘−) so the rows don't wrap.

## Requirements

- Python 3
- Pillow — `pip3 install Pillow`
- macOS (only for the automatic conversion of unusual formats via `sips`; regular JPG/PNG works anywhere)
