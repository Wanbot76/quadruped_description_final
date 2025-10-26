#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from std_msgs.msg import Float64MultiArray
from sensor_msgs.msg import JointState
import time
import math

class PDStand(Node):
    def __init__(self):
        super().__init__('pd_stand')
        
        self.publisher = self.create_publisher(
            Float64MultiArray, 
            '/quadruped_effort_controller/commands', 
            10
        )
        
        self.joint_sub = self.create_subscription(
            JointState,
            '/joint_states',
            self.joint_state_callback,
            10
        )
        
        # State variables
        self.current_positions = [0.0] * 12
        self.target_positions = [0.0] * 12
        self.initial_positions = None
        self.joint_states_received = False
        self.start_time = None
        
        # Timer at 50 Hz
        self.timer = self.create_timer(0.02, self.control_loop)
        
        self.get_logger().info("PD STAND: Waiting for first joint state...")

        # P-only gains (stable for WSL)
        self.kp = 0.35
        self.MAX_TORQUE = 2.2

    def joint_state_callback(self, msg):
        # Log joint names once
        if not hasattr(self, '_joint_names_logged'):
            self.get_logger().info(f"Joint order: {msg.name}")
            self._joint_names_logged = True

        if len(msg.position) >= 12 and not self.joint_states_received:
            self.current_positions = list(msg.position)
            self.initial_positions = list(msg.position)
            self.target_positions = list(msg.position)  # Start by holding pose
            self.joint_states_received = True
            self.start_time = time.time()
            self.get_logger().info("✅ Received initial pose. Will begin standing in 5 seconds...")

    def smooth_step(self, t):
        t = max(0.0, min(1.0, t))
        return 0.5 - 0.5 * math.cos(math.pi * t)

    def control_loop(self):
        if not self.joint_states_received:
            return

        current_time = time.time()
        elapsed = current_time - self.start_time

        # Update current positions (callback handles this, but ensure)
        # In practice, joint_state_callback updates self.current_positions

        # After 5 seconds, start moving to standing pose over 20 seconds
        if elapsed > 5.0:
            progress = self.smooth_step((elapsed - 5.0) / 20.0)
            
            # 🎯 STANDING TARGETS (based on your spawn pose and joint directions)
            # Joint indices from your /joint_states:
            # 0: fr_shoulder_1_joint
            # 1: fr_femur_1_joint
            # 2: fl_shoulder_1_joint
            # 3: fl_femur_1_joint
            # 4: fl_tibia_1_joint
            # 5: rr_shoulder_1_joint
            # 6: rr_femur_1_joint
            # 7: rr_tibia_1_joint
            # 8: fr_tibia_1_joint   ← FR tibia is index 8!
            # 9: rl_shoulder_1_joint
            # 10: rl_femur_1_joint
            # 11: rl_tibia_1_joint
            
            standing_targets = {
                # SHOULDERS: move slightly outward from spawn (±0.676 → ±0.85)
                0: -0.85,   # fr_shoulder (negative = outward)
                2:  0.85,   # fl_shoulder (positive = outward)
                5: -0.85,   # rr_shoulder
                9:  0.85,   # rl_shoulder

                # FEMURS: move backward from spawn (~±0.186 → ±1.0)
                1: -1.0,    # fr_femur (negative = backward)
                3: -1.0,    # fl_femur
                6:  1.0,    # rr_femur (positive = backward)
                10: 1.0,    # rl_femur

                # TIBIAS: extend DOWN from +0.8 → -1.2
                8: -1.2,    # fr_tibia
                4: -1.2,    # fl_tibia
                7: -1.2,    # rr_tibia
                11: -1.2,   # rl_tibia
            }

            # Interpolate from initial pose to standing targets
            for i in range(12):
                initial = self.initial_positions[i]
                final = standing_targets.get(i, initial)
                self.target_positions[i] = initial + (final - initial) * progress

        # P-only control (no derivative for WSL stability)
        torques = []
        for i in range(12):
            error = self.target_positions[i] - self.current_positions[i]
            torque = self.kp * error
            torque = max(min(torque, self.MAX_TORQUE), -self.MAX_TORQUE)
            torques.append(torque)

        # Publish torques
        msg = Float64MultiArray()
        msg.data = torques
        self.publisher.publish(msg)

        # Logging
        if elapsed > 5.0:
            standing_progress = min((elapsed - 5.0) / 20.0, 1.0)
            if int(elapsed) % 5 == 0:
                self.get_logger().info(f"Standing progress: {standing_progress * 100:.0f}%")

    # Override to ensure current_positions is updated
    def update_positions(self, positions):
        self.current_positions = positions


def main(args=None):
    rclpy.init(args=args)
    node = PDStand()
    
    # Enhanced callback to update positions
    def joint_state_callback(msg):
        if len(msg.position) >= 12:
            node.update_positions(list(msg.position))
        node.joint_state_callback(msg)
    
    node.joint_sub = node.create_subscription(
        JointState,
        '/joint_states',
        joint_state_callback,
        10
    )

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        node.get_logger().info("Controller stopped by user.")
    finally:
        # Send zero torques on shutdown
        zero_msg = Float64MultiArray()
        zero_msg.data = [0.0] * 12
        node.publisher.publish(zero_msg)
        time.sleep(0.1)
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()