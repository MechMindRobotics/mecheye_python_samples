# With this sample, you can obtain and save 2D images, depth maps and point clouds
# simultaneously from multiple profilers.

import cv2
import multiprocessing
from time import sleep

from mecheye.shared import *
from mecheye.profiler import *
from mecheye.profiler_utils import *


def set_timed_exposure(user_set: UserSet, exposure_time: int):
    # Set the exposure mode to timed
    show_error(user_set.set_enum_value(
        ExposureMode.name, "Timed"))

    # Set the exposure time to {exposure_time} μs
    show_error(user_set.set_int_value(
        ExposureTime.name, exposure_time))


def set_hdr_exposure(user_set: UserSet, exposure_time: int, proportion1: float, proportion2: float, first_threshold: float, second_threshold: float):
    # Set the "Exposure Mode" parameter to "HDR"
    show_error(user_set.set_enum_value(
        ExposureMode.name, ExposureMode.Value_HDR))

    # Set the total exposure time to {exposure_time} μs
    show_error(user_set.set_int_value(
        ExposureTime.name, exposure_time))

    # Set the proportion of the first exposure phase to {proportion1}%
    show_error(user_set.set_float_value(
        HdrExposureTimeProportion1.name, proportion1))

    # Set the proportion of the first + second exposure phases to {proportion2}% (that is, the
    # second exposure phase occupies {proportion2 - proportion1}%, and the third exposure phase
    # occupies {100 - proportion2}% of the total exposure time)
    show_error(user_set.set_float_value(
        HdrExposureTimeProportion2.name, proportion2))

    # Set the first threshold to {first_threshold}. This limits the maximum grayscale value to
    # {first_threshold} after the first exposure phase is completed.
    show_error(user_set.set_float_value(
        HdrFirstThreshold.name, first_threshold))

    # Set the second threshold to {second_threshold}. This limits the maximum grayscale value to
    # {second_threshold} after the second exposure phase is completed.
    show_error(user_set.set_float_value(
        HdrSecondThreshold.name, second_threshold))


def set_parameters(profiler: Profiler):
    user_set = profiler.current_user_set()
    profiler_type = get_profiler_type_or_raise(profiler)
    params = get_profiler_params(profiler_type)
    set_aio_work_mode(user_set, profiler_type, "PreviewMode")
    # Set the exposure mode to timed
    # Set the exposure time to 100 μs
    set_timed_exposure(user_set, 100)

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
    # if is_split_type_profiler(profiler_type):
    #     set_hdr_exposure(user_set, 100, 40, 80, 10, 60)
    # else:
    #     show_error(user_set.set_enum_value("ExposureMode", "HDR"))
    #     show_error(user_set.set_int_value("ExposureTime", 100))
    #     show_error(user_set.set_enum_value("MultiSlopeMode", "Preset1"))

    set_profile_extraction_parameters(user_set, params, profiler_type)

    set_aio_work_mode(user_set, profiler_type, "ScanMode")
    # Set the "Data Acquisition Trigger Source" parameter to "Software"
    show_error(user_set.set_enum_value(
        params.trigger_source_parameter_name, "Software"))

    # # Set the "Data Acquisition Trigger Source" parameter to "External"
    # trigger_source = "External" if is_split_type_profiler(profiler_type) else "Trigger_In"
    # show_error(user_set.set_enum_value(
    #     params.trigger_source_parameter_name, trigger_source))

    # Set the "Line Scan Trigger Source" parameter to "Fixed rate"
    show_error(user_set.set_enum_value(
        params.line_scan_trigger_source_parameter_name, "FixedRate"))
    # Set the " Software Trigger Rate" to 1000 Hz
    show_error(user_set.set_float_value(
        params.line_trigger_rate_parameter_name, 1000))

    # # Set the "Line Scan Trigger Source" parameter to "Encoder"
    # # Set the (encoder) "Trigger Direction" parameter to "Both"
    # # Set the (encoder) "Trigger Signal Counting Mode" parameter to "1×"
    # # Set the (encoder) "Trigger Interval" parameter to 10
    # trigger_direction = "Both" if is_split_type_profiler(profiler_type) else "Motion"
    # set_encoder_trigger(user_set, params, trigger_direction, "Multiple_1", 10, profiler_type)

    # Set the "Scan Line Count" parameter (the number of lines to be scanned) to 1600
    show_error(user_set.set_int_value(params.line_count_parameter_name, 1600))

    error, data_width = user_set.get_int_value(
        params.data_points_parameter_name)
    show_error(error)

    error, capture_line_count = user_set.get_int_value(
        params.line_count_parameter_name)
    show_error(error)

    error, data_acquisition_trigger_source = user_set.get_enum_value(
        params.trigger_source_parameter_name)
    show_error(error)
    is_software_trigger = data_acquisition_trigger_source == 0
    return data_width, capture_line_count, is_software_trigger, profiler_type, params


def acquire_profile_data(profiler: Profiler, profile_batch: ProfileBatch, is_software_trigger: bool, capture_line_count: int, data_width: int) -> bool:
    """
    Call start_acquisition() to enter the laser profiler into the acquisition ready status, and
    then call trigger_software() to start the data acquisition (triggered by software).
    """
    print("Start data acquisition.")
    status = profiler.start_acquisition()
    if not status.is_ok():
        show_error(status)
        return False

    if is_software_trigger:
        status = profiler.trigger_software()
        if (not status.is_ok()):
            show_error(status)
            return False

    profile_batch.clear()
    profile_batch.reserve(capture_line_count)

    while profile_batch.height() < capture_line_count:
        # Retrieve the profile data
        batch = ProfileBatch(data_width)
        status = profiler.retrieve_batch_data(batch)
        if status.is_ok():
            profile_batch.append(batch)
            sleep(0.2)
        else:
            show_error(status)
            return False

    print("Stop data acquisition.")
    status = profiler.stop_acquisition()
    if not status.is_ok():
        show_error(status)
    return status.is_ok()


def save_depth_and_intensity(profile_batch: ProfileBatch, depth_file_name: str, intensity_file_name: str):
    cv2.imwrite(depth_file_name,
                profile_batch.get_depth_map().data())
    print(f"Saved the depth map to {depth_file_name}")
    cv2.imwrite(intensity_file_name,
                profile_batch.get_intensity_image().data())
    print(f"Saved the intensity image to {intensity_file_name}")


def capture_task(ip_address: str, sensor_sn: str):
    profiler = Profiler()
    if not profiler.connect(ip_address).is_ok():
        return

    # Set the parameters of the profiler and get necessary parameters
    data_width, capture_line_count, is_software_trigger, profiler_type, params = set_parameters(
        profiler)

    # Create a ProfileBatch object to store the profile data
    profile_batch = ProfileBatch(data_width)
    if not capture_profile_data(
            profiler, profile_batch, capture_line_count, data_width, is_software_trigger,
            profiler_type, profiler.current_user_set(), params):
        return

    # Check if the batch's data is complete
    if profile_batch.check_flag(ProfileBatch.BatchFlag_Incomplete):
        print(f"Part of the batch's data of profiler {sensor_sn} is lost, the number of valid profiles is:",
              profile_batch.valid_height())

    # Save the depth map and intensity image
    save_depth_and_intensity(
        profile_batch, f"DepthMap_{sensor_sn}.tiff", f"IntensityImage_{sensor_sn}.png")

    profiler.disconnect()
    print("Disconnected from the Mech-Eye Profiler successfully")


class TriggerMultipleProfilersSimultaneously(object):
    def __init__(self):
        # Only discover and select profilers without connecting.
        # Each subprocess will connect independently to avoid
        # "multiple clients" connection failures.
        self.profiler_infos = find_and_select_multi_profiler()

    def connect_device_and_capture(self):
        if not self.profiler_infos:
            print("No profilers selected.")
            return

        if not confirm_capture():
            return

        # Create a process for each profiler
        processes = []
        for profiler_info in self.profiler_infos:
            process = multiprocessing.Process(
                target=capture_task, args=(profiler_info.ip_address, profiler_info.sensor_sn))
            processes.append(process)
            process.start()

        for process in processes:
            process.join()

    def main(self):
        self.connect_device_and_capture()


if __name__ == '__main__':
    multiprocessing.set_start_method('spawn')
    a = TriggerMultipleProfilersSimultaneously()
    a.main()
