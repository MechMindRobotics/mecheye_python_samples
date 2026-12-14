# With this sample, you can retrieve point clouds in the custom reference frame.

from mecheye.shared import *
from mecheye.profiler import *
from mecheye.profiler_utils import *
from time import sleep
import numpy as np
from multiprocessing import Lock

# Convert the profile data to an untextured point cloud in the custom reference frame and save it
# to a PLY file.


def convert_batch_to_point_cloud_with_transformation(profile_batch: ProfileBatch, user_set: UserSet,
                                                     coordinateTransformation: FrameTransformation,
                                                     profiler_type: int):
    if profile_batch.is_empty():
        return

    resolution = get_resolution(user_set, profiler_type)
    if resolution is None:
        return
    x_resolution, y_resolution = resolution

    # # Uncomment the following line for custom Y Unit
    # y_resolution = get_trigger_interval_distance()

    trigger_info = get_trigger_info(user_set, profiler_type)
    if trigger_info is None:
        return
    use_encoder_values, trigger_interval = trigger_info

    print("Save the transformed point cloud.")
    ProfileBatch.save_untextured_point_cloud_static(transform_point_cloud(coordinateTransformation, profile_batch.get_untextured_point_cloud(
        x_resolution, y_resolution, use_encoder_values, trigger_interval)), FileFormat_PLY, "TransformedPointCloud.ply", False, CoordinateUnit_Millimeter)


class TransformPointCloud(object):
    def __init__(self):
        self.profiler = Profiler()

    def set_parameters(self):
        self.user_set = self.profiler.current_user_set()
        if not hasattr(self, "profiler_type"):
            self.profiler_type = get_profiler_type_or_raise(self.profiler)
            self.params = get_profiler_params(self.profiler_type)

        set_common_capture_parameters(
            self.user_set, self.params, "Software", "FixedRate")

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

        if self.profile_batch.check_flag(ProfileBatch.BatchFlag_Incomplete):
            print("Part of the batch's data is lost, the number of valid profiles is:",
                  self.profile_batch.valid_height())
        # Obtain the rigid body transformation from the camera reference frame to the custom reference
        # frame
        # The custom reference frame can be adjusted using the "Custom Reference Frame" tool in
        # Mech-Eye Viewer. The rigid body transformations are automatically calculated after the
        # settings in this tool have been applied
        coordinateTransformation = get_transformation_params(self.profiler)
        if (coordinateTransformation.is_valid() == False):
            print("Transformation parameters are not set. Please configure the transformation parameters using the custom coordinate system tool in the client.")
        # Transform the reference frame, generate the untextured point cloud, and save the point cloud
        convert_batch_to_point_cloud_with_transformation(
            self.profile_batch, self.user_set, coordinateTransformation, self.profiler_type)

        # # Uncomment the following line to save a virtual device file using the ProfileBatch acquired.
        # self.profiler.save_virtual_device_file(self.profile_batch, "test.mraw")

        self.profiler.disconnect()
        print("Disconnected from the Mech-Eye Profiler successfully")
        return 0


if __name__ == '__main__':
    a = TransformPointCloud()
    a.main()
