# SPDX-FileCopyrightText: 2026 Kanti AI
# SPDX-License-Identifier: GPL-3.0-or-later
"""How far the mouth is open in each frame, from the loudness of the speech."""
import math

import numpy as np

QUIET = 0.025  # Below this loudness the mouth is shut.


def mouth_curve(pcm, sample_rate, fps, smoothing=0.35):
    """One value from 0 (shut) to 1 (open) for each frame, and a last 0."""
    x = np.frombuffer(pcm, dtype=np.int16).astype(np.float32) / 32768.0
    step = sample_rate / fps
    loud = [
        math.sqrt(float(np.mean(x[int(i * step):max(int(i * step) + 1, int((i + 1) * step))] ** 2)))
        for i in range(math.ceil(len(x) / step))
        if int(i * step) < len(x)
    ]
    peak = max(loud, default=0.0)
    out, last = [], 0.0
    for v in loud:
        target = min(1.0, ((v - QUIET) / (peak - QUIET)) ** 0.75 * 1.5) if peak > QUIET and v > QUIET else 0.0
        last = last * smoothing + target * (1.0 - smoothing)
        out.append(round(last, 4))
    return out + [0.0]
