# With this sample, you can register a depth map to the texture image plane for cameras that use a
# separate 2D camera for texturing (such as Mech-Eye LSR L, LSR XL, LSR S, DEEP, and ULTRA M). The
# registered depth map stores texture-camera Z, and the textured point cloud is organized by
# texture pixels.

import math
import os
import time

from mecheye.shared import *
from mecheye.area_scan_3d_camera import *
from mecheye.area_scan_3d_camera_utils import find_and_connect, confirm_capture_3d


class AlignDepthMapWithColorImage(object):
    def __init__(self):
        self.camera = Camera()

    @staticmethod
    def _print_registered_depth_stats(texture_depth: DepthMap) -> None:
        total = texture_depth.width() * texture_depth.height()
        valid_count = 0
        z_min = math.inf
        z_max = -math.inf
        for r in range(texture_depth.height()):
            for c in range(texture_depth.width()):
                z = texture_depth.at(r, c).z
                if math.isnan(z):
                    continue
                valid_count += 1
                if z < z_min:
                    z_min = z
                if z > z_max:
                    z_max = z
        coverage = 0.0 if total == 0 else 100.0 * valid_count / total
        print(f"Registered depth map resolution: {texture_depth.width()} x {texture_depth.height()}")
        print(f"Valid pixels: {valid_count} / {total} ({coverage:.2f}%)")
        if valid_count > 0:
            print(f"Texture-camera Z range: [{z_min}, {z_max}]")

    @staticmethod
    def _check_status(status, success_message: str = "") -> bool:
        show_error(status, success_message)
        return status.is_ok()

    def align_depth_map_with_color_image(self) -> bool:
        frame_all = Frame2DAnd3D()
        if not self._check_status(self.camera.capture_2d_and_3d(frame_all)):
            return False
        color = frame_all.frame_2d().get_color_image()
        depth = frame_all.frame_3d().get_depth_map()
        if color.is_empty() or depth.is_empty():
            print("The obtained data is empty. The program is terminated.")
            return False

        intrinsics = CameraIntrinsics()
        if not self._check_status(self.camera.get_camera_intrinsics(intrinsics)):
            return False

        end_to_end_start = time.perf_counter()
        registration_start = time.perf_counter()
        texture_depth = DepthMap()
        if not self._check_status(register_depth_map_to_texture(
                depth, Size(color.width(), color.height()), intrinsics, texture_depth,
                1, CoordinateUnit_Millimeter)):
            return False
        registration_end = time.perf_counter()
        self._print_registered_depth_stats(texture_depth)

        point_cloud_start = time.perf_counter()
        textured_point_cloud = TexturedPointCloud()
        if not self._check_status(get_textured_point_cloud_from_texture_depth(
                texture_depth, color, intrinsics, textured_point_cloud,
                TextureDepthPointCloudFrame_DepthCamera, CoordinateUnit_Millimeter)):
            return False
        point_cloud_end = time.perf_counter()

        print(f"Depth registration time: {(registration_end - registration_start) * 1000:.3f} ms")
        print(f"Textured point cloud generation time: "
              f"{(point_cloud_end - point_cloud_start) * 1000:.3f} ms")
        print(f"Registration end-to-end time: "
              f"{(point_cloud_end - end_to_end_start) * 1000:.3f} ms")

        point_cloud_file = os.path.abspath("DepthRegisteredTexturedPointCloud.ply")
        success_message = "Save the depth-registered textured point cloud to file: " + point_cloud_file
        return self._check_status(
            Frame2DAnd3D.save_point_cloud(
                textured_point_cloud, FileFormat_PLY, point_cloud_file, True,
                CoordinateUnit_Millimeter),
            success_message)

    def main(self) -> int:
        if not find_and_connect(self.camera):
            return 1
        try:
            if not confirm_capture_3d():
                return 0
            return 0 if self.align_depth_map_with_color_image() else 1
        finally:
            self.camera.disconnect()
            print("Disconnected from the camera successfully.")


if __name__ == '__main__':
    a = AlignDepthMapWithColorImage()
    raise SystemExit(a.main())
