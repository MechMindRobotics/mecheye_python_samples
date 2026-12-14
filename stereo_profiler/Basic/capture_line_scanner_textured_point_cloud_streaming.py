# With this sample, you can obtain and save the textured point cloud of a swing line scanner
# using streaming acquisition. The acquired data is delivered in incremental batches via a
# registered callback, and the final batch (marked as the complete data) carries the full result.
from threading import Condition

from mecheye.shared import *
from mecheye.line_scanner import *
from mecheye.line_scanner_utils import *


class AcquisitionContext(object):
    """Context shared between the main thread and the acquisition callback."""

    def __init__(self):
        self.condition = Condition()
        self.finished = False
        self.batch_count = 0
        self.final_frame = FrameData()


class CustomAcquisitionCallback(AcquisitionCallbackBase):
    def __init__(self, context: AcquisitionContext):
        AcquisitionCallbackBase.__init__(self)
        self.context = context

    def run(self, frame):
        # The batch that reports complete data carries the full result of the
        # acquisition and is stored for later use.
        with self.context.condition:
            self.context.batch_count += 1
            if frame.is_scan_complete():
                # Make a C++ copy of the frame (increments the internal handle
                # reference) so the data stays valid after the callback returns.
                self.context.final_frame = FrameData(frame)
                self.context.finished = True
                self.context.condition.notify_all()
                if frame.get_error_status().is_ok():
                    print("Received the complete data (batch {0}).".format(
                        self.context.batch_count))
                else:
                    print("Warning: this scan has finished and all data has been returned, "
                          "but the data may be incomplete.")
            else:
                print("Received incremental batch {0}.".format(self.context.batch_count))


class CaptureLineScannerTexturedPointCloudStreaming(object):
    def __init__(self):
        self.scanner = LineScanner()

    def acquire_frame_using_streaming_callback(self, context: AcquisitionContext) -> bool:
        # Register the callback function
        self.callback = CustomAcquisitionCallback(context)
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

        # Wait until the complete data is received or timeout.
        with context.condition:
            acquired = context.condition.wait_for(
                lambda: context.finished, timeout=60)
            if not acquired:
                print("Timed out waiting for the acquisition to complete.")

        print("Stop data acquisition.")
        status = self.scanner.stop_acquisition()
        if not status.is_ok():
            show_error(status)
        return acquired and status.is_ok()

    def main(self):
        if not find_and_connect(self.scanner):
            return -1

        user_set = self.scanner.current_user_set()
        # Select the preset that produces both 2D texture and 3D data
        show_error(user_set.set_enum_value("WorkMode", "ScanMode"))
        show_error(user_set.set_enum_value("AcquisitionPreset", "Data3DWithTexture"))

        show_error(user_set.set_int_value("ScanTime", 2000))
        show_error(user_set.set_int_value("ZNear", 1000))
        show_error(user_set.set_int_value("ZFar", 3000))

        # Select streaming acquisition: incremental batches are delivered via the callback,
        # and the final batch is marked as the complete data of the acquisition.
        status = self.scanner.set_streaming_acquire()
        if not status.is_ok():
            show_error(status)
            self.scanner.disconnect()
            return -1

        context = AcquisitionContext()
        if not self.acquire_frame_using_streaming_callback(context):
            self.scanner.disconnect()
            return -1

        frame_2d_and_3d = context.final_frame.get_frame_2d_and_3d()
        if frame_2d_and_3d is None or frame_2d_and_3d.is_empty():
            print("The captured 2D and 3D frame is empty.")
            self.scanner.disconnect()
            return -1

        textured_point_cloud_file = "TexturedPointCloud.ply"
        show_error(frame_2d_and_3d.save_textured_aligned_point_cloud(
            FileFormat_PLY, textured_point_cloud_file),
            "Capture and save the textured point cloud: " + textured_point_cloud_file)

        # Disconnect from the line scanner
        self.scanner.disconnect()
        print("Disconnected from the line scanner successfully.")
        return 0


if __name__ == '__main__':
    a = CaptureLineScannerTexturedPointCloudStreaming()
    a.main()
