#!/usr/bin/env python3
from apple_health_parser import construct_output
from validate_response import validate_output
from write_export import write_export
import sys
import os
import argparse
import json

OUTPUT_PATH= './output/full_output.json'
EXPORT_PATH = os.getenv('NUTRISENSE_EXPORT_PATH', '/Users/runosiakpebru/Documents/exports')

fatal_keys = {
    'point_metrics_missing_user_id',
    'point_metrics_invalid_metric_type',
    'point_metrics_value_error',
    'point_metrics_recorded_at_error',
    'point_metrics_duration_error',
    'point_metrics_source_device_error',
    'sleep_sessions_missing_user_id',
    'sleep_sessions_unknown_stage',
    'sleep_sessions_time_issue',
    'sleep_sessions_source_device_error',
    'workouts_missing_user_id',
    'workouts_time_issue',
    'workouts_duration_error',
    'workouts_statistics_error',
    }
    
informational_keys = {
'workouts_energy_burned_error',
'workouts_statistics_all_null',
}


def create_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument("-i", "--user_id", type=str, required=True, help="User ID to tag all records with")
    parser.add_argument("-x", "--xml_path", type=str, required=True, help="Path to the Apple Health export.xml")
    parser.add_argument("-o", "--output", type=str, default=OUTPUT_PATH, help=f"Ingest output file path (default: {OUTPUT_PATH})")
    parser.add_argument("-e", "--export", action="store_true", help="Write canonical records as Parquet for the ML repo instead of the ingest payload")
    parser.add_argument("-d", "--export_dir", type=str, default=EXPORT_PATH, help=f"Export folder (default: {EXPORT_PATH})")
    parser.add_argument("-r", "--reject_before", type=str, default='2007-06-29', help="Reject records before this date (YYYY-MM-DD)")
    return parser

     
def has_error(val) -> bool:
    return (isinstance(val, int) and val > 0) or (isinstance(val, list) and len(val) > 0)
    

def main()-> None:
    parser = create_parser()
    args = parser.parse_args()

    output = construct_output(args.user_id, args.reject_before, args.xml_path)
    errors=validate_output(output)

    fatal_errors = {k: v for k, v in errors.items() if k in fatal_keys and has_error(v)}
    info_errors = {k: v for k, v in errors.items() if k in informational_keys and has_error(v)}

    if info_errors:
        sys.stdout.write("\nWarnings (non-fatal):\n")
        for k, v in info_errors.items():
            sys.stdout.write(f" {k}: {v}\n")
    
    if fatal_errors:
        sys.stderr.write("\nFatal validation errors. data not sent:\n")
        for k, v in fatal_errors.items():
            sys.stderr.write(f" {k}: {v}\n")
        sys.exit(1)

    if args.export:
        counts = write_export(output, args.export_dir, args.user_id)
        sys.stdout.write(
            f"Export Complete.\n"
            f"id: {args.user_id} \n"
            + "".join(f"{name}: {n}\n" for name, n in counts.items())
            + f"written to {os.path.join(args.export_dir, args.user_id)}\n"
        )
    else:
        with open(args.output, 'w') as f:
            json.dump(output, f, indent=2)
        sys.stdout.write(
            f"Done.\n"
            f"id: {output['point_metrics'][0]['user_id']} \n"
            f"{len(output['point_metrics'])} point_metrics, \n"
            f"{len(output['sleep_sessions'])} sleep_sessions, \n"
            f"{len(output['workouts'])} workouts \n"
            f"written to {args.output}\n"
        )
    
if __name__ == "__main__":
    sys.exit(main())


    

