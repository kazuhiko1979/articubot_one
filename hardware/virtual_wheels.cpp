#include <algorithm>
#include <array>
#include <cmath>
#include <string>

#include "hardware_interface/system_interface.hpp"
#include "pluginlib/class_list_macros.hpp"

namespace articubot_one
{

using hardware_interface::CallbackReturn;
using hardware_interface::return_type;

class VirtualWheels final : public hardware_interface::SystemInterface
{
public:
  CallbackReturn on_init(
    const hardware_interface::HardwareComponentInterfaceParams & params) override
  {
    if (SystemInterface::on_init(params) != CallbackReturn::SUCCESS) {
      return CallbackReturn::ERROR;
    }
    const auto & joints = params.hardware_info.joints;
    if (joints.size() != wheels_.size()) {
      RCLCPP_ERROR(get_logger(), "VirtualWheels requires exactly two wheel joints");
      return CallbackReturn::ERROR;
    }
    for (std::size_t index = 0; index < wheels_.size(); ++index) {
      const auto & joint = joints[index];
      const auto & commands = joint.command_interfaces;
      const auto & states = joint.state_interfaces;
      const auto has_state = [&states](const char * name) {
          return std::any_of(states.begin(), states.end(), [name](const auto & state) {
            return state.name == name;
          });
        };
      if (commands.size() != 1 || commands.front().name != "velocity" ||
        states.size() != 2 || !has_state("position") || !has_state("velocity"))
      {
        RCLCPP_ERROR(get_logger(), "Joint %s needs a velocity command and position/velocity states",
          joint.name.c_str());
        return CallbackReturn::ERROR;
      }
      wheels_[index].position_name = joint.name + "/position";
      wheels_[index].velocity_name = joint.name + "/velocity";
    }
    return CallbackReturn::SUCCESS;
  }

  CallbackReturn on_configure(const rclcpp_lifecycle::State &) override
  {
    for (auto & wheel : wheels_) {
      wheel.position = 0.0;
      set_state(wheel.position_name, wheel.position);
    }
    stop();
    return CallbackReturn::SUCCESS;
  }

  CallbackReturn on_activate(const rclcpp_lifecycle::State &) override
  {
    stop();
    active_ = true;
    return CallbackReturn::SUCCESS;
  }

  CallbackReturn on_deactivate(const rclcpp_lifecycle::State &) override
  {
    stop();
    return CallbackReturn::SUCCESS;
  }

  return_type read(const rclcpp::Time &, const rclcpp::Duration & period) override
  {
    const double seconds = period.seconds();
    for (auto & wheel : wheels_) {
      if (active_ && seconds > 0.0) {
        wheel.position += wheel.velocity * seconds;
      }
      set_state(wheel.position_name, wheel.position);
      set_state(wheel.velocity_name, wheel.velocity);
    }
    return return_type::OK;
  }

  return_type write(const rclcpp::Time &, const rclcpp::Duration &) override
  {
    if (active_) {
      for (auto & wheel : wheels_) {
        const double command = get_command(wheel.velocity_name);
        wheel.velocity = std::isfinite(command) ? command : 0.0;
      }
    }
    return return_type::OK;
  }

private:
  struct Wheel
  {
    std::string position_name;
    std::string velocity_name;
    double position = 0.0;
    double velocity = 0.0;
  };

  void stop()
  {
    active_ = false;
    for (auto & wheel : wheels_) {
      wheel.velocity = 0.0;
      set_command(wheel.velocity_name, 0.0);
      set_state(wheel.velocity_name, 0.0);
    }
  }

  std::array<Wheel, 2> wheels_;
  bool active_ = false;
};

}  // namespace articubot_one

PLUGINLIB_EXPORT_CLASS(articubot_one::VirtualWheels, hardware_interface::SystemInterface)
