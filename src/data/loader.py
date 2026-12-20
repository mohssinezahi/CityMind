from pathlib import Path

import pandas as pd

from src.data.validation import validate_dataset, validate_frame


def load_csv_bundle(directory):
    frames = [pd.read_csv(Path(directory) / f'{name}.csv', dtype={
        'user_id': str, 'place_id': str}) for name in ['users', 'places', 'ratings']]
    return validate_dataset(*frames)


def read_upload(file, kind):
    return validate_frame(pd.read_csv(file, dtype={'user_id': str, 'place_id': str}), kind)
