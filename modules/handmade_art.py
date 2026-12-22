import numpy as np
import cv2

from PIL import Image, ImageDraw, ImageOps
from scipy.ndimage import gaussian_filter

from .string_art import generate_nails


# ---------------------------------
# HIGH RESOLUTION IMAGE PROCESSING
# ---------------------------------

def prepare_detailed_photo(uploaded_file, size=640):

    image = Image.open(uploaded_file)

    image = ImageOps.exif_transpose(image)

    image = image.convert("RGB")

    # Preserve body proportions
    image = ImageOps.contain(
        image,
        (int(size * 0.96), int(size * 0.96)),
        method=Image.Resampling.LANCZOS
    )

    board = Image.new(
        "RGB",
        (size, size),
        "black"
    )

    x = (size - image.width) // 2
    y = (size - image.height) // 2

    board.paste(image, (x, y))

    return board


# ---------------------------------
# FACE DETECTION
# ---------------------------------

def detect_faces(image):

    gray = np.asarray(
        image.convert("L")
    ).copy()

    gray = cv2.equalizeHist(gray)

    mask = np.zeros(
        gray.shape,
        dtype=np.float32
    )

    models = [
        "haarcascade_frontalface_default.xml",
        "haarcascade_profileface.xml"
    ]

    for model in models:

        detector = cv2.CascadeClassifier(
            cv2.data.haarcascades + model
        )

        if detector.empty():
            continue

        faces = detector.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(40, 40)
        )

        for x, y, w, h in faces:

            cv2.ellipse(
                mask,
                (
                    x + w // 2,
                    y + h // 2
                ),
                (
                    int(w * 0.62),
                    int(h * 0.72)
                ),
                0, 0, 360,
                1.0,
                -1
            )

    return gaussian_filter(
        mask,
        sigma=5
    )


# ---------------------------------
# ADVANCED STRING ART GENERATOR
# ---------------------------------

def generate_handmade_art(
    image,
    num_nails=120,
    num_threads=18000,
    thread_strength=20,
    progress_callback=None,
    detail=85,
    invert=False,
    seed=23
):

    rng = np.random.default_rng(seed)

    gray = np.asarray(
        image.convert("L"),
        dtype=np.uint8
    )

    size = gray.shape[0]

    center = (size - 1) / 2
    radius = center - 3

    yy, xx = np.ogrid[:size, :size]

    circular_mask = (
        (xx - center) ** 2 +
        (yy - center) ** 2
    ) <= radius ** 2

    # Face enhancement
    face_mask = detect_faces(image)

    # Local contrast enhancement
    clahe = cv2.createCLAHE(
        clipLimit=2.0,
        tileGridSize=(8, 8)
    )

    enhanced = clahe.apply(gray)

    original = gray.astype(np.float32) / 255

    enhanced = enhanced.astype(np.float32) / 255

    brightness = (
        original * 0.70 +
        enhanced * 0.30
    )

    if invert:
        brightness = 1 - brightness

    brightness = gaussian_filter(
        brightness,
        sigma=0.6
    )

    # Preserve darker facial features
    target = np.clip(
        brightness ** 1.35,
        0, 1
    )

    target[~circular_mask] = 0

    # Gradient-based contour detection
    gy, gx = np.gradient(
        gaussian_filter(
            brightness,
            sigma=0.9
        )
    )

    edges = np.hypot(gx, gy)

    edges = np.clip(
        edges * 7,
        0, 1
    )

    # Edge tangent direction
    tangent = (
        np.arctan2(gy, gx)
        + np.pi / 2
    )

    nails = generate_nails(
        size,
        num_nails
    )

    point_index = {
        tuple(point): i
        for i, point in enumerate(nails)
    }

    connections = []

    used_connections = set()

    # Reuse thread endpoints
    def register_point(x, y):

        # Small grid to form visible knots
        x = int(round(x / 2) * 2)
        y = int(round(y / 2) * 2)

        x = int(np.clip(x, 0, size - 1))
        y = int(np.clip(y, 0, size - 1))

        point = (x, y)

        if point not in point_index:

            point_index[point] = len(nails)

            nails.append(point)

        return point_index[point]

    # ---------------------------------
    # LOCAL THREAD GENERATION
    # ---------------------------------

    def create_layer(
        count,
        min_length,
        max_length,
        weights,
        follow_edges=False,
        layer_type="base"
    ):

        weights = np.asarray(
            weights,
            dtype=np.float64
        ).copy()

        weights[~circular_mask] = 0

        flat_weights = weights.ravel()

        total = flat_weights.sum()

        if total <= 0:
            return

        probability = flat_weights / total

        generated = 0
        attempts = 0

        max_attempts = max(
            15,
            int(count / 250) * 20
        )

        while (
            generated < count
            and attempts < max_attempts
        ):

            attempts += 1

            batch = min(
                1800,
                max(500, count - generated)
            )

            locations = rng.choice(
                size * size,
                size=batch,
                replace=True,
                p=probability
            )

            ys = locations // size
            xs = locations % size

            angles = rng.uniform(
                0,
                2 * np.pi,
                batch
            )

            if follow_edges:

                angles = (
                    tangent[ys, xs]
                    + rng.normal(
                        0,
                        0.22,
                        batch
                    )
                )

            lengths = rng.uniform(
                min_length,
                max_length,
                batch
            )

            # Shorter threads around faces
            local_face = face_mask[ys, xs]

            lengths *= (
                1 - local_face * 0.55
            )

            dx = np.cos(angles) * lengths / 2
            dy = np.sin(angles) * lengths / 2

            x1 = np.rint(xs - dx).astype(int)
            y1 = np.rint(ys - dy).astype(int)

            x2 = np.rint(xs + dx).astype(int)
            y2 = np.rint(ys + dy).astype(int)

            for i in range(batch):

                if generated >= count:
                    break

                ax = x1[i]
                ay = y1[i]

                bx = x2[i]
                by = y2[i]

                if not (
                    0 <= ax < size
                    and 0 <= ay < size
                    and 0 <= bx < size
                    and 0 <= by < size
                ):
                    continue

                if not (
                    circular_mask[ay, ax]
                    and circular_mask[by, bx]
                ):
                    continue

                distance = np.hypot(
                    bx - ax,
                    by - ay
                )

                if distance < 3:
                    continue

                # Check brightness along each thread
                sample_count = max(
                    8,
                    int(distance / 2)
                )

                sample_x = np.rint(
                    np.linspace(
                        ax, bx,
                        sample_count
                    )
                ).astype(int)

                sample_y = np.rint(
                    np.linspace(
                        ay, by,
                        sample_count
                    )
                ).astype(int)

                values = target[
                    sample_y,
                    sample_x
                ]

                mean_value = float(
                    values.mean()
                )

                if mean_value < 0.07:
                    continue

                # Prevent white strings crossing
                # darker features such as eyes.
                dark_limit = max(
                    0.025,
                    mean_value * 0.32
                )

                dark_ratio = np.mean(
                    values < dark_limit
                )

                if dark_ratio > 0.12:
                    continue

                if values.std() > 0.24:
                    continue

                a = register_point(ax, ay)
                b = register_point(bx, by)

                if a == b:
                    continue

                key = (
                    min(a, b),
                    max(a, b)
                )

                if key in used_connections:
                    continue

                used_connections.add(key)

                # Vary thread brightness by local tone
                intensity = np.clip(
                    mean_value * 0.78 + 0.17,
                    0.15,
                    1.0
                )

                if layer_type == "contour":

                    intensity *= 0.9

                intensity *= (
                    thread_strength / 20
                ) ** 0.25

                intensity = float(
                    np.clip(intensity, 0.1, 1)
                )

                connections.append(
                    (a, b, intensity)
                )

                generated += 1

            if progress_callback:

                progress_callback(
                    min(
                        0.99,
                        len(connections) / num_threads
                    )
                )

    # Scale thread lengths to source resolution
    scale = size / 640

    # Higher detail means shorter local threads
    detail_factor = np.interp(
        detail,
        [0, 100],
        [1.35, 0.65]
    )

    # ---------------------------------
    # LAYER 1: BODY AND GENERAL SHADING
    # ---------------------------------

    create_layer(
        count=int(num_threads * 0.50),

        min_length=20 * scale * detail_factor,

        max_length=85 * scale * detail_factor,

        weights=target ** 1.6,

        layer_type="base"
    )

    # ---------------------------------
    # LAYER 2: FACE, HAIR AND FINE DETAILS
    # ---------------------------------

    detail_weights = (
        target ** 1.2
        * (1 + edges * 2)
        * (1 + face_mask * 2.5)
    )

    create_layer(
        count=int(num_threads * 0.35),

        min_length=6 * scale,

        max_length=30 * scale * detail_factor,

        weights=detail_weights,

        layer_type="detail"
    )

    # ---------------------------------
    # LAYER 3: CONTOURS AND EDGES
    # ---------------------------------

    contour_weights = (
        edges
        * np.sqrt(target)
        * (1 + face_mask * 2)
    )

    create_layer(
        count=(
            num_threads
            - int(num_threads * 0.50)
            - int(num_threads * 0.35)
        ),

        min_length=4 * scale,

        max_length=23 * scale,

        weights=contour_weights,

        follow_edges=True,

        layer_type="contour"
    )

    if progress_callback:
        progress_callback(1.0)

    return nails, connections


# ---------------------------------
# REALISTIC HANDMADE THREAD RENDERER
# ---------------------------------

def render_handmade_art(
    nails,
    connections,
    num_border_nails=120,
    source_size=640,
    output_size=1600,
    opacity=85,
    thickness=1.0,
    interior_pins=True,
    seed=23
):

    rng = np.random.default_rng(seed)

    # Antialiasing for smoother threads
    supersample = 2

    side = output_size * supersample

    padding = side * 0.035

    scale = (
        side - padding * 2
    ) / (source_size - 1)

    coordinates = [
        (
            padding + x * scale,
            padding + y * scale
        )
        for x, y in nails
    ]

    # Deep black board
    canvas = Image.new(
        "RGB",
        (side, side),
        (8, 8, 8)
    )

    draw = ImageDraw.Draw(
        canvas,
        "RGBA"
    )

    thread_width = max(
        1,
        round(
            thickness * side / 1600
        )
    )

    # Circular thread frame
    for i in range(num_border_nails):

        draw.line(
            [
                coordinates[i],
                coordinates[
                    (i + 1) % num_border_nails
                ]
            ],
            fill=(220, 220, 220, 220),
            width=thread_width
        )

    connection_counts = np.zeros(
        len(nails),
        dtype=np.int32
    )

    # Draw darker threads first
    sorted_connections = sorted(
        connections,
        key=lambda item: item[2]
    )

    for a, b, strength in sorted_connections:

        connection_counts[a] += 1
        connection_counts[b] += 1

        alpha = int(
            np.clip(
                opacity * 2.55
                * strength
                * rng.uniform(0.85, 1.1),
                0, 255
            )
        )

        shade = int(
            rng.integers(
                225,
                256
            )
        )

        draw.line(
            [
                coordinates[a],
                coordinates[b]
            ],
            fill=(
                shade,
                shade,
                shade,
                alpha
            ),
            width=thread_width
        )

    # ---------------------------------
    # REALISTIC METALLIC NAIL HEADS
    # ---------------------------------

    def draw_nail(index, radius):

        x, y = coordinates[index]

        draw.ellipse(
            (
                x - radius + 2,
                y - radius + 2,
                x + radius + 2,
                y + radius + 2
            ),
            fill=(0, 0, 0, 180)
        )

        draw.ellipse(
            (
                x - radius,
                y - radius,
                x + radius,
                y + radius
            ),
            fill=(145, 145, 145, 255)
        )

        draw.ellipse(
            (
                x - radius * 0.7,
                y - radius * 0.8,
                x + radius * 0.7,
                y + radius * 0.6
            ),
            fill=(225, 225, 225, 255)
        )

        draw.ellipse(
            (
                x - radius * 0.55,
                y - radius * 0.55,
                x,
                y
            ),
            fill=(255, 255, 255, 255)
        )

    # Outer circle nails
    for i in range(num_border_nails):

        draw_nail(
            i,
            side / 260
        )

    # Only show highly connected interior knots.
    # Too many nails would hide the facial features.
    if interior_pins:

        candidates = [
            i
            for i in range(
                num_border_nails,
                len(nails)
            )
            if connection_counts[i] >= 4
        ]

        candidates.sort(
            key=lambda i: connection_counts[i],
            reverse=True
        )

        for i in candidates[:150]:

            draw_nail(
                i,
                side / 1100
            )

    canvas = canvas.resize(
        (output_size, output_size),
        Image.Resampling.LANCZOS
    )

    return canvas