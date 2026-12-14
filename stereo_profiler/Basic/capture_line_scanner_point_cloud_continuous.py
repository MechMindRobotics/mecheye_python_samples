# With this sample, you can continuously acquire and save the untextured point clouds of a swing
# line scanner. The "AcquisitionMode" parameter is set to "Continuous" and the trigger source is
# software: after each software trigger, the sample waits until all data of the current
# acquisition has been received, and then triggers the next acquisition with software again.
from threading import Condition

from mecheye.shared import *
from mecheye.line_scanner import *
from mecheye.line_scanner_utils import *

condition = Condition()

# Number of acquisitions to perform in this sample
ACQUISITION_COUNT = 3


class CustomAcquisitionCallback(AcquisitionCallbackBase):
    def __init__(self):
        AcquisitionCallbackBase.__init__(self)
        self.frame = FrameData()
        self.frame_arrived = False

    def run(self, frame):
        # Make a C++ copy of the frame (increments the internal handle reference) so
        # the data stays valid after the callback returns.
        with condition:
            if frame.is_scan_complete():
                self.frame = FrameData(frame)
                self.frame_arrived = True
                condition.notify_all()

    def reset(self):
        with condition:
            self.frame = FrameData()
            self.frame_arrived = False


def restore_modified_parameters(user_set, original_acquisition_mode,
                                original_trigger_source):
    show_error(user_set.set_enum_value("AcquisitionMode", original_acquisition_mode))
    show_error(user_set.set_enum_value("TriggerSource", original_trigger_source))


class CaptureLineScannerPointCloudContinuous(object):
    def __init__(self):
        self.scanner = LineScanner()

    def trigger_once_and_wait_for_frame(self):
        # Reset the state of the previous acquisition
        self.callback.reset()

        # Call trigger_software() to start one round of data acquisition
        status = self.scanner.trigger_software()
        if not status.is_ok():
            show_error(status)
            return None

        # Wait until all data of this acquisition is received or timeout.
        with condition:
            acquired = condition.wait_for(
                lambda: self.callback.frame_arrived, timeout=60)
            if not acquired:
                print("Timed out waiting for the acquisition to complete.")
                return None
            frame = FrameData(self.callback.frame)

        if frame.is_empty():
            print("The received frame data is empty.")
            show_error(frame.get_error_status())
            return None
        return frame

    def main(self):
        if not find_and_connect(self.scanner):
            return -1

        user_set = self.scanner.current_user_set()
        # Select the 3D-only preset to obtain a LineScannerFrame3D
        show_error(user_set.set_enum_value("WorkMode", "ScanMode"))
        show_error(user_set.set_enum_value("AcquisitionPreset", "Data3D"))

        error, original_acquisition_mode = user_set.get_enum_value_string(
            "AcquisitionMode")
        show_error(error)
        error, original_trigger_source = user_set.get_enum_value_string(
            "TriggerSource")
        show_error(error)

        # Set the acquisition mode to "Continuous"
        show_error(user_set.set_enum_value("AcquisitionMode", "Continuous"))

        # Set the trigger source to software
        show_error(user_set.set_enum_value("TriggerSource", "Software"))

        show_error(user_set.set_int_value("ScanTime", 2000))
        show_error(user_set.set_int_value("ZNear", 1000))
        show_error(user_set.set_int_value("ZFar", 3000))

        # Select whole-frame acquisition: the complete frame of each acquisition is
        # delivered at once
        status = self.scanner.set_whole_acquire()
        if not status.is_ok():
            show_error(status)
            restore_modified_parameters(user_set, original_acquisition_mode,
                                        original_trigger_source)
            self.scanner.disconnect()
            return -1

        # Register the callback function
        self.callback = CustomAcquisitionCallback()
        status = self.scanner.register_acquisition_callback(self.callback)
        if not status.is_ok():
            show_error(status)
            restore_modified_parameters(user_set, original_acquisition_mode,
                                        original_trigger_source)
            self.scanner.disconnect()
            return -1

        # Call start_acquisition() to enter the line scanner into the acquisition ready
        # status. In continuous mode, start_acquisition() is called only once.
        print("Start data acquisition.")
        status = self.scanner.start_acquisition()
        if not status.is_ok():
            show_error(status)
            restore_modified_parameters(user_set, original_acquisition_mode,
                                        original_trigger_source)
            self.scanner.disconnect()
            return -1

        for i in range(ACQUISITION_COUNT):
            print("Acquisition {0} of {1}: trigger with software."
                  .format(i + 1, ACQUISITION_COUNT))

            # Trigger one acquisition and wait until all data has been received
            frame = self.trigger_once_and_wait_for_frame()
            if frame is None:
                print("Stop data acquisition.")
                show_error(self.scanner.stop_acquisition())
                restore_modified_parameters(user_set, original_acquisition_mode,
                                            original_trigger_source)
                self.scanner.disconnect()
                return -1

            frame_3d = frame.get_frame_3d()
            if frame_3d is None or frame_3d.is_empty():
                print("The captured 3D frame is empty.")
                continue

            point_cloud_file = "PointCloud_" + str(i + 1) + ".ply"
            show_error(frame_3d.save_untextured_aligned_point_cloud(
                FileFormat_PLY, point_cloud_file),
                "Capture and save the untextured point cloud: " + point_cloud_file)

        print("Stop data acquisition.")
        status = self.scanner.stop_acquisition()
        if not status.is_ok():
            show_error(status)

        # Restore the persistent parameters modified by this sample
        restore_modified_parameters(user_set, original_acquisition_mode,
                                    original_trigger_source)

        # Disconnect from the line scanner
        self.scanner.disconnect()
        print("Disconnected from the line scanner successfully.")
        return 0


if __name__ == '__main__':
    a = CaptureLineScannerPointCloudContinuous()
    a.main()
