#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from std_msgs.msg import Float64MultiArray
from sensor_msgs.msg import JointState
import time
import math

class PDTuner(Node):
    def __init__(self):
        super().__init__('pd_tuner')
        
        self.publisher = self.create_publisher(
            Float64MultiArray, 
            '/quadruped_effort_controller/commands', 
            10
        )
        
        # Subscribe to joint states
        self.joint_sub = self.create_subscription(
            JointState,
            '/joint_states',
            self.joint_state_callback,
            10
        )
        
        self.current_positions = [0.0] * 12
        self.previous_errors = [0.0] * 12
        self.last_time = time.time()
        
        # Tunable parameters
        self.declare_parameter('femur_angle', 1.57)    # ~90 degrees
        self.declare_parameter('tibia_angle', -1.57)   # ~-90 degrees
        self.declare_parameter('kp', 12.0)             # Proportional gain
        self.declare_parameter('kd', 1.5)              # Derivative gain
        
        self.timer = self.create_timer(0.05, self.control_loop)
        
        self.get_logger().info("PD TUNER: Adjust angles and gains in real-time")
        self.get_logger().info("Commands:")
        self.get_logger().info("  ros2 param set /pd_tuner femur_angle <value>")
        self.get_logger().info("  ros2 param set /pd_tuner tibia_angle <value>")
        self.get_logger().info("  ros2 param set /pd_tuner kp <value>")
        self.get_logger().info("  ros2 param set /pd_tuner kd <value>")

    def joint_state_callback(self, msg):
        if len(msg.position) >= 12:
            self.current_positions = list(msg.position)

    def control_loop(self):
        current_time = time.time()
        dt = current_time - self.last_time
        if dt <= 0:
            return
        
        # Get tunable parameters
        femur_angle = self.get_parameter('femur_angle').value
        tibia_angle = self.get_parameter('tibia_angle').value
        kp = self.get_parameter('kp').value
        kd = self.get_parameter('kd').value
        
        # Build target positions based on tunable angles
        target_positions = [
            # Front Right
            0.0, femur_angle, 
            # Front Left  
            0.0, femur_angle, tibia_angle,
            # Rear Right
            0.0, femur_angle, tibia_angle,
            # Front Right tibia (separate)
            tibia_angle,
            # Rear Left
            0.0, femur_angle, tibia_angle,
        ]
        
        torques = [0.0] * 12
        
        for i in range(12):
            error = target_positions[i] - self.current_positions[i]
            error_derivative = (error - self.previous_errors[i]) / dt
            torques[i] = error * kp + error_derivative * kd
            self.previous_errors[i] = error
        
        # Apply torque limits
        max_torque = 20.0
        for i in range(12):
            torques[i] = max(min(torques[i], max_torque), -max_torque)
        
        msg = Float64MultiArray()
        msg.data = torques
        self.publisher.publish(msg)
        
        # Log every 2 seconds
        if int(current_time * 2) % 4 == 0:
            avg_error = sum(abs(e) for e in self.previous_errors) / len(self.previous_errors)
            self.get_logger().info(f"Femur: {femur_angle:.2f}rad, Tibia: {tibia_angle:.2f}rad, Avg error: {avg_error:.3f}rad")
        
        self.last_time = current_time

def main(args=None):
    rclpy.init(args=args)
    node = PDTuner()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        node.get_logger().info("PD tuner stopped")
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()