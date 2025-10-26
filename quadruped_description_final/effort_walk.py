#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from std_msgs.msg import Float64MultiArray
import time

class SafeStand(Node):
    def __init__(self):
        super().__init__('safe_stand')
        
        self.publisher = self.create_publisher(
            Float64MultiArray, 
            '/quadruped_effort_controller/commands', 
            10
        )
        
        self.timer = self.create_timer(0.1, self.control_loop)
        self.start_time = time.time()
        self.phase = 0
        self.phase_start_time = time.time()
        
        self.get_logger().info("SAFE STAND: Starting with very small torques")

    def control_loop(self):
        current_time = time.time()
        phase_elapsed = current_time - self.phase_start_time
        
        msg = Float64MultiArray()
        torques = [0.0] * 12
        
        if self.phase == 0:  # Phase 0: Test with TINY torques
            if phase_elapsed < 2.0:
                # Test front right leg only with very small torques
                torques[1] = 0.5   # fr_femur - tiny test
                torques[2] = -0.3  # fr_tibia - tiny test
                self.get_logger().info("PHASE 0: Testing FR leg with tiny torques")
            else:
                self.phase = 1
                self.phase_start_time = current_time
                
        elif self.phase == 1:  # Phase 1: Test front left leg
            if phase_elapsed < 2.0:
                torques[3] = 0.5   # fl_femur
                torques[4] = -0.3  # fl_tibia
                self.get_logger().info("PHASE 1: Testing FL leg with tiny torques")
            else:
                self.phase = 2
                self.phase_start_time = current_time
                
        elif self.phase == 2:  # Phase 2: Test rear legs
            if phase_elapsed < 2.0:
                # Rear legs might need opposite torque signs!
                torques[6] = 0.5   # rr_femur
                torques[7] = -0.3  # rr_tibia
                torques[10] = 0.5  # rl_femur
                torques[11] = -0.3 # rl_tibia
                self.get_logger().info("PHASE 2: Testing rear legs with tiny torques")
            else:
                self.phase = 3
                self.phase_start_time = current_time
                
        elif self.phase == 3:  # Phase 3: All legs with small torques
            progress = min(phase_elapsed / 3.0, 1.0)
            
            # Front legs
            torques[1] = 1.0 * progress  # fr_femur
            torques[2] = -0.8 * progress # fr_tibia
            torques[3] = 1.0 * progress  # fl_femur
            torques[4] = -0.8 * progress # fl_tibia
            
            # Rear legs - try both positive and negative to see what works
            torques[6] = 1.0 * progress   # rr_femur
            torques[7] = -0.8 * progress  # rr_tibia
            torques[10] = 1.0 * progress  # rl_femur
            torques[11] = -0.8 * progress # rl_tibia
            
            self.get_logger().info(f"PHASE 3: All legs small torques, progress: {progress:.2f}")
        
        msg.data = torques
        self.publisher.publish(msg)

def main(args=None):
    rclpy.init(args=args)
    node = SafeStand()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        node.get_logger().info("Safe stand stopped")
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()