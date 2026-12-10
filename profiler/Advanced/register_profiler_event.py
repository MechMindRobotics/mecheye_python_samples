# With this sample, you can define and register the callback function for monitoring the profiler connection status.
import time
from datetime import datetime

from mecheye.shared import *
from mecheye.profiler import *
from mecheye.profiler_utils import *


# Define the callback class for handling the events
class CustomCallback(EventCallbackBase):
    def __init__(self):
        super().__init__()

    def process_event(self, event_data: EventData, extra_payload: Payload):
        print("A profiler event has occurred.")
        print("\tEvent ID: {0}".format(event_data.event_id))
        print("\tEvent Name: {0}".format(event_data.event_name))
        print("\tTimestamp: {0}".format(
            datetime.fromtimestamp(event_data.timestamp / 1000)))
        for member in extra_payload:
            if member.type == PayloadMember.Type__UInt32:
                print("\t{0} : {1}".format(
                    member.name, member.value.uint_32value))
            elif member.type == PayloadMember.Type__Int32:
                print("\t{0} : {1}".format(
                    member.name, member.value.int_32value))
            elif member.type == PayloadMember.Type__Int64:
                print("\t{0} : {1}".format(
                    member.name, member.value.int_64value))
            elif member.type == PayloadMember.Type__Float:
                print("\t{0} : {1}".format(
                    member.name, member.value.float_value))
            elif member.type == PayloadMember.Type__Double:
                print("\t{0} : {1}".format(
                    member.name, member.value.double_value))
            elif member.type == PayloadMember.Type__Bool:
                print("\t{0} : {1}".format(
                    member.name, member.value.bool_value))
            elif member.type == PayloadMember.Type__String:
                print("\t{0} : {1}".format(
                    member.name, member.value.string_value))


class RegisterProfilerEvent(object):
    def __init__(self):
        self.profiler = Profiler()

    def register_events(self):
        self.supported_events = EventInfos()
        show_error(ProfilerEvent.get_supported_events(
            self.profiler, self.supported_events))
        self.profiler_event = ProfilerEvent()
        self.callback = CustomCallback()
        print("\nEvents supported by this profiler")
        for event_info in self.supported_events:
            print()
            print(event_info.event_name, event_info.event_id)
            print("Register the callback function for the event ",
                  event_info.event_name)
            show_error(self.profiler_event.register_profiler_event_callback(
                self.profiler, event_info.event_id, self.callback))
        print()

    def get_parameters(self):
        self.user_set = self.profiler.current_user_set()
        if not hasattr(self, "profiler_type"):
            self.profiler_type = get_profiler_type_or_raise(self.profiler)
            self.params = get_profiler_params(self.profiler_type)

        # Get the number of data points in each profile
        error, self.data_width = self.user_set.get_int_value(
            self.params.data_points_parameter_name)
        show_error(error)

        # Ge the current value of the "Scan Line Count" parameter
        error, self.capture_line_count = self.user_set.get_int_value(
            self.params.line_count_parameter_name)
        show_error(error)

        error, data_acquisition_trigger_source = self.user_set.get_enum_value(
            self.params.trigger_source_parameter_name)
        show_error(error)
        self.is_software_trigger = data_acquisition_trigger_source == 0

    def acquire_profile_data(self) -> bool:
        """
        Call start_acquisition() to set the laser profiler to the acquisition-ready status, and
        then call trigger_software() to start the data acquisition (triggered by software).
        """
        print("Start data acquisition.")
        _st, _pt = self.profiler.get_profiler_type()
        if _st.is_ok() and is_aio_profiler(_pt):
            self.profiler.current_user_set().set_enum_value('WorkMode', 'ScanMode')
        status = self.profiler.start_acquisition()
        if not status.is_ok():
            show_error(status)
            return False

        if self.is_software_trigger:
            status = self.profiler.trigger_software()
            if (not status.is_ok()):
                show_error(status)
                return False

        self.profile_batch.clear()
        self.profile_batch.reserve(self.capture_line_count)

        while self.profile_batch.height() < self.capture_line_count:
            # Retrieve the profile data
            batch = ProfileBatch(self.data_width)
            status = self.profiler.retrieve_batch_data(batch)
            if status.is_ok():
                self.profile_batch.append(batch)
                time.sleep(0.2)
            else:
                show_error(status)
                return False

        print("Stop data acquisition.")
        status = self.profiler.stop_acquisition()
        if not status.is_ok():
            show_error(status)
        return status.is_ok()

    def main(self):
        if not find_and_connect(self.profiler):
            return

        # Set the heartbeat timeout to 2 seconds for the disconnect event.
        show_error(self.profiler.set_heartbeat_interval(2000))

        self.register_events()

        # The program pauses for 20 seconds to allow the user to test if the profiler disconnection
        # event works properly. If the network cable is unplugged, the disconnection will be detected
        # and the callback function will be triggered.
        print("Wait for 20 seconds for disconnect event.")
        time.sleep(20)

        if not confirm_capture():
            self.profiler.disconnect()
            return -1

        self.profiler_type = get_profiler_type_or_raise(self.profiler)
        self.params = get_profiler_params(self.profiler_type)
        self.get_parameters()
        self.profile_batch = ProfileBatch(self.data_width)

        # Split-type profilers acquire data without callback; AIO profilers use callback.
        if not capture_profile_data(
                self.profiler, self.profile_batch, self.capture_line_count, self.data_width,
                self.is_software_trigger, self.profiler_type, self.user_set, self.params):
            return -1

        show_error(self.profiler_event.unregister_profiler_event_callback(
            self.profiler, self.supported_events[0].event_id))
        self.profiler.disconnect()
        print("Disconnected from the profiler successfully.")


if __name__ == '__main__':
    a = RegisterProfilerEvent()
    a.main()
