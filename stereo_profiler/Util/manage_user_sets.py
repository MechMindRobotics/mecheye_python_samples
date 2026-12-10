# With this sample, you can manage user sets, such as obtaining the names of all user
# sets, and saving parameter settings to the user set.
from mecheye.shared import *
from mecheye.line_scanner import *
from mecheye.line_scanner_utils import *


class ManageUserSets(object):
    def __init__(self):
        self.scanner = LineScanner()

    def main(self):
        if not find_and_connect(self.scanner):
            return -1

        user_set_manager = self.scanner.user_set_manager()

        # Obtain the names of all user sets.
        error, user_set_names = user_set_manager.get_all_user_set_names()
        show_error(error)

        print("All user sets: ", end="")
        for name in user_set_names:
            print(name, end="  ")
        print()

        current_user_set = user_set_manager.current_user_set()

        # Obtain the name of the currently selected user set.
        error, current_name = current_user_set.get_name()
        show_error(error)
        print("The current user set: {0}".format(current_name))

        # Save all parameters to the current user set.
        show_error(current_user_set.save_all_parameters_to_device(),
                   "Save all parameters to the current user set.")

        self.scanner.disconnect()
        print("Disconnected from the line scanner successfully.")
        return 0


if __name__ == '__main__':
    a = ManageUserSets()
    a.main()
