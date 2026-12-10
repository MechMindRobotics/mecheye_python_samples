# Partition ROI sample

Run `python partition_roi.py --help` with the SDK build that introduces `PartitionRoiTool`.
`--ip CAMERA_IP` queries only. `--apply` explicitly permits writes and capture, and `--save`
also requests persistence. Rectangle/polygon actions require explicit `--region`, `--z-min`,
and `--z-max`; all inputs use the reference frame's coordinates and cam0 optical-axis mm.
The only switch is `scan_3d_partition_projection`: `disable` turns it off and keeps the ROIs;
`clear` turns it off and removes the ROIs.

See the [shared three-language walkthrough](../../../cpp/area_scan_3d_camera/Advanced/PartitionRoi/README.md)
for commands, geometry constraints, capability checks, disable/clear semantics, and failure behavior.
Run the adjacent `test_partition_roi.py` for offline safety checks; it never connects to a device.
