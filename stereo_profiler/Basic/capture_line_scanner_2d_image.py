# With this sample, you can obtain and save the 2D image of a swing line scanner.
# A callback function is registered to receive the frame at once.
from time import sleep
from multiprocessing import Lock

import cv2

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


class CaptureLineScanner2DImage(object):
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
        # TextureOnly preset: the swing line scanner returns a texture 2D image
        show_error(user_set.set_enum_value("WorkMode", "ScanMode"))
        show_error(user_set.set_enum_value("AcquisitionPreset", "TextureOnly"))

        if not self.acquire_frame_using_callback():
            self.scanner.disconnect()
            return -1

        frame_2d = self.callback.frame.get_frame_2d()
        if frame_2d is None or frame_2d.is_empty():
            print("The captured 2D frame is empty.")
            self.scanner.disconnect()
            return -1

        image_file = "2DImage.png"

        if frame_2d.color_type() == ColorTypeOf2DCamera_Monochrome:
            gray_image = frame_2d.get_gray_scale_image()
            cv2.imwrite(image_file, gray_image.data())
            print("Capture and save the 2D image: " + image_file)
        elif frame_2d.color_type() == ColorTypeOf2DCamera_Color:
            color_image = frame_2d.get_color_image()
            cv2.imwrite(image_file, color_image.data())
            print("Capture and save the 2D image: " + image_file)
        else:
            print("Unknown 2D image color type.")
            self.scanner.disconnect()
            return -1

        # Disconnect from the line scanner
        self.scanner.disconnect()
        print("Disconnected from the line scanner successfully.")
        return 0


if __name__ == '__main__':
    a = CaptureLineScanner2DImage()
    a.main()
