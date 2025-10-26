import rclpy
from rclpy.node import Node
from std_msgs.msg import Float64MultiArray
import math
import time
import sys


class EffortGaitController(Node):
    def __init__(self, gait='trot'):
        super().__init__('effort_gait_controller')
        self.publisher = self.create_publisher(Float64MultiArray, '/quadruped_effort_controller/commands', 10)
        self.timer = self.create_timer(0.02, self.update_effort)  # 50 Hz
        self.start_time = time.time()
        self.gait = gait.lower()

        self.frequency = 1.0  # Hz
        self.amplitude = [0.5, 0.3, -0.2]  # shoulder, femur, tibia torque base

        self.get_logger().info(f"Starting {self.gait} gait pattern...")

        # Leg order: [FL, FR, RL, RR]
        self.phase_offsets = self.get_phase_offsets(self.gait)

    def get_phase_offsets(self, gait):
        if gait == 'walk':
            return [0.0, 0.25, 0.5, 0.75]
        elif gait == 'trot':
            return [0.0, 0.5, 0.5, 0.0]
        elif gait == 'bound':
            return [0.0, 0.0, 0.5, 0.5]
        elif gait == 'pace':
            return [0.0, 0.5, 0.0, 0.5]
        else:
            self.get_logger().warn(f"Unknown gait '{gait}', defaulting to trot.")
            return [0.0, 0.5, 0.5, 0.0]

    def update_effort(self):
        t = time.time() - self.start_time
        msg = Float64MultiArray()

        data = []
        for leg in range(4):
            phase = 2 * math.pi * (self.frequency * t + self.phase_offsets[leg])
            # Three joints per leg
            shoulder = self.amplitude[0] * math.sin(phase)
            femur = self.amplitude[1] * math.sin(phase + math.pi / 2)
            tibia = self.amplitude[2] * math.sin(phase + math.pi)
            data.extend([shoulder, femur, tibia])

        msg.data = data
        self.publisher.publish(msg)


def main(args=None):
    rclpy.init(args=args)
    gait = 'trot'
    if len(sys.argv) > 1:
        gait = sys.argv[1]
    node = EffortGaitController(gait)
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()