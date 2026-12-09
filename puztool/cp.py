import pandas as pd
from pandas.io import clipboard as cb
import numpy as np
from PIL.Image import fromarray
from pyperclipimg import copy as copy_img


def cp(data, headers=False, index=False):
    if isinstance(data, np.ndarray):
        if len(data.shape) > 2:
            copy_img(fromarray(data))
            return
        data = pd.DataFrame(data)
    if isinstance(data, pd.DataFrame):
        data.to_clipboard(header=False, index=False)
    else:
        cb.copy(data)
