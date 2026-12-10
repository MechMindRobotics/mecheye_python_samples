# With this sample, you can obtain and save the untextured point cloud of a swing line scanner.
# A callback function is registered to receive the frame at once.
from time import sleep
from multiprocessing import Lock

from mecheye.shared import *
from mecheye.line_scanner import *
from mecheye.line_scanner_utils import *

mutex = Lock()


class CustomAcquisitionCallback(AcquisitionCallbackBase):
    def __init__(self):
        AcquisitionCallbackBase.__init__(self)
        self.frame = FrameData()

    def run(self, frame):
        # Make a C++ copy of the frame (increments the internal handle reference) so
        # the data stays valid after the callback returns.
        mutex.acquire()
        self.frame = FrameData(frame)
        mutex.release()


class CaptureLineScannerPointCloud(object):
    def __init__(self):
        self.scanner = LineScanner()

    def acquire_frame_using_callback(self) -> bool:
        # Register the callback function
        self.callback = CustomAcquisitionCallback()
        status = self.scanner.register_acquisition_callback(self.callback)
        if not status.is_ok():
            show_error(status)
            return False

        # Call start_acquisition() to enter the line scanner into the acquisition ready status
        print("Start data acquisition.")
        status = self.scanner.start_acquisition()
        if not status.is_ok():
            show_error(status)
            return False

        # Call trigger_software() to start the data acquisition
        status = self.scanner.trigger_software()
        if not status.is_ok():
            show_error(status)
            return False

        # Wait until the frame data is received
        while True:
            mutex.acquire()
            if self.callback.frame.is_empty():
                mutex.release()
                sleep(0.5)
            else:
                mutex.release()
                break

        print("Stop data acquisition.")
        status = self.scanner.stop_acquisition()
        if not status.is_ok():
            show_error(status)
        return status.is_ok()

    def main(self):
        if not find_and_connect(self.scanner):
            return -1

        user_set = self.scanner.current_user_set()
        # Select the 3D-only preset to obtain a LineScannerFrame3D
        show_error(user_set.set_enum_value("WorkMode", "ScanMode"))
        show_error(user_set.set_enum_value("AcquisitionPreset", "Data3D"))

        show_error(user_set.set_int_value("ScanTime", 2000))
        show_error(user_set.set_int_value("ZNear", 1000))
        show_error(user_set.set_int_value("ZFar", 3000))

        # Select whole-frame acquisition: the complete frame is delivered at once
        status = self.scanner.set_whole_acquire()
        if not status.is_ok():
            show_error(status)
            self.scanner.disconnect()
            return -1

        if not self.acquire_frame_using_callback():
            self.scanner.disconnect()
            return -1

        frame_3d = self.callback.frame.get_frame_3d()
        if frame_3d is None or frame_3d.is_empty():
            print("The captured 3D frame is empty.")
            self.scanner.disconnect()
            return -1

        point_cloud_file = "PointCloud.ply"
        show_error(frame_3d.save_untextured_aligned_point_cloud(
            FileFormat_PLY, point_cloud_file),
            "Capture and save the untextured point cloud: " + point_cloud_file)

        # Convert the untextured point cloud to a numpy array (without copying)
        # and print basic statistics. The array shape is (height, width, 3),
        # and each element is a point in mm; invalid points are NaN.
        point_cloud = frame_3d.get_untextured_aligned_point_cloud().data()
        print("Point cloud converted to a numpy array: shape = {0}, dtype = {1}"
              .format(point_cloud.shape, point_cloud.dtype))
        finite_mask = point_cloud[:, :, 2] == point_cloud[:, :, 2]
        if finite_mask.any():
            valid_points = point_cloud[finite_mask]
            print("Valid points: {0} / {1}".format(len(valid_points),
                                                   point_cloud.shape[0] * point_cloud.shape[1]))
            print("Z range: [{0:.2f}, {1:.2f}] mm".format(valid_points[:, 2].min(),
                                                          valid_points[:, 2].max()))

        # Disconnect from the line scanner
        self.scanner.disconnect()
        print("Disconnected from the line scanner successfully.")
        return 0


if __name__ == '__main__':
    a = CaptureLineScannerPointCloud()
    a.main()
