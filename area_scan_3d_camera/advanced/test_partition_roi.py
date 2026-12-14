"""Offline CLI/workflow checks. The fake SDK cannot open a network connection."""

import contextlib
import copy
import io
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import partition_roi as sample


class Vector(list):
    def push_back(self, value):
        self.append(value)


def configuration():
    return SimpleNamespace(scan_3d_partition_projection=True, rois=Vector())


class FakeSdk:
    def __init__(self, reference_ok=True, capture_ok=True, valid_geometry=True, rotated=False):
        self.calls = []
        self.saved = configuration()
        self.reference_ok = reference_ok
        self.capture_ok = capture_ok
        self.valid_geometry = valid_geometry
        self.rotated = rotated
        self.PartitionRoiConfiguration = configuration
        self.PartitionRoiCapabilities = SimpleNamespace
        self.PartitionRoiReferenceFrame = SimpleNamespace
        self.PartitionRoiReferencePoint = SimpleNamespace
        self.Frame3D = SimpleNamespace
        self.PartitionRoi = lambda: SimpleNamespace(vertices=Vector())
        self.PartitionRoiVertex = lambda x, y: SimpleNamespace(x=x, y=y)
        self.VectorPartitionRoi = self.VectorPartitionRoiVertex = Vector
        self.PartitionRoiShape_Rectangle, self.PartitionRoiShape_Polygon = 0, 1

    @staticmethod
    def status(ok=True):
        return SimpleNamespace(is_ok=lambda: ok, error_description="injected failure")

    def Camera(self):
        return self

    def PartitionRoiTool(self):
        return self

    def connect(self, ip):
        self.calls.append("connect")
        return self.status()

    def disconnect(self):
        self.calls.append("disconnect")

    def get_capabilities(self, camera, output):
        self.calls.append("capabilities")
        output.__dict__.update(supported=True, shape_version=2, canonical_width=128,
                               canonical_height=128, reference_supported=True,
                               polygon_supported=True, reason="")
        return self.status()

    def get_configuration(self, camera, output):
        self.calls.append("get")
        output.__dict__.update(copy.deepcopy(self.saved.__dict__))
        return self.status()

    def capture_reference_frame(self, camera, output):
        self.calls.append("reference")
        def boundary(x, y, out):
            if not self.valid_geometry or not (0 <= x <= 128 and 0 <= y <= 128):
                return False
            out.x, out.y = (2 * y, 256 - 2 * x) if self.rotated else (x, y)
            return True
        output.__dict__.update(image_width=128, image_height=128,
                               canonical_width=256 if self.rotated else 128,
                               canonical_height=256 if self.rotated else 128,
                               image_boundary_to_canonical_point=boundary,
                               image=SimpleNamespace(data=lambda: SimpleNamespace(tobytes=lambda: bytes(128 * 128))))
        return self.status(self.reference_ok)

    def set_configuration(self, camera, config):
        self.calls.append("set")
        self.saved = copy.deepcopy(config)
        return self.status()

    def capture_3d(self, frame):
        self.calls.append("capture3d")
        return self.status(self.capture_ok)

    def current_user_set(self):
        return self

    def save_all_parameters_to_device(self):
        self.calls.append("save")
        return self.status()


class SafetyChecks(unittest.TestCase):
    def parse(self, *args):
        with contextlib.redirect_stderr(io.StringIO()):
            return sample.parse_args(["--ip", "not-a-real-camera", *args])

    def geometry_args(self, *extra):
        return self.parse("--apply", "--action", "polygon", "--region", "0,0,128,128",
                          "--z-min", "500", "--z-max", "900", *extra)

    def test_query_never_captures_writes_or_saves(self):
        sdk = FakeSdk()
        sample.run(self.parse(), sdk)
        self.assertEqual(sdk.calls, ["connect", "capabilities", "get", "disconnect"])

    def test_edit_flags_and_explicit_depths_are_required_before_sdk(self):
        for args in (("--save",), ("--action", "clear"), ("--apply",),
                     ("--apply", "--action", "rectangle", "--region", "0,0,64,64"),
                     ("--apply", "--action", "rectangle", "--region", "0,0,64,64",
                      "--z-min", "nan", "--z-max", "900"),
                     ("--apply", "--action", "rectangle", "--region", "0,0,64,64",
                      "--z-min", "1.0001", "--z-max", "1.0002")):
            with self.subTest(args=args), self.assertRaises(SystemExit) as error:
                self.parse(*args)
            self.assertEqual(error.exception.code, 2)

    def test_reference_failure_or_wrong_geometry_never_sets(self):
        for sdk in (FakeSdk(reference_ok=False), FakeSdk(valid_geometry=False)):
            with self.assertRaises(RuntimeError):
                sample.run(self.geometry_args(), sdk)
            self.assertNotIn("set", sdk.calls)
            self.assertEqual(sdk.calls[-1], "disconnect")

    def test_concave_polygon_commits_once_capture_then_explicit_save_then_readback(self):
        sdk = FakeSdk()
        with tempfile.TemporaryDirectory() as directory:
            args = self.geometry_args("--save", "--reference-file", str(Path(directory) / "reference.pgm"))
            sample.run(args, sdk)
            self.assertTrue(Path(args.reference_file).read_bytes().startswith(b"P5\n128 128\n255\n"))
        self.assertEqual(sdk.calls, ["connect", "capabilities", "get", "reference", "set",
                                     "capture3d", "save", "get", "disconnect"])
        self.assertEqual([(p.x, p.y) for p in sdk.saved.rois[0].vertices],
                         [(0, 0), (128, 0), (128, 64), (64, 64), (64, 128), (0, 128)])

    def test_rotated_binned_sample_uses_same_frame_boundary_matrix(self):
        sdk = FakeSdk(rotated=True)
        with patch.object(Path, "write_bytes"):
            sample.run(self.geometry_args(), sdk)
        roi = sdk.saved.rois[0]
        self.assertEqual((roi.x, roi.y, roi.width, roi.height), (0, 0, 256, 256))
        self.assertEqual([(p.x, p.y) for p in roi.vertices],
                         [(0, 256), (0, 0), (128, 0), (128, 128), (256, 128), (256, 256)])

    def test_capture_failure_cannot_persist(self):
        sdk = FakeSdk(capture_ok=False)
        with patch.object(Path, "write_bytes"), self.assertRaises(RuntimeError):
            sample.run(self.geometry_args("--save"), sdk)
        self.assertNotIn("save", sdk.calls)

    def test_disable_and_clear_preserve_preferences_without_reference_capture(self):
        for action in ("disable", "clear"):
            sdk = FakeSdk()
            sample.run(self.parse("--apply", "--action", action), sdk)
            self.assertNotIn("reference", sdk.calls)
            self.assertNotIn("save", sdk.calls)
            self.assertFalse(sdk.saved.scan_3d_partition_projection)


if __name__ == "__main__":
    unittest.main()
