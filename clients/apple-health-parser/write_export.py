#!/usr/bin/env python3
import os
import pandas as pd
from typing import  Dict

def write_export(output: Dict, export_dir: str, user_id: str) -> Dict[str, int]:
    out_dir = os.path.join(export_dir, user_id)
    os.makedirs(out_dir, exist_ok=True)

    # flatten nested statistics into their own table, linked by workout_index
    workouts = []
    workout_statistics = []
    for workout_index, workout in enumerate(output['workouts']):
        row = {k: v for k, v in workout.items() if k != 'statistics'}
        row['workout_index'] = workout_index
        workouts.append(row)
        for stat in workout.get('statistics', []):
            workout_statistics.append({'workout_index': workout_index, **stat})

    sections = {
        'point_metrics': output['point_metrics'],
        'sleep_sessions': output['sleep_sessions'],
        'workouts': workouts,
        'workout_statistics': workout_statistics,
    }

    counts = {}
    for name, rows in sections.items():
        counts[name] = len(rows)
        if not rows:
            # an empty DataFrame has no columns, so skip the file rather than write a schema-less one
            continue
        pd.DataFrame(rows).to_parquet(os.path.join(out_dir, f"{name}.parquet"), index=False)
    return counts