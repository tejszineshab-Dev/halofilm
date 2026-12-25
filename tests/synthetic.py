"""Small synthetic chart used by deterministic core tests."""

import numpy as np


def synthetic_chart(height=72, width=128):
    image = np.zeros((height, width, 3), dtype=np.float32)
    ramp = np.linspace(0.002, 2.5, width, dtype=np.float32)
    image[:] = ramp[None, :, None]
    third = width // 3
    image[height // 3 : 2 * height // 3, :third] = [1.0, 0.01, 0.005]
    image[height // 3 : 2 * height // 3, third : 2 * third] = [0.02, 0.72, 0.04]
    image[height // 3 : 2 * height // 3, 2 * third :] = [0.01, 0.04, 1.1]
    image[height // 2, width // 2] = [12.0, 10.0, 8.0]
    image[height // 2 - 1 : height // 2 + 2, width // 2 - 1 : width // 2 + 2] = [5.0, 4.0, 3.0]
    image[height // 3 : height // 3 + 8, width // 3 : width // 3 + 12] = [0.76, 0.39, 0.25]
    return image
