# Python Samples for Mech-Eye Industrial Laser-Scanning 3D Camera

This documentation provides descriptions of Mech-Eye API Python samples for the Mech-Eye Industrial Laser-Scanning 3D Camera and instructions for running the samples on Windows and Ubuntu.

If you have any questions or have anything to share, feel free to post on the [Mech-Mind Online Community](https://community.mech-mind.com/). The community contains a [specific category for development with Mech-Eye SDK](https://community.mech-mind.com/c/mech-eye-sdk-development/19).

## Sample List

Samples are divided into the following categories: **Basic** and **Util**.

* **Basic** samples: Connect to the line scanner and acquire data.
* **Util** samples: Obtain line scanner information and manage user sets.

The samples marked with `(OpenCV)` require [OpenCV](https://pypi.org/project/opencv-python/) to be installed.

* **Basic**
  * [connect_to_line_scanner](https://github.com/MechMindRobotics/mecheye_python_samples/tree/master/stereo_profiler/Basic/connect_to_line_scanner.py)  
    Connect to a line scanner.
  * [capture_line_scanner_2d_image](https://github.com/MechMindRobotics/mecheye_python_samples/tree/master/stereo_profiler/Basic/capture_line_scanner_2d_image.py) `(OpenCV)`  
    Obtain and save the 2D image of a swing line scanner with a registered acquisition callback.
  * [capture_line_scanner_point_cloud](https://github.com/MechMindRobotics/mecheye_python_samples/tree/master/stereo_profiler/Basic/capture_line_scanner_point_cloud.py)  
    Obtain and save the untextured point cloud of a swing line scanner in whole-frame acquisition mode.
  * [capture_line_scanner_point_cloud_streaming](https://github.com/MechMindRobotics/mecheye_python_samples/tree/master/stereo_profiler/Basic/capture_line_scanner_point_cloud_streaming.py)  
    Obtain and save the untextured point cloud of a swing line scanner in streaming acquisition mode.
  * [capture_line_scanner_point_cloud_continuous](https://github.com/MechMindRobotics/mecheye_python_samples/tree/master/stereo_profiler/Basic/capture_line_scanner_point_cloud_continuous.py)  
    Continuously acquire and save the untextured point clouds of a swing line scanner: the acquisition mode is set to "Continuous" with software trigger, and the next acquisition is triggered after all data of the current acquisition has been received.
  * [capture_line_scanner_textured_point_cloud](https://github.com/MechMindRobotics/mecheye_python_samples/tree/master/stereo_profiler/Basic/capture_line_scanner_textured_point_cloud.py)  
    Obtain and save the textured point cloud of a swing line scanner in whole-frame acquisition mode.
  * [capture_line_scanner_textured_point_cloud_streaming](https://github.com/MechMindRobotics/mecheye_python_samples/tree/master/stereo_profiler/Basic/capture_line_scanner_textured_point_cloud_streaming.py)  
    Obtain and save the textured point cloud of a swing line scanner in streaming acquisition mode.
  * [register_line_scanner_event](https://github.com/MechMindRobotics/mecheye_python_samples/tree/master/stereo_profiler/Basic/register_line_scanner_event.py)  
    Define and register the callback function for monitoring line scanner events.
  * [save_virtual_device](https://github.com/MechMindRobotics/mecheye_python_samples/tree/master/stereo_profiler/Basic/save_virtual_device.py)  
    Save the virtual device file of a line scanner.
* **Util**
  * [print_line_scanner_info](https://github.com/MechMindRobotics/mecheye_python_samples/tree/master/stereo_profiler/Util/print_line_scanner_info.py)  
    Obtain and print the line scanner's information, such as model, serial number, firmware version, and temperatures.
  * [manage_user_sets](https://github.com/MechMindRobotics/mecheye_python_samples/tree/master/stereo_profiler/Util/manage_user_sets.py)  
    Manage user sets, such as obtaining the names of all user sets, and saving parameter settings to the user set.

## Run the Samples

### Windows

#### Prerequisites

1. Make sure that the variant of Python installed is 64-bit, and the version is between 3.7 and 3.11.
2. Please download and install the required software listed below.

* [Mech-Eye SDK (latest version)](https://downloads.mech-mind.com/?tab=tab-sdk)
* Python Mech-Eye API (latest version):

  ```python
  pip install MechEyeAPI
  ```

Optional software: If you need to build the samples dependent on third-party software (refer to the Sample List above), please install the corresponding software.

* OpenCV (latest version):

  ```python
  pip install opencv-python
  ```

#### Instructions

1. Navigate to the folder where a sample is located.

   ```sh
   cd xxx/stereo_profiler
   ```

2. Run the sample: replace ``sample_name`` with the name of the sample.

   ```python
   python sample_name.py
   ```

3. Enter the index of the line scanner to which you want to connect, and press the Enter key. The obtained files are saved to the folder where the sample is located.

### Ubuntu

Ubuntu 18 or above is required.

#### Prerequisites

* Install [Mech-Eye SDK (latest version)](https://downloads.mech-mind.com/?tab=tab-sdk).

* Install Python Mech-Eye API:

  ```bash
  sudo pip3 install MechEyeApi
  ```

* (Optional) Install OpenCV if you need to build the samples dependent on OpenCV (refer to the Sample List above):

  ```bash
  sudo apt-get install python3-opencv
  ```

#### Instructions

1. Navigate to the folder where a sample is located.

   ```bash
   cd xxx/stereo_profiler
   ```

2. Run the sample: replace ``sample_name`` with the name of the sample.

   ```python
   sudo python3 sample_name.py
   ```

3. Enter the index of the line scanner to which you want to connect, and press the Enter key. The obtained files are saved to the folder where the sample is located.
