
import numpy as np
from PIL import Image, ImageDraw
from functools import lru_cache


# ---------------------------------
# GENERATE CIRCULAR NAIL POSITIONS
# ---------------------------------

def generate_nails(size, num_nails):

    center = (size - 1) / 2
    radius = center - 2

    angles = np.linspace(
        0,
        2 * np.pi,
        num_nails,
        endpoint=False
    )

    nails = []

    for angle in angles:

        x = int(center + radius * np.cos(angle))
        y = int(center + radius * np.sin(angle))

        nails.append((x, y))

    return nails


# ---------------------------------
# STRING ART ALGORITHM
# ---------------------------------

def generate_string_art(
    darkness,
    num_nails=180,
    num_threads=2000,
    thread_strength=20,
    progress_callback=None
):

    size = darkness.shape[0]

    nails = generate_nails(size, num_nails)

    remaining = darkness.copy()

    connections = []

    current_nail = 0

    minimum_gap = max(3, num_nails // 20)

    recent_nails = []

    @lru_cache(maxsize=20000)
    def line_pixels(a, b):

        x1, y1 = nails[a]
        x2, y2 = nails[b]

        length = max(
            abs(x2 - x1),
            abs(y2 - y1)
        ) + 1

        xs = np.rint(
            np.linspace(x1, x2, length)
        ).astype(np.int32)

        ys = np.rint(
            np.linspace(y1, y2, length)
        ).astype(np.int32)

        return xs, ys

    for step in range(num_threads):

        best_score = 0
        best_nail = None
        best_pixels = None

        for next_nail in range(num_nails):

            gap = abs(next_nail - current_nail)

            gap = min(gap, num_nails - gap)

            if gap < minimum_gap:
                continue

            if next_nail in recent_nails:
                continue

            a, b = sorted(
                (current_nail, next_nail)
            )

            xs, ys = line_pixels(a, b)

            values = remaining[ys, xs]

            # Prefer dark areas and penalize
            # areas that already have enough thread
            score = np.mean(values)

            if score > best_score:

                best_score = score
                best_nail = next_nail
                best_pixels = (xs, ys)

        if best_nail is None:
            break

        connections.append(
            (current_nail, best_nail)
        )

        xs, ys = best_pixels

        remaining[ys, xs] -= thread_strength

        remaining[ys, xs] = np.maximum(
            remaining[ys, xs],
            -255
        )

        recent_nails.append(current_nail)

        if len(recent_nails) > 8:
            recent_nails.pop(0)

        current_nail = best_nail

        if progress_callback and step % 20 == 0:

            progress_callback(
                (step + 1) / num_threads
            )

    if progress_callback:
        progress_callback(1.0)

    return nails, connections


# ---------------------------------
# DRAW FINAL STRING ART IMAGE
# ---------------------------------

def render_string_art(
    nails,
    connections,
    source_size=400,
    output_size=1200,
    opacity=35
):

    canvas = Image.new(
        "RGB",
        (output_size, output_size),
        "white"
    )

    draw = ImageDraw.Draw(canvas, "RGBA")

    scale = (output_size - 1) / (source_size - 1)

    for start, end in connections:

        x1, y1 = nails[start]
        x2, y2 = nails[end]

        draw.line(
            (
                x1 * scale,
                y1 * scale,
                x2 * scale,
                y2 * scale
            ),
            fill=(0, 0, 0, opacity),
            width=1
        )

    return canvas
