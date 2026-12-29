import json
import pandas as pd

def profile_dataset(df: pd.DataFrame) -> dict:
    if not len(df.columns):
        raise ValueError("No columns present")
    # JSON conversion replaces NaN and infinity with null.
    stats = json.loads(df.describe(include="all").to_json())
    return {
        "rows": len(df), "columns": len(df.columns),
        "column_names": list(df.columns), "stats": stats,
        "missing": df.isna().sum().to_dict(),
        "unique_values": df.nunique().to_dict(),
    }
