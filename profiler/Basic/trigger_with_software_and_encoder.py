from mecheye.shared import *
from mecheye.profiler import *
from mecheye.profiler_utils import *
import cv2
import numpy as np
from time import sleep
from multiprocessing import Lock

mutex = Lock()


class CustomAcquisitionCallback(AcquisitionCallbackBase):
    def __init__(self, width):
        AcquisitionCallbackBase.__init__(self)
        self.profile_batch = ProfileBatch(width)

    def run(self, batch):
        mutex.acquire()
        if (not batch.get_error_status().is_ok()):
            print("Error occurred during data acquisition.")
            show_error(batch.get_error_status())
        self.profile_batch.append(batch)
        mutex.release()


class TriggerWithSoftwareAndEncoder(object):
    def __init__(self):
        self.profiler = Profiler()

    def set_timed_exposure(self, exposure_time: int):
        # Set the exposure mode to timed
        show_error(self.user_set.set_enum_value(
            ExposureMode.name, "Timed"))

        # Set the exposure time to {exposure_time} μs
        show_error(self.user_set.set_int_value(
            ExposureTime.name, exposure_time))

    def set_hdr_exposure(self, exposure_time: int, proportion1: float, proportion2: float, first_threshold: float, second_threshold: float):
        # Set the "Exposure Mode" parameter to "HDR"
        show_error(self.user_set.set_enum_value(
            ExposureMode.name, ExposureMode.Value_HDR))

        # Set the total exposure time to {exposure_time} μs
        show_error(self.user_set.set_int_value(
            ExposureTime.name, exposure_time))

        # Set the proportion of the first exposure phase to {proportion1}%
        show_error(self.user_set.set_float_value(
            HdrExposureTimeProportion1.name, proportion1))

        # Set the proportion of the first + second exposure phases to {proportion2}% (that is, the
        # second exposure phase occupies {proportion2 - proportion1}%, and the third exposure phase
        # occupies {100 - proportion2}% of the total exposure time)
        show_error(self.user_set.set_float_value(
            HdrExposureTimeProportion2.name, proportion2))

        # Set the first threshold to {first_threshold}. This limits the maximum grayscale value to
        # {first_threshold} after the first exposure phase is completed.
        show_error(self.user_set.set_float_value(
            HdrFirstThreshold.name, first_threshold))

        # Set the second threshold to {second_threshold}. This limits the maximum grayscale value to
        # {second_threshold} after the second exposure phase is completed.
        show_error(self.user_set.set_float_value(
            HdrSecondThreshold.name, second_threshold))

    def set_encoder_trigger(self, trigger_direction: int, trigger_signal_counting_mode: int, trigger_interval: int):
        set_encoder_trigger(
            self.user_set, self.params, trigger_direction, trigger_signal_counting_mode,
            trigger_interval, self.profiler_type)

    def set_parameters(self):
        self.user_set = self.profiler.current_user_set()
        if not hasattr(self, "profiler_type"):
            self.profiler_type = get_profiler_type_or_raise(self.profiler)
            self.params = get_profiler_params(self.profiler_type)

        set_aio_work_mode(self.user_set, self.profiler_type, "PreviewMode")
        # Set the exposure mode to timed
        # Set the exposure time to 100 μs
        self.set_timed_exposure(100)

        """
        You can also use the HDR exposure mode, in which the laser profiler exposes in three phases
        while acquiring one profile. In this mode, you need to set the total exposure time, the
        proportions of the three exposure phases, as well as the two thresholds of grayscale values. The
        code for setting the relevant parameters for the HDR exposure mode is given in the following
        comments.
        """
        # # Set the "Exposure Mode" parameter to "HDR"
        # # Set the total exposure time to 100 μs
        # # Set the proportion of the first exposure phase to 40%
        # # Set the proportion of the first + second exposure phases to 80% (that is, the second
        # # exposure phase occupies 40%, and the third exposure phase occupies 20% of the total
        # # exposure
        # # Set the first threshold to 10. This limits the maximum grayscale value to 10 after the
        # # first exposure phase is completed.
        # # Set the second threshold to 60. This limits the maximum grayscale value to 60 after the
        # # second exposure phase is completed.
        # if is_split_type_profiler(self.profiler_type):
        #     self.set_hdr_exposure(100, 40, 80, 10, 60)
        # else:
        #     # AIO HDR uses its own preset controls, not split-type HDR proportions.
        #     show_error(self.user_set.set_enum_value("ExposureMode", "HDR"))
        #     show_error(self.user_set.set_int_value("ExposureTime", 100))
        #     show_error(self.user_set.set_enum_value("MultiSlopeMode", "Preset1"))

        # # Enable outlier removal and adjust the outlier removal intensity.
        # # Set the "EnableOutlierRemoval" parameter to true
        # show_error(self.user_set.set_bool_value(EnableOutlierRemoval.name,True))
        # # Set the "OutlierRemovalIntensity" parameter to "VeryLow"
        # show_error(self.user_set.set_enum_value(OutlierRemovalIntensity.name,OutlierRemovalIntensity.Value_VeryLow))

        set_profile_extraction_parameters(
            self.user_set, self.params, self.profiler_type)

        set_aio_work_mode(self.user_set, self.profiler_type, "ScanMode")
        show_error(self.user_set.set_enum_value(
            self.params.trigger_source_parameter_name, "Software"))

        # Set the "Line Scan Trigger Source" parameter to "Encoder"
        # Set the (encoder) "Trigger Direction" parameter to "Both"
        # Set the (encoder) "Trigger Signal Counting Mode" parameter to "1×"
        # Set the (encoder) "Trigger Interval" parameter to 10
        encoder_direction = "Both" if is_split_type_profiler(self.profiler_type) else "Motion"
        self.set_encoder_trigger(encoder_direction, "Multiple_1", 10)

        # Set the "Scan Line Count" parameter (the number of lines to be scanned) to 1600
        show_error(self.user_set.set_int_value(
            self.params.line_count_parameter_name, 1600))

        error, self.data_width = self.user_set.get_int_value(
            self.params.data_points_parameter_name)
        show_error(error)

        error, self.capture_line_count = self.user_set.get_int_value(
            self.params.line_count_parameter_name)
        show_error(error)

        error, data_acquisition_trigger_source = self.user_set.get_enum_value(
            self.params.trigger_source_parameter_name)
        show_error(error)
        self.is_software_trigger = data_acquisition_trigger_source == 0

    def acquire_profile_data(self) -> bool:
        """
        Call start_acquisition() to enter the laser profiler into the acquisition ready status, and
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
                sleep(0.2)
            else:
                show_error(status)
                return False

        print("Stop data acquisition.")
        status = self.profiler.stop_acquisition()
        if not status.is_ok():
            show_error(status)
        return status.is_ok()

    def acquire_profile_data_using_callback(self) -> bool:
        self.profile_batch.clear()

        # Set a large CallbackRetrievalTimeout
        set_callback_retrieval_timeout_if_supported(self.user_set, self.params)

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
            if self.callback.profile_batch.is_empty():
                mutex.release()
                sleep(0.5)
            else:
                mutex.release()
                break

        print("Stop data acquisition.")
        status = self.profiler.stop_acquisition()
        if not status.is_ok():
            show_error(status)
        self.profile_batch.append(self.callback.profile_batch)
        return True

    def save_depth_and_intensity(self, depth_file_name, intensity_file_name):
        cv2.imwrite(depth_file_name,
                    self.profile_batch.get_depth_map().data())
        cv2.imwrite(intensity_file_name,
                    self.profile_batch.get_intensity_image().data())

    def main(self):
        if not find_and_connect(self.profiler):
            return -1

        if not confirm_capture():
            return -1

        self.profiler_type = get_profiler_type_or_raise(self.profiler)
        self.params = get_profiler_params(self.profiler_type)
        self.set_parameters()

        self.profile_batch = ProfileBatch(self.data_width)

        # Split-type profilers acquire data without callback; AIO profilers use callback.
        if not capture_profile_data(
                self.profiler, self.profile_batch, self.capture_line_count, self.data_width,
                self.is_software_trigger, self.profiler_type, self.user_set, self.params):
            return -1

        # # Acquire the profile data using the callback function
        # if not self.acquire_profile_data_using_callback():
            # return -1

        if self.profile_batch.check_flag(ProfileBatch.BatchFlag_Incomplete):
            print("Part of the batch's data is lost, the number of valid profiles is:",
                  self.profile_batch.valid_height())

        print("Save the depth map and intensity image")
        self.save_depth_and_intensity("depth.tiff", "intensity.png")
        save_point_cloud(profile_batch=self.profile_batch, user_set=self.user_set,
                         save_ply=True, save_csv=True, is_organized=True,
                         profiler_type=self.profiler_type)

        # # Uncomment the following line to save a virtual device file using the ProfileBatch acquired.
        # self.profiler.save_virtual_device_file(self.profile_batch, "test.mraw")

        self.profiler.disconnect()
        print("Disconnected from the Mech-Eye Profiler successfully")
        return 0


if __name__ == '__main__':
    a = TriggerWithSoftwareAndEncoder()
    a.main()
