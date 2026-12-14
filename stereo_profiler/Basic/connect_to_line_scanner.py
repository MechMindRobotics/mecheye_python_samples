# With this sample, you can connect to a line scanner.
from mecheye.shared import *
from mecheye.line_scanner import *
from mecheye.line_scanner_utils import *


class ConnectToLineScanner(object):
    def __init__(self):
        self.scanner = LineScanner()

    def main(self):
        print("Discovering all available line scanners...")
        scanner_info_list = LineScanner.discover_line_scanners()

        if len(scanner_info_list) == 0:
            print("No line scanners found.")
            return -1

        # Display the information of all available line scanners.
        for i in range(len(scanner_info_list)):
            print("Line scanner index: {0}".format(i))
            print_line_scanner_info(scanner_info_list[i])

        print("Please enter the index of the line scanner that you want to connect: ")
        input_index = 0

        # Enter the index of the line scanner to be connected and check if the index is valid.
        while True:
            input_index = input()
            if input_index.isdigit() and 0 <= int(input_index) < len(scanner_info_list):
                input_index = int(input_index)
                break
            print("Input invalid! Please enter the index of the line scanner that you want to "
                  "connect: ")

        show_error(self.scanner.connect(scanner_info_list[input_index]),
                   "Connected to the line scanner successfully.")

        self.scanner.disconnect()
        print("Disconnected from the line scanner successfully.")
        return 0


if __name__ == '__main__':
    a = ConnectToLineScanner()
    a.main()
