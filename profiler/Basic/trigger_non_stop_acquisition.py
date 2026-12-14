# With this sample, you can acquire profile data triggered non-stop with software, and save the resulting intensity images and depth maps.

from mecheye.shared import *
from mecheye.profiler import *
from mecheye.profiler_utils import *
import cv2
import numpy as np
from time import sleep
from multiprocessing import Lock

mutex = Lock()
kRetrieveFrameCount = 3


class CustomAcquisitionCallback(AcquisitionCallbackBase):
    def __init__(self, width):
        AcquisitionCallbackBase.__init__(self)
        self.callback_counter = 0

    def run(self, batch: ProfileBatch):
        mutex.acquire()
        if self.callback_counter >= kRetrieveFrameCount:
            mutex.release()
            return
        status = batch.get_error_status()
        if not status.is_ok():
            print("Callback batch data with error:")
            show_error(status)
        if batch.check_flag(ProfileBatch.BatchFlag_Incomplete):
            print("Part of the batch's data is lost, the number of valid profiles is:",
                  batch.valid_height())
        print("Save the depth map and intensity image.")
        cv2.imwrite("DepthMap_" + str(self.callback_counter) +
                    ".tiff", batch.get_depth_map().data())
        cv2.imwrite("IntensityImage_" + str(self.callback_counter) +
                    ".png", batch.get_intensity_image().data())
        self.callback_counter = self.callback_counter + 1
        mutex.release()


class TriggerNonStopAcquisition(object):
    def __init__(self):
        self.profiler = Profiler()

    def set_parameters(self):
        self.user_set = self.profiler.current_user_set()
        if not hasattr(self, "profiler_type"):
            self.profiler_type = get_profiler_type_or_raise(self.profiler)
            self.params = get_profiler_params(self.profiler_type)

        # Set the "Data Acquisition Method" parameter to "Nonstop"
        if is_split_type_profiler(self.profiler_type):
            show_error(self.user_set.set_enum_value(
                DataAcquisitionMethod.name, DataAcquisitionMethod.Value_Nonstop))
        else:
            # Set AcquisitionMode to Continuous and DataAcquisitionMethod to
            # MultiFramePerPulse for non-stop acquisition
            show_error(self.user_set.set_enum_value(
                "AcquisitionMode", "Continuous"))
            show_error(self.user_set.set_enum_value(
                "DataAcquisitionMethod", "MultiFramePerPulse"))

        # # Set the "Data Acquisition Trigger Source" parameter to "Software"
        # show_error(self.user_set.set_enum_value(
        #     DataAcquisitionTriggerSource.name, DataAcquisitionTriggerSource.Value_Software))

        # # Set the "Line Scan Trigger Source" parameter to "Fixed rate"
        # show_error(self.user_set.set_enum_value(
        #     LineScanTriggerSource.name, LineScanTriggerSource.Value_FixedRate))
        # # Set the " Software Trigger Rate" to 1000 Hz
        # show_error(self.user_set.set_float_value(
        #     SoftwareTriggerRate.name, 1000))

        error, self.data_width = self.user_set.get_int_value(
            self.params.data_points_parameter_name)
        show_error(error)

        error, data_acquisition_trigger_source = self.user_set.get_enum_value(
            self.params.trigger_source_parameter_name)
        show_error(error)
        self.is_software_trigger = data_acquisition_trigger_source == 0

    def acquire_profile_data_using_callback(self) -> bool:
        self.callback = CustomAcquisitionCallback(self.data_width)
        if hasattr(self.callback, "__disown__"):
            self.callback = self.callback.__disown__()

        # Register the callback function
        status = self.profiler.register_acquisition_callback(
            self.callback)
        if not status.is_ok():
            show_error(status)
            return False

        # Call the start_acquisition to take the laser profiler into the acquisition ready status
        print("Start data acquisition")
        _st, _pt = self.profiler.get_profiler_type()
        if _st.is_ok() and is_aio_profiler(_pt):
            self.profiler.current_user_set().set_enum_value('WorkMode', 'ScanMode')
        status = self.profiler.start_acquisition()
        if not status.is_ok():
            show_error(status)
            return False

        if self.is_software_trigger:
            status = self.profiler.trigger_software()
            if not status.is_ok():
                show_error(status)
                return False

        while True:
            mutex.acquire()
            if self.callback.callback_counter < kRetrieveFrameCount:
                mutex.release()
                sleep(0.5)
            else:
                mutex.release()
                break

        print("Stop data acquisition.")
        status = self.profiler.stop_acquisition()
        if not status.is_ok():
            show_error(status)
        return status.is_ok()

    def main(self):
        if not find_and_connect(self.profiler):
            return -1

        if not confirm_capture():
            return -1

        self.profiler_type = get_profiler_type_or_raise(self.profiler)
        self.params = get_profiler_params(self.profiler_type)
        self.set_parameters()

        # Acquire the profile data using the callback function
        if not self.acquire_profile_data_using_callback():
            return -1

        self.profiler.disconnect()
        print("Disconnected from the Mech-Eye Profiler successfully")
        return 0


if __name__ == '__main__':
    a = TriggerNonStopAcquisition()
    a.main()
