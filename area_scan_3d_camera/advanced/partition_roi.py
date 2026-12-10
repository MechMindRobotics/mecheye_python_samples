"""Query or explicitly apply partition ROIs. Run --help without loading the SDK."""

import argparse
import math
from pathlib import Path


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ip", required=True)
    parser.add_argument("--apply", action="store_true", help="allow configuration writes and capture")
    parser.add_argument("--save", action="store_true", help="also persist the current user set")
    parser.add_argument("--action", choices=("rectangle", "polygon", "disable", "clear"))
    parser.add_argument("--region", help="reference-image integer boundaries: x,y,width,height")
    parser.add_argument("--z-min", type=float, help="cam0 optical-axis depth in mm")
    parser.add_argument("--z-max", type=float, help="cam0 optical-axis depth in mm")
    parser.add_argument("--reference-file", default="partition_reference.pgm")
    args = parser.parse_args(argv)
    if args.save and not args.apply:
        parser.error("--save requires --apply")
    if args.apply and not args.action:
        parser.error("--apply requires --action")
    if not args.apply and (args.action or args.region or args.z_min is not None or args.z_max is not None):
        parser.error("editing options require --apply")
    if args.apply and args.action in ("rectangle", "polygon"):
        try:
            region = tuple(int(item) for item in (args.region or "").split(","))
            if len(region) != 4 or min(region[:2]) < 0 or min(region[2:]) < 64:
                raise ValueError
            if any(value > 2147483647 for value in region):
                raise ValueError
        except ValueError:
            parser.error("--region requires nonnegative int32 x,y and width,height >= 64")
        args.region = region
        if args.z_min is None or args.z_max is None or not all(
            math.isfinite(value) for value in (args.z_min, args.z_max)
        ) or not 0 < args.z_min < args.z_max <= 1000000:
            parser.error("explicit depths must satisfy 0 < --z-min < --z-max <= 1000000 mm")
        args.z_min = math.floor(args.z_min * 1000 + 0.5) / 1000
        args.z_max = math.floor(args.z_max * 1000 + 0.5) / 1000
        if not 0 < args.z_min < args.z_max:
            parser.error("depth interval collapses at 0.001 mm precision")
    return args


def check(status):
    if not status.is_ok():
        raise RuntimeError(status.error_description)


def signature(config):
    return (config.scan_3d_partition_projection,
            tuple((roi.shape, roi.x, roi.y, roi.width, roi.height, roi.z_min, roi.z_max,
                   tuple((p.x, p.y) for p in roi.vertices)) for roi in config.rois))


def run(args, sdk):
    camera = sdk.Camera()
    try:
        check(camera.connect(args.ip))
        tool = sdk.PartitionRoiTool()
        capabilities = sdk.PartitionRoiCapabilities()
        check(tool.get_capabilities(camera, capabilities))
        print("Supported:", capabilities.supported, "shape version:", capabilities.shape_version,
              "canonical:", capabilities.canonical_width, capabilities.canonical_height,
              "reference:", capabilities.reference_supported, capabilities.reason)
        if not capabilities.supported:
            if args.apply:
                raise RuntimeError("Partition ROI is unavailable: " + capabilities.reason)
            return
        config = sdk.PartitionRoiConfiguration()
        check(tool.get_configuration(camera, config))
        print("Current snapshot:", signature(config))
        if not args.apply:
            return  # No reference capture, set, 3D capture, or persistence in query mode.

        if args.action in ("rectangle", "polygon"):
            if not capabilities.reference_supported:
                raise RuntimeError("The camera cannot provide the required reference frame")
            if args.action == "polygon" and not capabilities.polygon_supported:
                raise RuntimeError("Polygon ROI is unavailable")
            reference = sdk.PartitionRoiReferenceFrame()
            check(tool.capture_reference_frame(camera, reference))
            x, y, width, height = args.region
            if x + width > reference.image_width or y + height > reference.image_height:
                raise RuntimeError("Region exceeds this reference frame")
            # Save this exact image; use its own geometry, never a later settings query.
            pixels = reference.image.data().tobytes()
            if len(pixels) != reference.image_width * reference.image_height:
                raise RuntimeError("Reference grayscale byte count is inconsistent")
            Path(args.reference_file).write_bytes(
                f"P5\n{reference.image_width} {reference.image_height}\n255\n".encode() + pixels)
            roi = sdk.PartitionRoi()
            def point(px, py):
                mapped = sdk.PartitionRoiReferencePoint()
                if not reference.image_boundary_to_canonical_point(px, py, mapped):
                    raise RuntimeError("Region crosses the valid reference boundary")
                result = tuple(round(v) for v in (mapped.x, mapped.y))
                if any(abs(v - p) > 1e-6 or not 0 <= p < 2**31
                       for v, p in zip((mapped.x, mapped.y), result)):
                    raise RuntimeError("Boundary does not map to an integer canonical vertex")
                return result

            corners = [point(px, py) for px, py in
                       ((x, y), (x + width, y), (x + width, y + height), (x, y + height))]
            xs, ys = zip(*corners)
            roi.x, roi.y = min(xs), min(ys)
            roi.width, roi.height = max(xs) - roi.x, max(ys) - roi.y
            roi.z_min, roi.z_max = args.z_min, args.z_max
            roi.shape = sdk.PartitionRoiShape_Rectangle
            if args.action == "polygon":
                roi.shape = sdk.PartitionRoiShape_Polygon
                vertices = sdk.VectorPartitionRoiVertex()
                # A simple concave L, in reference-image boundary coordinates.
                for px, py in ((x, y), (x + width, y), (x + width, y + height // 2),
                               (x + width // 2, y + height // 2),
                               (x + width // 2, y + height), (x, y + height)):
                    vertices.push_back(sdk.PartitionRoiVertex(*point(px, py)))
                roi.vertices = vertices
            rois = sdk.VectorPartitionRoi()
            rois.push_back(roi)
            config.rois = rois  # This example replaces the entire list with one region.
            config.scan_3d_partition_projection = True
        else:
            config.scan_3d_partition_projection = False  # Preserve the configured ROIs.
            if args.action == "clear":
                config.rois = sdk.VectorPartitionRoi()

        expected = signature(config)
        check(tool.set_configuration(camera, config))  # One complete runtime snapshot.
        print("Runtime configuration accepted; preparing patterns during capture3D...")
        frame = sdk.Frame3D()
        check(camera.capture_3d(frame))
        print("3D capture succeeded.")
        if args.save:
            check(camera.current_user_set().save_all_parameters_to_device())
            print("Current user set persisted.")
        actual = sdk.PartitionRoiConfiguration()
        check(tool.get_configuration(camera, actual))
        if signature(actual) != expected:
            raise RuntimeError("Readback differs; another client or user-set switch may have intervened")
        print("Readback verified:", signature(actual))
    finally:
        camera.disconnect()


def main(argv=None):
    args = parse_args(argv)
    # Import after parsing so --help and malformed options never initialize native SDK code.
    from mecheye import area_scan_3d_camera as sdk
    try:
        run(args, sdk)
    except (RuntimeError, OSError) as error:
        print("Error:", error)
        print("A failed operation does not imply rollback. Query the current configuration before retrying.")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
