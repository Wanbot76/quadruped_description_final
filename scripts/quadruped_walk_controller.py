#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import JointState
import math
import time

class QuadrupedWalkController(Node):
    def __init__(self):
        super().__init__('quadruped_walk_controller')
        
        self.publisher_ = self.create_publisher(JointState, '/joint_states', 10)
        self.timer = self.create_timer(0.1, self.control_callback)  # 10 Hz
        self.start_time = self.get_clock().now().seconds_nanoseconds()[0]
        
        # Joint names from your robot
        self.joint_names = [
            'fr_shoulder_1_joint', 'fr_femur_1_joint', 'fr_tibia_1_joint',
            'fl_shoulder_1_joint', 'fl_femur_1_joint', 'fl_tibia_1_joint',
            'rr_shoulder_1_joint', 'rr_femur_1_joint', 'rr_tibia_1_joint', 
            'rl_shoulder_1_joint', 'rl_femur_1_joint', 'rl_tibia_1_joint'
        ]
        
        self.get_logger().info('Quadruped Walk Controller Started')
        self.get_logger().info(f'Controlling {len(self.joint_names)} joints')
        
    def control_callback(self):
        current_time = self.get_clock().now().seconds_nanoseconds()[0] - self.start_time
        
        msg = JointState()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.name = self.joint_names
        msg.position = []
        
        # Walking parameters
        walk_frequency = 1.0  # Hz
        walk_phase = current_time * 2 * math.pi * walk_frequency
        
        # Trotting gait: diagonal legs move together
        # FL & RR are in phase, FR & RL are in opposite phase
        
        for joint_name in self.joint_names:
            leg = joint_name[0:2]  # fr, fl, rr, rl
            joint_type = joint_name[3:-6]  # shoulder_1, femur_1, tibia_1
            
            # Base standing positions
            if joint_type == 'shoulder_1':
                base_angle = 0.0  # Shoulder neutral position
            elif joint_type == 'femur_1':
                base_angle = -0.4  # Femur slightly bent back
            elif joint_type == 'tibia_1':
                base_angle = 0.8   # Tibia bent forward
            else:
                base_angle = 0.0
            
            # Gait phase assignment
            if leg in ['fl', 'rr']:  # Diagonal pair 1
                phase_offset = 0.0
            else:  # fr, rl - Diagonal pair 2  
                phase_offset = math.pi
            
            # Walking oscillation
            if joint_type == 'shoulder_1':
                # Shoulder swings forward/backward for walking
                oscillation = math.sin(walk_phase + phase_offset) * 0.3
            elif joint_type == 'femur_1':
                # Femur lifts the leg
                oscillation = (math.sin(walk_phase + phase_offset) * 0.5 + 0.5) * 0.3
            elif joint_type == 'tibia_1':
                # Tibia maintains foot orientation
                oscillation = math.sin(walk_phase + phase_offset) * 0.2
            
            final_angle = base_angle + oscillation
            msg.position.append(final_angle)
        
        self.publisher_.publish(msg)
        
        # Log occasionally to avoid spam
        if int(current_time * 10) % 20 == 0:
            self.get_logger().info('Publishing walking motion...')

def main():
    rclpy.init()
    controller = QuadrupedWalkController()
    
    try:
        rclpy.spin(controller)
    except KeyboardInterrupt:
        controller.get_logger().info('Shutting down walk controller')
    finally:
        controller.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()