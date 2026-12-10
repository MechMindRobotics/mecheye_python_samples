# With this sample, you can define and register the callback function for monitoring
# line scanner events, including device disconnection and event payload changes.
from datetime import datetime
from time import sleep

from mecheye.shared import *
from mecheye.line_scanner import *
from mecheye.line_scanner_utils import *


def print_payload(payload):
    for member in payload:
        if member.type == PayloadMember.Type__UInt32:
            print("\t{0} : {1}".format(member.name, member.value.uint_32value))
        elif member.type == PayloadMember.Type__Int32:
            print("\t{0} : {1}".format(member.name, member.value.int_32value))
        elif member.type == PayloadMember.Type__Int64:
            print("\t{0} : {1}".format(member.name, member.value.int_64value))
        elif member.type == PayloadMember.Type__Float:
            print("\t{0} : {1}".format(member.name, member.value.float_value))
        elif member.type == PayloadMember.Type__Double:
            print("\t{0} : {1}".format(member.name, member.value.double_value))
        elif member.type == PayloadMember.Type__Bool:
            print("\t{0} : {1}".format(member.name, member.value.bool_value))
        elif member.type == PayloadMember.Type__String:
            print("\t{0} : {1}".format(member.name, member.value.string_value))


class CustomEventCallback(EventCallbackBase):
    def __init__(self, scanner: LineScanner):
        EventCallbackBase.__init__(self)
        self.scanner = scanner
        self.disconnected = False

    def process_event(self, event_data, extra_payload):
        print("A line scanner event has occurred.")
        print("\tEvent ID: {0}".format(event_data.event_id))
        print("\tEvent Name: {0}".format(event_data.event_name))
        print("\tTimestamp: {0}".format(
            datetime.fromtimestamp(event_data.timestamp / 1000)))
        print("\tFrame ID: {0}".format(event_data.frame_id))

        # Event 0x0001 indicates that the line scanner has been disconnected.
        if event_data.event_id == 0x0001:
            self.disconnected = True
            self.scanner.disconnect()

        if extra_payload is None:
            return
        print_payload(extra_payload)


class RegisterLineScannerEvent(object):
    def __init__(self):
        self.scanner = LineScanner()

    def main(self):
        if not find_and_connect(self.scanner):
            return -1

        show_error(self.scanner.set_heartbeat_interval(2000))

        self.supported_events = EventInfos()
        get_events_status = LineScannerEvent.get_supported_events(
            self.scanner, self.supported_events)
        show_error(get_events_status)
        if not get_events_status.is_ok():
            self.scanner.disconnect()
            return -1

        self.callback = CustomEventCallback(self.scanner)

        print("\nEvents supported by this line scanner")
        for event_info in self.supported_events:
            print()
            print("{0} : {1}".format(event_info.event_name, event_info.event_id))
            print("Register the callback function for the event {0}:".format(
                event_info.event_name))
            show_error(LineScannerEvent.register_line_scanner_event_callback(
                self.scanner, event_info.event_id, self.callback))
        print()

        print("The program pauses for 20 seconds so you can trigger line scanner events.")
        sleep(20)

        if not self.callback.disconnected:
            for event_info in self.supported_events:
                print("Unregister the callback function for the event: {0}".format(
                    event_info.event_name))
                show_error(LineScannerEvent.unregister_line_scanner_event_callback(
                    self.scanner, event_info.event_id))
            self.scanner.disconnect()

        print("Disconnected from the line scanner successfully.")
        return 0


if __name__ == '__main__':
    a = RegisterLineScannerEvent()
    a.main()
