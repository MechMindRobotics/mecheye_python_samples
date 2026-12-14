# With this sample, you can set a writable root directory for Mech-Eye API logs, obtain the
# effective log directory, export the generated logs, and query the log persistence status.

import argparse
from pathlib import Path
import sys

from mecheye.shared import (
    LogPersistState_Healthy,
    current_api_log_dir,
    export_logs,
    get_log_status,
    runtime_data_root,
    set_runtime_data_root,
)


def print_error(operation, status):
    print(
        "{} failed. Error code: {}, description: {}".format(
            operation, status.error_code, status.error_description
        ),
        file=sys.stderr,
    )


def make_console_output_unicode_safe():
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(errors="backslashreplace")


def main():
    make_console_output_unicode_safe()

    parser = argparse.ArgumentParser(
        description="Configure and verify the Mech-Eye API log directory."
    )
    parser.add_argument(
        "runtime_data_root",
        help="Writable root directory for Mech-Eye API logs.",
    )
    args = parser.parse_args()

    if not args.runtime_data_root.strip():
        parser.error("runtime_data_root cannot be empty")
    requested_root = Path(args.runtime_data_root).expanduser()

    # Set the runtime data root before any other API call that may initialize the Logger.
    set_status = set_runtime_data_root(str(requested_root))
    if not set_status.is_ok():
        print_error("Setting the runtime data root", set_status)
        return 1

    root_status, effective_root = runtime_data_root()
    if not root_status.is_ok():
        print_error("Querying the injected runtime data root", root_status)
        return 1

    directory_status, log_directory = current_api_log_dir()
    if not directory_status.is_ok():
        print_error("Resolving the API log directory", directory_status)
        return 1

    # export_logs() initializes the Logger and creates a real API log file without requiring a
    # camera. The exported copy makes this sample suitable for a standalone smoke test.
    export_directory = str(Path(effective_root) / "exported_api_logs")
    export_status = export_logs(export_directory, True)
    if not export_status.is_ok():
        print_error("Exporting the API logs", export_status)
        return 1

    query_status, log_status = get_log_status()
    if not query_status.is_ok():
        print_error("Querying the API log persistence status", query_status)
        return 1

    print("Injected runtime data root: {}".format(effective_root))
    print("API log directory: {}".format(log_directory))
    print("Exported logs: {}".format(export_directory))
    print("Log persistence state: {}".format(log_status.state))
    print("Log persistence code: {}".format(log_status.code))
    print("Dropped log events: {}".format(log_status.drop_event_count))

    if log_status.state != LogPersistState_Healthy:
        print(
            "Log persistence is not healthy: {}".format(log_status.message),
            file=sys.stderr,
        )
        return 2

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
