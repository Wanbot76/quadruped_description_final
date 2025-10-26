#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint
import math
import time

class GazeboWalkController(Node):
    def __init__(self):
        super().__init__('gazebo_walk_controller')
        
        # Try different control topics
        self.publisher_ = self.create_publisher(JointTrajectory, '/joint_trajectory_controller/joint_trajectory', 10)
        
        # Alternative topic - uncomment if the above doesn't work
        # self.publisher_ = self.create_publisher(JointTrajectory, '/position_trajectory_controller/joint_trajectory', 10)
        
        self.timer = self.create_timer(0.1, self.control_callback)
        self.start_time = self.get_clock().now().seconds_nanoseconds()[0]
        
        self.joint_names = [
            'fr_shoulder_1_joint', 'fr_femur_1_joint', 'fr_tibia_1_joint',
            'fl_shoulder_1_joint', 'fl_femur_1_joint', 'fl_tibia_1_joint',
            'rr_shoulder_1_joint', 'rr_femur_1_joint', 'rr_tibia_1_joint', 
            'rl_shoulder_1_joint', 'rl_femur_1_joint', 'rl_tibia_1_joint'
        ]
        
        self.get_logger().info('Gazebo Walk Controller Started')
        
    def control_callback(self):
        current_time = self.get_clock().now().seconds_nanoseconds()[0] - self.start_time
        
        msg = JointTrajectory()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.joint_names = self.joint_names
        
        point = JointTrajectoryPoint()
        walk_phase = current_time * 2 * math.pi * 1.0  # 1 Hz
        
        for joint_name in self.joint_names:
            leg = joint_name[0:2]
            joint_type = joint_name[3:-6]
            
            # Base positions
            if joint_type == 'shoulder_1':
                base_angle = 0.0
            elif joint_type == 'femur_1':
                base_angle = -0.4
            elif joint_type == 'tibia_1':
                base_angle = 0.8
            else:
                base_angle = 0.0
            
            # Gait phase
            if leg in ['fl', 'rr']:
                phase_offset = 0.0
            else:
                phase_offset = math.pi
            
            # Oscillation
            if joint_type == 'shoulder_1':
                oscillation = math.sin(walk_phase + phase_offset) * 0.5
            elif joint_type == 'femur_1':
                oscillation = (math.sin(walk_phase + phase_offset) * 0.5 + 0.5) * 0.4
            elif joint_type == 'tibia_1':
                oscillation = math.sin(walk_phase + phase_offset) * 0.3
            
            point.positions.append(base_angle + oscillation)
        
        point.time_from_start.sec = 0
        point.time_from_start.nanosec = 100000000  # 0.1 seconds
        msg.points.append(point)
        
        self.publisher_.publish(msg)
        
        if int(current_time * 10) % 20 == 0:
            self.get_logger().info('Publishing joint trajectory...')

def main():
    rclpy.init()
    controller = GazeboWalkController()
    try:
        rclpy.spin(controller)
    except KeyboardInterrupt:
        controller.get_logger().info('Shutting down controller')
    finally:
        controller.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()