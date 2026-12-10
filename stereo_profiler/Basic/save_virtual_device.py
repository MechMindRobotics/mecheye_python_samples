# With this sample, you can save the virtual device file of a line scanner.
# Note: The virtual device file can be opened with Mech-Eye Viewer.
from mecheye.shared import *
from mecheye.line_scanner import *
from mecheye.line_scanner_utils import *


class SaveLineScannerVirtualDevice(object):
    def __init__(self):
        self.scanner = LineScanner()

    def main(self):
        if not find_and_connect(self.scanner):
            return -1

        print("Start saving the virtual device file. This may take up to a few minutes.")
        # Enter the name for the virtual device file. Please ensure that the file name is encoded
        # in UTF-8 format. You can add a path before the name to specify the path for saving the
        # file.
        virtual_file = "LineScanner.mraw"
        show_error(self.scanner.save_virtual_device_file(virtual_file),
                   "The virtual device file has been saved.")

        self.scanner.disconnect()
        print("Disconnected from the line scanner successfully.")
        return 0


if __name__ == '__main__':
    a = SaveLineScannerVirtualDevice()
    a.main()
