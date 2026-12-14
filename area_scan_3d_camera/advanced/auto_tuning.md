# Auto tuning (Python)

`auto_tuning.py` connects to a Mech-Eye Industrial 3D Camera, runs the existing
one-shot API, reports the active parameter-group name, exports all user sets to
`AutoTunedUserSets.json`, and captures one 3D frame using the applied result. The script uses
the standard library and MechEyeAPI; it needs no OpenCV package.

**Running this sample changes camera parameters. `run_auto_tuning` atomically
applies and persists the selected result to the active user set (parameter
group). It is not a preview.** The script prints this side effect before calling
the API. After tuning it exports all user sets to a local JSON file, matching the
C++ sample. It does not call an additional device-parameter save, import or
user-set switch.

## Requirements and usage

Install the Python package and SDK from the same release as the camera firmware,
following the [Python sample instructions](../README.md). The Python binding must
provide `AutoTuningOptions`, `AutoTuningWorkflow_FullAutoTuning`,
`AutoTuningWorkflow_AutoExposureOnly` and `Camera.run_auto_tuning`. Older packages
without these symbols must be upgraded. The camera/firmware must support the
requested workflow; support for full tuning and exposure-only tuning can differ.
Unsupported operations return the SDK error without a fallback or automatic retry.
Auto tuning is unavailable while Partition Projection is active (`Scan3DPartitionProjection`
is true). Turn off Partition Projection and retry; `run_auto_tuning` returns that reason
in `ErrorStatus`.

From `area_scan_3d_camera`:

```sh
# Help works without loading the SDK or discovering devices.
python advanced/auto_tuning.py --help

# Complete workflow: exposure, coding-mode selection and post-processing.
python advanced/auto_tuning.py

# Exposure only: preserve the existing coding mode and post-processing.
python advanced/auto_tuning.py --exposure-only

# Custom one-shot tuning timeout.
python advanced/auto_tuning.py --exposure-only --timeout-ms 240000

# Connect only to the explicitly selected camera, without subnet discovery.
python advanced/auto_tuning.py --ip 192.168.23.141 --exposure-only
```

Without `--ip`, choose a camera index when prompted by the standard SDK connection
helper. With `--ip`, the sample connects directly to that IPv4 address with a
10000 ms connection timeout and does not run discovery.
Use four decimal octets without leading zeros; abbreviated, integer and
hexadecimal address forms are rejected consistently on all supported Python versions.
The default tuning timeout is 120000 ms. `--timeout-ms` accepts an integer from
1 through 2147483647 ms, matching the signed transport timeout range. The final
capture has a separate 10000 ms timeout. Invalid arguments return 2 before
loading the SDK or creating a camera; SDK/connection/capture failures return 1;
success returns 0. A handled Ctrl+C returns 130 after disconnecting.

## Options and results

The sample selects exposure priority and, for full auto tuning, completeness
post-processing. The post-processing option is ignored by exposure-only tuning.
An empty ROI selects the full 2D ROI image. To select a smaller area, import
`ROI` from `mecheye.shared` and set `options.roi`, as shown in the source comment;
use coordinates belonging to the camera's 2D ROI image.

The API returns an `ErrorStatus`, not a separate parameter object. After success,
the selected result is in the printed active user set. As in C++, the sample
exports **all** parameter groups to `AutoTunedUserSets.json` in the working
directory, overwriting that file if it already exists. Read the printed group
name in the file for the tuned parameters. Name-read or export failure stops
before capture; the tuning result is already persisted even if local export
fails. The subsequent capture uses the result without exporting point-cloud data.

If the final capture fails, tuning has already applied and persisted. A timeout,
lost connection or interruption can leave the device outcome uncertain: inspect
the active user set before retrying. Disconnecting does not roll back an applied
result. The script makes one tuning attempt and disconnects in `finally`, even
if an SDK call raises a runtime exception or camera selection encounters EOF.
Forced process termination cannot guarantee Python cleanup.

This is the one-shot API only. The interactive Viewer wizard and
`AutoTuningSession` are outside the Python binding used by this sample.
