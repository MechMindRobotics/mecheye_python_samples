"""Run one-shot auto tuning, export user sets, and capture a 3D frame.

The tuning call applies AND persists to the active user set. It is not a preview.
Auto tuning is unavailable while Partition Projection is active
(Scan3DPartitionProjection is true). Turn off Partition Projection and retry.
"""

import argparse
import ipaddress
import sys


def ipv4_address(value):
    """Reject ambiguous forms consistently, including on Python 3.8."""
    address = ipaddress.IPv4Address(value)
    if str(address) != value:
        raise argparse.ArgumentTypeError("ip must be a canonical dotted-decimal IPv4 address")
    return address


def timeout_ms(value):
    """Validate the positive millisecond timeout used by the SDK transport."""
    try:
        timeout = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError("timeout-ms must be an integer")
    if not 1 <= timeout <= 2147483647:
        raise argparse.ArgumentTypeError("timeout-ms must be between 1 and 2147483647")
    return timeout


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Run one-shot auto tuning, apply and persist the result to the active "
                    "user set, export AutoTunedUserSets.json, then capture one 3D frame. "
                    "This changes camera parameters. Unavailable while Partition Projection "
                    "is active (Scan3DPartitionProjection is true)."
    )
    parser.add_argument("--ip", type=ipv4_address,
                        help="connect directly to this IPv4 address instead of device discovery")
    parser.add_argument("--exposure-only", action="store_true",
                        help="adjust only exposure; preserve coding mode and post-processing")
    parser.add_argument("--timeout-ms", type=timeout_ms, default=120000,
                        help="tuning timeout in milliseconds (1..2147483647; default: 120000)")
    args = parser.parse_args(argv)

    # Parse first so --help and invalid arguments do not load the SDK or discover devices.
    try:
        from mecheye.area_scan_3d_camera import (
            AutoTuningExposureEffect_ExposurePriority,
            AutoTuningOptions,
            AutoTuningPostProcessEffect_Completeness,
            AutoTuningWorkflow_AutoExposureOnly,
            AutoTuningWorkflow_FullAutoTuning,
            Camera,
            Frame3D,
        )
        from mecheye.area_scan_3d_camera_utils import find_and_connect, show_error
    except (ImportError, OSError) as error:
        print("Cannot load the auto-tuning API. Install a matching Mech-Eye SDK/Python "
              "package that provides run_auto_tuning: {}".format(error), file=sys.stderr)
        return 1

    camera = None
    try:
        camera = Camera()
        if args.ip is None:
            if not find_and_connect(camera):
                return 1
        else:
            status = camera.connect(str(args.ip), 10000)
            if not status.is_ok():
                show_error(status)
                return 1

        options = AutoTuningOptions()
        options.workflow = (AutoTuningWorkflow_AutoExposureOnly if args.exposure_only
                            else AutoTuningWorkflow_FullAutoTuning)
        # The default empty ROI uses the full image. For a smaller area, import ROI from
        # mecheye.shared and set options.roi = ROI(200, 150, 800, 600).
        options.exposure_effect = AutoTuningExposureEffect_ExposurePriority
        # Ignored by the exposure-only workflow.
        options.post_process_effect = AutoTuningPostProcessEffect_Completeness

        print("Auto tuning will apply and persist the result to the active user set. "
              "This is not a preview.")
        status = camera.run_auto_tuning(options, args.timeout_ms)
        if not status.is_ok():
            show_error(status)
            print("On timeout or connection loss, the device result may be uncertain. "
                  "Inspect the active user set before retrying.", file=sys.stderr)
            return 1

        if args.exposure_only:
            print("Auto exposure succeeded; coding mode and post-processing were preserved.")
        else:
            print("Auto tuning succeeded; exposure, coding mode and post-processing were applied.")
        print("The result is persisted in the active user set.")

        status, current_user_set_name = camera.current_user_set().get_name()
        if not status.is_ok():
            show_error(status)
            return 1
        export_file_name = "AutoTunedUserSets.json"
        print('Exporting all user sets to "{}".'.format(export_file_name))
        status = camera.user_set_manager().save_to_file(export_file_name)
        if not status.is_ok():
            show_error(status)
            return 1
        print("The auto-tuned result is stored in the active user set (parameter group): {}"
              .format(current_user_set_name))
        print('Exported all user sets to "{}". Read user set "{}" in that file for the '
              'auto-tuned parameters.'.format(export_file_name, current_user_set_name))

        frame = Frame3D()
        status = camera.capture_3d(frame, 10000)
        if not status.is_ok():
            show_error(status)
            print("Capture failed; the tuning result has already been applied and persisted.",
                  file=sys.stderr)
            return 1
        print("Captured a 3D frame using the auto-tuned parameters.")
        return 0
    except KeyboardInterrupt:
        print("Interrupted. Inspect the active user set before retrying; interruption "
              "does not roll back an applied result.", file=sys.stderr)
        return 130
    except (RuntimeError, EOFError) as error:
        print("Auto-tuning sample failed: {}. Inspect the active user set before retrying."
              .format(error), file=sys.stderr)
        return 1
    finally:
        if camera is not None:
            camera.disconnect()


if __name__ == "__main__":
    raise SystemExit(main())
