
import numpy as np
from PIL import Image, ImageOps, ImageEnhance


def process_image(uploaded_file, size=400):

    image = Image.open(uploaded_file)

    # Correct image orientation
    image = ImageOps.exif_transpose(image)

    # Convert to grayscale
    image = image.convert("L")

    # Crop and resize
    image = ImageOps.fit(
        image,
        (size, size),
        method=Image.Resampling.LANCZOS
    )

    # Improve contrast
    image = ImageOps.autocontrast(image)

    image = ImageEnhance.Contrast(image).enhance(1.2)

    # Convert image into numerical data
    image_array = np.asarray(
        image,
        dtype=np.float32
    )

    # Dark pixels need more threads
    darkness = 255 - image_array

    # Create circular mask
    y, x = np.ogrid[:size, :size]

    center = (size - 1) / 2
    radius = center - 2

    mask = (
        (x - center) ** 2 +
        (y - center) ** 2
    ) <= radius ** 2

    darkness[~mask] = 0

    return image, darkness
