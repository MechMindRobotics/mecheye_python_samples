# With this sample, you can obtain and print the line scanner information, such as model,
# serial number, firmware version, and temperatures.
from mecheye.shared import *
from mecheye.line_scanner import *
from mecheye.line_scanner_utils import *


class PrintLineScannerInfo(object):
    def __init__(self):
        self.scanner = LineScanner()

    def main(self):
        if not find_and_connect(self.scanner):
            return -1

        error, scanner_info = self.scanner.get_line_scanner_info()
        show_error(error)
        print_line_scanner_info(scanner_info)

        temperature = LineScannerTemperature()
        show_error(self.scanner.get_temperature(temperature))
        print_line_scanner_temperature(temperature)

        self.scanner.disconnect()
        print("Disconnected from the line scanner successfully.")
        return 0


if __name__ == '__main__':
    a = PrintLineScannerInfo()
    a.main()
