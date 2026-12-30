"""Paint: splats, puddles and drips as distance fields, turned into soft masks and SVG paths."""
import math
import random

import numpy as np


def ball(x, y, cx, cy, r):
    return np.hypot(x - cx, y - cy) - r


def cone(x, y, ax, ay, ra, bx, by, rb):
    """A line from a to b whose thickness goes from ra to rb."""
    dx, dy = bx - ax, by - ay
    t = np.clip(((x - ax) * dx + (y - ay) * dy) / max(1e-6, dx * dx + dy * dy), 0, 1)
    return np.hypot(x - ax - dx * t, y - ay - dy * t) - (ra + (rb - ra) * t)


def blend(a, b, k):
    """Union with a rounded join, k wide."""
    f = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * f - k * f * (1 - f)


def splat(seed, w, h, x, y, arms=11, margin=3, core=0.62):
    """A paint splat that fills a w by h box."""
    rnd = random.Random(seed)
    cx, cy = w / 2, h / 2
    ry = h * core / 2
    rx = max(ry, w * core / 2)
    d = None
    for t in np.linspace(-1, 1, 7):  # the puddle in the middle
        c = ball(x, y, cx + t * (rx - ry), cy + rnd.uniform(-0.07, 0.07) * h, ry * rnd.uniform(0.9, 1.08))
        d = c if d is None else blend(d, c, 10)
    turn = rnd.uniform(0, 1)
    s = min(w, h) / 106
    for i in range(arms):
        a = (i + turn + rnd.uniform(-0.25, 0.25)) / arms * 2 * math.pi
        ux, uy = math.cos(a), math.sin(a)
        reach = min((w / 2 - margin) / max(1e-6, abs(ux)), (h / 2 - margin) / max(1e-6, abs(uy)))
        start = 0.5 / math.hypot(ux / rx, uy / ry)
        tip = rnd.uniform(2.6, 6.2) * s
        end = start + (reach - tip - start) * rnd.uniform(0.62, 1.0)
        ex, ey = cx + ux * end, cy + uy * end
        d = blend(d, cone(x, y, cx + ux * start, cy + uy * start, rnd.uniform(8, 13) * s, ex, ey, tip * 0.62), 9 * s)
        d = blend(d, ball(x, y, ex, ey, tip), 3 * s)
        if rnd.random() < 0.6:  # a drop that got away
            r = rnd.uniform(1.4, 3.0) * s
            k = min(end + tip + r + rnd.uniform(3, 9) * s, reach - r)
            b = a + rnd.uniform(-0.12, 0.12)
            d = np.minimum(d, ball(x, y, cx + math.cos(b) * k, cy + math.sin(b) * k, r))
    return d


def puddle(seed, w, h, x, y, r=11, wobble=1.6):
    """A rounded card with a slightly wobbly edge."""
    rnd = random.Random(seed)
    m = wobble + 0.8
    dx = np.abs(x - w / 2) - (w / 2 - m - r)
    dy = np.abs(y - h / 2) - (h / 2 - m - r)
    d = np.hypot(np.maximum(dx, 0), np.maximum(dy, 0)) + np.minimum(np.maximum(dx, dy), 0) - r
    a = np.arctan2(y - h / 2, x - w / 2)
    for k in (3, 5, 7):
        d = d + wobble / 2.2 * np.sin(k * a + rnd.uniform(0, 6.3)) * rnd.uniform(0.5, 1)
    return d


def drips(seed, w, h, x, y, solid, count):
    """Paint running down from the top edge: solid to the given height, drips below it."""
    rnd = random.Random(seed)
    d = y - solid - 0.8 * np.sin(x / 17.0 + rnd.uniform(0, 6)) - 0.6 * np.sin(x / 7.3)
    step = w / count
    for i in range(count):
        cx = step * (i + 0.5) + rnd.uniform(-0.3, 0.3) * step
        r = rnd.uniform(2.4, 4.2)
        bottom = rnd.uniform(solid + 2.0, h - r - 0.6)
        d = blend(d, cone(x, y, cx, solid - 4, r + 1.6, cx, bottom, r), 7)
    return d


def speckles(seed, w, h, x, y, n):
    """Old paint spots for the background."""
    rnd = random.Random(seed)
    d = np.full_like(x, 1e3)
    for _ in range(n):
        cx, cy, r = rnd.uniform(0, w), rnd.uniform(0, h), rnd.choice((1.2, 1.6, 2.2, 3.0, 4.5, 7.0))
        d = np.minimum(d, ball(x, y, cx, cy, r))
        if r > 4:
            for _ in range(5):
                a = rnd.uniform(0, 6.3)
                d = np.minimum(d, ball(x, y, cx + math.cos(a) * r * 1.7, cy + math.sin(a) * r * 1.7, rnd.uniform(0.8, 1.9)))
    return d


def mask(shape, w, h, *args, ss=4, **kw):
    """How much of each pixel the shape covers, 0 to 1."""
    y, x = np.mgrid[0:h * ss, 0:w * ss]
    x, y = (x + 0.5) / ss, (y + 0.5) / ss
    inside = np.clip(0.5 - shape(args[0], w, h, x, y, *args[1:], **kw) * ss, 0, 1)
    return inside.reshape(h, ss, w, ss).mean(axis=(1, 3))


def path(shape, w, h, *args, step=2.0, digits=0, **kw):
    """The same shape as an SVG path (marching squares, then smooth curves)."""
    nx, ny = int(w / step) + 3, int(h / step) + 3
    y, x = np.mgrid[0:ny, 0:nx]
    x, y = (x - 1) * step, (y - 1) * step
    f = shape(args[0], w, h, x, y, *args[1:], **kw)
    f[0, :] = f[-1, :] = f[:, 0] = f[:, -1] = 1.0
    follows, at = {}, {}

    def cross(p, q):
        # Where the outline crosses the grid line between two neighbouring points. Named by those points, so
        # that crossings which land on the same spot after rounding stay apart.
        key = (min(p, q), max(p, q))
        (i, j), (k, m) = key
        a, b = f[j, i], f[m, k]
        t = a / (a - b)
        at[key] = (x[j, i] + (x[m, k] - x[j, i]) * t, y[j, i] + (y[m, k] - y[j, i]) * t)
        return key

    for j in range(ny - 1):
        for i in range(nx - 1):
            c = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            s = [f[q[1], q[0]] < 0 for q in c]
            if all(s) or not any(s):
                continue
            enter = [cross(c[k], c[(k + 1) % 4]) for k in range(4) if not s[k] and s[(k + 1) % 4]]
            leave = [cross(c[k], c[(k + 1) % 4]) for k in range(4) if s[k] and not s[(k + 1) % 4]]
            follows.update(zip(leave, enter))
    d = []
    while follows:
        start = next(iter(follows))
        loop, p = [start], follows.pop(start)
        while p != start and p in follows:
            loop.append(p)
            p = follows.pop(p)
        if len(loop) < 5:
            continue
        pts = [at[k] for k in (loop[::2] if len(loop) > 24 else loop)]
        mid = [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for a, b in zip(pts, pts[1:] + pts[:1])]
        n = lambda v: f"{v:.{digits}f}".removesuffix(".0")  # noqa: E731
        d.append(f"M{n(mid[-1][0])} {n(mid[-1][1])}" + "".join(f"Q{n(p[0])} {n(p[1])} {n(m[0])} {n(m[1])}" for p, m in zip(pts, mid)) + "Z")
    return "".join(d)
