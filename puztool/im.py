import io
import os
from pathlib import Path
from collections.abc import Callable
import typing as t
import numpy as np
from PIL import Image
import imageio

# This is convenient because it means scipy.misc.imshow will work
os.environ.setdefault("SCIPY_PIL_IMAGE_VIEWER", "open -W")


def _info(data: np.ndarray) -> np.ndarray:
    h, w, *d = data.shape
    if len(d) > 1:
        print(f"Warning: image has more than 3 dimensions: {data.shape}")
        return data
    try:
        depth = data.dtype.itemsize * 8
        if not d or d[0] == 1:
            mode = "grayscale"
        elif d[0] == 3:
            mode = "RGB"
        elif d[0] == 4:
            mode = "RGBA"
        else:
            mode = f"{d[0]}-channel"
        if not d:
            shape = f"{h}x{w}"
        else:
            shape = f"{h}x{w}x{d[0]}"
        print(f"{w}x{h} {depth}-bit {mode} image (array is {shape})")
    except Exception as e:
        print(f"Failed info for image: {e}")
    return data


def with_info(fn: Callable[..., np.ndarray]) -> Callable[..., np.ndarray]:
    def new_fn(*a, quiet: bool = False, **kw) -> np.ndarray:
        v = fn(*a, **kw)
        if quiet:
            return v
        return _info(v)

    return new_fn


def with_cache(fn: Callable[..., np.ndarray]) -> Callable[..., np.ndarray]:
    def new_fn(*a, cache_pth: str | Path | None = None, **kw) -> np.ndarray:
        if cache_pth is not None:
            cache_pth = Path(cache_pth)
            if cache_pth.exists():
                return imageio.imread(cache_pth)
            v = fn(*a, **kw)
            imageio.imwrite(cache_pth, v)
            return v
        return fn(*a, **kw)

    return new_fn


@with_info
@with_cache
def read(fname, fmt=None, dtype=None):
    data = imageio.imread(fname)
    if dtype is not None:
        dtype = np.dtype(dtype)
        if dtype.kind == "b":
            data = (data > 0).astype(dtype)
        elif dtype.kind in "fc" and data.dtype.kind in "iu":
            data = normalize(data)
    return data


def normalize(data):
    """Rescale data to [0,1].

    The result is always floating-point
    """
    m, M = data.min(), data.max()
    if m == M:
        print("Warning: normalizing uniform data")
        return np.ones(data.shape)
    return ((data * 1.0) - m) / (M - m)


norm = normalize


@with_info
@with_cache
def parse(byts) -> np.ndarray:
    if isinstance(byts, np.ndarray):
        byts = byts.tobytes()
    return imageio.imread(io.BytesIO(byts))


@with_info
@with_cache
def paste() -> np.ndarray:
    return imageio.imread("<clipboard>")


def disp(data, norm=False, zoom="auto"):
    if data.dtype == bool:
        data = (data * 255).astype("uint8")
    else:
        if norm:
            data = normalize(data)
        if data.max() <= 1:
            data = (data * 255).astype("uint8")
        elif data.max() < 256:
            data = data.astype("uint8")
        else:
            data = (data * 255.0 / data.max()).astype("uint8")
    img = Image.fromarray(data)
    if zoom == "auto":
        w, h = img.width, img.height
        if w > 700 or h > 500:
            zoom = min(700 / w, 500 / h)
        elif w < 400 and h < 300:
            # min not max because we don't want to make e.g. a 2x200 image huge
            zoom = min(400 / w, 300 / h)
        else:
            zoom = 1
    if zoom != 1:
        neww, newh = int(img.width * zoom), int(img.height * zoom)
        print(f"Scaled {img.width}x{img.height} img to {neww}x{newh} (zoom={zoom:.2f})")
        img = img.resize((neww, newh), Image.Resampling.NEAREST)
    return img


def show(data, norm=False):
    return disp(data, norm).show()
