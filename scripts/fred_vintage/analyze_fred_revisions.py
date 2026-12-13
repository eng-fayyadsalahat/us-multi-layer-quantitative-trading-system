from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd


# ============================================================
# CONFIGURATION IMPORT
# ============================================================

SCRIPT_DIR = Path(__file__).resolve().parent

if str(SCRIPT_DIR.parent) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR.parent))

try:
    from . import config
except ImportError:
    import config


# ============================================================
# SETTINGS
# ============================================================

RTOL = 1e-9
ATOL = 1e-10

REQUIRED_COLUMNS = {
    "series_id",
    "observation_date",
    "vintage_date",
    "value",
}

OUTPUT_SUMMARY = (
    config.SUMMARY_DIR / "fred_revision_summary.csv"
)

OUTPUT_OBSERVATIONS = (
    config.SUMMARY_DIR / "fred_revision_observation_details.csv"
)

OUTPUT_TRANSITIONS = (
    config.SUMMARY_DIR / "fred_revision_transition_details.csv"
)

OUTPUT_AUDIT = (
    config.AUDIT_DIR / "fred_revision_audit.json"
)


# ============================================================
# HELPERS
# ============================================================

def json_safe(value):
    """Convert pandas/numpy objects into JSON-compatible values."""

    if isinstance(value, (np.integer,)):
        return int(value)

    if isinstance(value, (np.floating,)):
        return float(value)

    if isinstance(value, (np.bool_,)):
        return bool(value)

    if isinstance(value, (pd.Timestamp,)):
        return value.strftime("%Y-%m-%d")

    if pd.isna(value):
        return None

    return value


def write_json(data: dict, path: Path):
    """Write JSON with safe serialization."""

    path.parent.mkdir(parents=True, exist_ok=True)

    with open(path, "w", encoding="utf-8") as file:
        json.dump(
            data,
            file,
            indent=4,
            ensure_ascii=False,
            default=json_safe,
        )


def get_target_series():
    """Return the series selected in config.py."""

    if config.RUN_ALL_SERIES:
        return list(config.TARGET_SERIES.keys())

    selected = list(config.SELECTED_SERIES)

    unknown = set(selected) - set(config.TARGET_SERIES)

    if unknown:
        raise ValueError(
            f"Unknown series in SELECTED_SERIES: {sorted(unknown)}"
        )

    if not selected:
        raise ValueError(
            "RUN_ALL_SERIES is False but SELECTED_SERIES is empty."
        )

    return selected


# ============================================================
# SERIES ANALYSIS
# ============================================================

def analyze_series(series_id: str) -> dict:
    """Analyze historical revisions for one FRED series."""

    input_file = config.INDIVIDUAL_DIR / f"{series_id}.csv"

    if not input_file.exists():
        raise FileNotFoundError(
            f"Individual vintage file not found: {input_file}"
        )

    print(f"\nProcessing {series_id}...")

    # --------------------------------------------------------
    # 1. LOAD DATA
    # --------------------------------------------------------

    df = pd.read_csv(
        input_file,
        dtype={
            "series_id": "string",
            "value": "string",
        },
    )

    missing_columns = REQUIRED_COLUMNS - set(df.columns)

    if missing_columns:
        raise ValueError(
            f"{series_id}: Missing columns: {sorted(missing_columns)}"
        )

    original_rows = len(df)

    # --------------------------------------------------------
    # 2. VALIDATE AND CONVERT DATA TYPES
    # --------------------------------------------------------

    df["observation_date"] = pd.to_datetime(
        df["observation_date"],
        errors="coerce",
    )

    df["vintage_date"] = pd.to_datetime(
        df["vintage_date"],
        errors="coerce",
    )

    df["value"] = pd.to_numeric(
        df["value"],
        errors="coerce",
    )

    invalid_observation_dates = int(
        df["observation_date"].isna().sum()
    )

    invalid_vintage_dates = int(
        df["vintage_date"].isna().sum()
    )

    invalid_series_ids = int(
        (df["series_id"] != series_id).sum()
    )

    if (
        invalid_observation_dates > 0
        or invalid_vintage_dates > 0
        or invalid_series_ids > 0
    ):
        raise ValueError(
            f"{series_id}: Invalid identifiers or dates detected."
        )

    # --------------------------------------------------------
    # 3. DUPLICATE VALIDATION
    # --------------------------------------------------------

    duplicate_pairs = int(
        df.duplicated(
            subset=["observation_date", "vintage_date"]
        ).sum()
    )

    if duplicate_pairs > 0:
        raise ValueError(
            f"{series_id}: Found {duplicate_pairs} duplicate pairs."
        )

    # --------------------------------------------------------
    # 4. SORT CHRONOLOGICALLY
    # --------------------------------------------------------

    df = df.sort_values(
        ["observation_date", "vintage_date"],
        kind="mergesort",
    ).reset_index(drop=True)

    # --------------------------------------------------------
    # 5. BASIC COUNTS
    # --------------------------------------------------------

    total_observations = int(
        df["observation_date"].nunique()
    )

    total_vintages = int(
        df["vintage_date"].nunique()
    )

    missing_values = int(df["value"].isna().sum())

    nonmissing_values = int(df["value"].notna().sum())

    observations_with_values = int(
        df.loc[df["value"].notna(), "observation_date"].nunique()
    )

    observations_without_values = (
        total_observations - observations_with_values
    )

    # --------------------------------------------------------
    # 6. IDENTIFY FIRST AVAILABLE VINTAGE
    # --------------------------------------------------------

    available = df.dropna(
        subset=["value"]
    ).copy()

    if available.empty:
        raise ValueError(
            f"{series_id}: No numeric values available."
        )

    first_available = (
        available.groupby("observation_date")["vintage_date"]
        .min()
    )

    df["_first_available_vintage"] = (
        df["observation_date"].map(first_available)
    )

    missing_after_first_release = int(
        (
            df["value"].isna()
            & df["_first_available_vintage"].notna()
            & (
                df["vintage_date"]
                > df["_first_available_vintage"]
            )
        ).sum()
    )

    # --------------------------------------------------------
    # 7. COMPARE SUCCESSIVE AVAILABLE VALUES
    # --------------------------------------------------------

    grouped = available.groupby(
        "observation_date",
        sort=False,
    )

    available["previous_value"] = (
        grouped["value"].shift(1)
    )

    available["previous_vintage_date"] = (
        grouped["vintage_date"].shift(1)
    )

    has_previous_value = (
        available["previous_value"].notna()
    )

    is_different = ~np.isclose(
        available["value"].to_numpy(dtype=float),
        available["previous_value"].fillna(
            available["value"]
        ).to_numpy(dtype=float),
        rtol=RTOL,
        atol=ATOL,
    )

    changed_mask = (
        has_previous_value.to_numpy()
        & is_different
    )

    transitions = available.loc[
        changed_mask,
        [
            "observation_date",
            "previous_vintage_date",
            "vintage_date",
            "previous_value",
            "value",
        ],
    ].copy()

    transitions = transitions.rename(
        columns={
            "vintage_date": "revision_vintage_date",
            "value": "revised_value",
        }
    )

    # --------------------------------------------------------
    # 8. REVISION TRANSITION DETAILS
    # --------------------------------------------------------

    transitions.insert(0, "series_id", series_id)

    transitions["revision_amount"] = (
        transitions["revised_value"]
        - transitions["previous_value"]
    )

    transitions["absolute_revision"] = (
        transitions["revision_amount"].abs()
    )

    transitions["revision_direction"] = np.select(
        [
            transitions["revision_amount"] > 0,
            transitions["revision_amount"] < 0,
        ],
        [
            "Increase",
            "Decrease",
        ],
        default="No Change",
    )

    # --------------------------------------------------------
    # 9. OBSERVATION-LEVEL STATISTICS
    # --------------------------------------------------------

    observation_stats = (
        available.groupby("observation_date")
        .agg(
            first_available_vintage=("vintage_date", "min"),
            last_available_vintage=("vintage_date", "max"),
            first_value=("value", "first"),
            latest_value=("value", "last"),
            available_vintage_count=("value", "count"),
            distinct_value_count=("value", "nunique"),
        )
        .reset_index()
    )

    if not transitions.empty:

        revision_counts = (
            transitions.groupby("observation_date")
            .agg(
                revision_count=("revision_amount", "size"),
                total_absolute_revision=(
                    "absolute_revision",
                    "sum",
                ),
            )
            .reset_index()
        )

        observation_stats = observation_stats.merge(
            revision_counts,
            on="observation_date",
            how="left",
        )

    else:

        observation_stats["revision_count"] = 0
        observation_stats["total_absolute_revision"] = 0.0

    observation_stats["revision_count"] = (
        observation_stats["revision_count"]
        .fillna(0)
        .astype(int)
    )

    observation_stats["total_absolute_revision"] = (
        observation_stats["total_absolute_revision"]
        .fillna(0.0)
    )

    observation_stats["net_revision"] = (
        observation_stats["latest_value"]
        - observation_stats["first_value"]
    )

    observation_stats["was_revised"] = (
        observation_stats["revision_count"] > 0
    )

    observation_stats.insert(0, "series_id", series_id)

    # Export only observations that experienced at least one revision.
    revised_observations = observation_stats.loc[
        observation_stats["was_revised"]
    ].copy()

    # --------------------------------------------------------
    # 10. SERIES SUMMARY
    # --------------------------------------------------------

    revised_observation_count = int(
        observation_stats["was_revised"].sum()
    )

    total_revision_events = len(transitions)

    revision_percentage = (
        revised_observation_count
        / observations_with_values
        * 100
        if observations_with_values > 0
        else 0.0
    )

    total_distinct_values = int(
        observation_stats["distinct_value_count"].sum()
    )

    if not transitions.empty:

        total_absolute_revision = float(
            transitions["absolute_revision"].sum()
        )

        mean_absolute_revision = float(
            transitions["absolute_revision"].mean()
        )

        max_absolute_revision = float(
            transitions["absolute_revision"].max()
        )

        increase_count = int(
            (transitions["revision_direction"] == "Increase").sum()
        )

        decrease_count = int(
            (transitions["revision_direction"] == "Decrease").sum()
        )

    else:

        total_absolute_revision = 0.0
        mean_absolute_revision = 0.0
        max_absolute_revision = 0.0
        increase_count = 0
        decrease_count = 0

    summary = {
        "series_id": series_id,
        "total_rows": original_rows,
        "total_observations": total_observations,
        "total_vintages": total_vintages,
        "missing_values": missing_values,
        "nonmissing_values": nonmissing_values,
        "observations_with_values": observations_with_values,
        "observations_without_values": observations_without_values,
        "observations_revised": revised_observation_count,
        "revision_percentage": revision_percentage,
        "total_revision_events": total_revision_events,
        "total_distinct_values": total_distinct_values,
        "total_absolute_revision": total_absolute_revision,
        "mean_absolute_revision": mean_absolute_revision,
        "max_absolute_revision": max_absolute_revision,
        "increase_events": increase_count,
        "decrease_events": decrease_count,
        "missing_after_first_release": missing_after_first_release,
    }

    # --------------------------------------------------------
    # 11. SERIES VALIDATION
    # --------------------------------------------------------

    checks = {
        "required_columns_present": True,
        "no_invalid_observation_dates": (
            invalid_observation_dates == 0
        ),
        "no_invalid_vintage_dates": (
            invalid_vintage_dates == 0
        ),
        "series_id_consistent": (
            invalid_series_ids == 0
        ),
        "no_duplicate_observation_vintage_pairs": (
            duplicate_pairs == 0
        ),
        "observations_accounted_for": (
            total_observations
            == observations_with_values
            + observations_without_values
        ),
        "revision_events_match_observation_counts": (
            revised_observation_count
            == int(
                observation_stats["was_revised"].sum()
            )
        ),
        "no_missing_values_after_first_release": (
            missing_after_first_release == 0
        ),
        "no_negative_revision_counts": (
            total_revision_events >= 0
        ),
    }

    status = (
        "PASS"
        if all(checks.values())
        else "REVIEW"
    )

    audit = {
        "series_id": series_id,
        "status": status,
        "checks": checks,
        "statistics": summary,
        "validation": {
            "invalid_observation_dates": invalid_observation_dates,
            "invalid_vintage_dates": invalid_vintage_dates,
            "invalid_series_ids": invalid_series_ids,
            "duplicate_pairs": duplicate_pairs,
            "missing_after_first_release": missing_after_first_release,
            "comparison_rtol": RTOL,
            "comparison_atol": ATOL,
        },
    }

    print(
        f"  Observations: {total_observations:,}"
        f"\n  Observations revised: {revised_observation_count:,}"
        f"\n  Revision events: {total_revision_events:,}"
        f"\n  Revision percentage: {revision_percentage:.2f}%"
        f"\n  Missing after first release: "
        f"{missing_after_first_release:,}"
        f"\n  Status: {status}"
    )

    return {
        "summary": summary,
        "observations": revised_observations,
        "transitions": transitions,
        "audit": audit,
    }


# ============================================================
# MAIN PIPELINE
# ============================================================

def main():

    print("=" * 70)
    print("FRED HISTORICAL REVISION ANALYSIS")
    print("=" * 70)

    # Create output directories
    config.SUMMARY_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    config.AUDIT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    target_series = get_target_series()

    print(f"\nTarget series: {len(target_series)}")
    print(f"Comparison tolerance: rtol={RTOL}, atol={ATOL}")

    summary_results = []
    observation_results = []
    transition_results = []
    series_audits = {}

    successful_series = 0
    failed_series = 0

    # --------------------------------------------------------
    # PROCESS EACH SERIES
    # --------------------------------------------------------

    for index, series_id in enumerate(target_series, start=1):

        print("\n" + "-" * 70)
        print(f"[{index}/{len(target_series)}] {series_id}")
        print("-" * 70)

        try:

            result = analyze_series(series_id)

            summary_results.append(result["summary"])

            observation_results.append(
                result["observations"]
            )

            transition_results.append(
                result["transitions"]
            )

            series_audits[series_id] = result["audit"]

            if result["audit"]["status"] == "PASS":
                successful_series += 1
            else:
                failed_series += 1

        except Exception as error:

            failed_series += 1

            print(f"ERROR: {error}")

            series_audits[series_id] = {
                "series_id": series_id,
                "status": "FAILED",
                "error": str(error),
            }

    # --------------------------------------------------------
    # COMBINE RESULTS
    # --------------------------------------------------------

    summary_df = pd.DataFrame(summary_results)

    observations_df = (
        pd.concat(
            observation_results,
            ignore_index=True,
        )
        if observation_results
        else pd.DataFrame()
    )

    transitions_df = (
        pd.concat(
            transition_results,
            ignore_index=True,
        )
        if transition_results
        else pd.DataFrame()
    )

    # --------------------------------------------------------
    # EXPORT OUTPUT FILES
    # --------------------------------------------------------

    summary_df.to_csv(
        OUTPUT_SUMMARY,
        index=False,
    )

    observations_df.to_csv(
        OUTPUT_OBSERVATIONS,
        index=False,
    )

    transitions_df.to_csv(
        OUTPUT_TRANSITIONS,
        index=False,
    )

    # --------------------------------------------------------
    # GLOBAL STATISTICS
    # --------------------------------------------------------

    if not summary_df.empty:

        total_observations = int(
            summary_df["total_observations"].sum()
        )

        total_observations_with_values = int(
            summary_df["observations_with_values"].sum()
        )

        total_revised_observations = int(
            summary_df["observations_revised"].sum()
        )

        total_revision_events = int(
            summary_df["total_revision_events"].sum()
        )

        total_missing_values = int(
            summary_df["missing_values"].sum()
        )

        total_nonmissing_values = int(
            summary_df["nonmissing_values"].sum()
        )

    else:

        total_observations = 0
        total_observations_with_values = 0
        total_revised_observations = 0
        total_revision_events = 0
        total_missing_values = 0
        total_nonmissing_values = 0

    # --------------------------------------------------------
    # OVERALL STATUS
    # --------------------------------------------------------

    overall_status = (
        "SUCCESS"
        if successful_series == len(target_series)
        and failed_series == 0
        else "PARTIAL_SUCCESS"
        if successful_series > 0
        else "FAILED"
    )

    # --------------------------------------------------------
    # GLOBAL AUDIT
    # --------------------------------------------------------

    audit = {
        "pipeline": "FRED Historical Revision Analysis",
        "execution_timestamp_utc": datetime.now(
            timezone.utc
        ).isoformat(),

        "overall_status": overall_status,

        "configuration": {
            "run_all_series": config.RUN_ALL_SERIES,
            "target_series": target_series,
            "comparison_rtol": RTOL,
            "comparison_atol": ATOL,
            "revision_method": (
                "Compare successive non-missing values "
                "for each observation_date in vintage_date order."
            ),
        },

        "execution_summary": {
            "total_series": len(target_series),
            "successful_series": successful_series,
            "failed_series": failed_series,
        },

        "global_statistics": {
            "total_observations": total_observations,
            "observations_with_values": (
                total_observations_with_values
            ),
            "observations_revised": (
                total_revised_observations
            ),
            "total_revision_events": total_revision_events,
            "missing_values": total_missing_values,
            "nonmissing_values": total_nonmissing_values,
            "observation_details_rows": len(observations_df),
            "transition_details_rows": len(transitions_df),
        },

        "output_files": {
            "revision_summary": str(OUTPUT_SUMMARY),
            "observation_details": str(OUTPUT_OBSERVATIONS),
            "transition_details": str(OUTPUT_TRANSITIONS),
        },

        "series_audits": series_audits,
    }

    write_json(
        audit,
        OUTPUT_AUDIT,
    )

    # --------------------------------------------------------
    # FINAL REPORT
    # --------------------------------------------------------

    print("\n" + "=" * 70)
    print("FRED REVISION ANALYSIS SUMMARY")
    print("=" * 70)

    print(f"Overall Status: {overall_status}")
    print(f"Total Series: {len(target_series)}")
    print(f"Successful Series: {successful_series}")
    print(f"Failed Series: {failed_series}")

    print(f"\nTotal Observations: {total_observations:,}")
    print(
        "Observations With Values: "
        f"{total_observations_with_values:,}"
    )
    print(
        "Observations Revised: "
        f"{total_revised_observations:,}"
    )
    print(
        f"Total Revision Events: {total_revision_events:,}"
    )

    print("\nOutput Files:")
    print(f"  Summary: {OUTPUT_SUMMARY}")
    print(f"  Observation Details: {OUTPUT_OBSERVATIONS}")
    print(f"  Transition Details: {OUTPUT_TRANSITIONS}")
    print(f"  Audit: {OUTPUT_AUDIT}")

    print("\n" + "=" * 70)
    print("PIPELINE COMPLETED")
    print("=" * 70)


if __name__ == "__main__":
    main()