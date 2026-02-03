#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import JointState

class JointPositionSetter(Node):
    def __init__(self):
        super().__init__('joint_position_setter')
        
        # Create publisher
        self.publisher = self.create_publisher(JointState, '/joint_states', 10)
        
        # Joint names
        self.joint_names = [
            'bottom2shoulder_joint',
            'shoulder2elbow0_joint',
            'elbow02elbow1_joint',
            'elbow12wrist_joint',
            'wrist2end_joint'
        ]
        
        self.get_logger().info('Joint Position Setter Ready!')
        self.get_logger().info('Enter 5 joint positions (in radians, space-separated):')
    
    def set_positions(self, positions):
        if len(positions) != 5:
            self.get_logger().error('Must provide exactly 5 joint positions!')
            return
        
        msg = JointState()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.name = self.joint_names
        msg.position = positions
        msg.velocity = []
        msg.effort = []
        
        self.publisher.publish(msg)
        self.get_logger().info(f'Published positions: {positions}')

def main(args=None):
    rclpy.init(args=args)
    node = JointPositionSetter()
    
    print("\nExample usage:")
    print("  Home position:    0.0 0.0 0.0 0.0 0.0")
    print("  Random position:  0.5 -0.3 0.8 -0.2 1.0")
    print("  Reach up:         0.0 1.57 0.0 0.0 0.0")
    print("\nEnter positions (or 'q' to quit): ")
    
    try:
        while rclpy.ok():
            user_input = input("> ")
            
            if user_input.lower() == 'q':
                break
            
            try:
                positions = [float(x) for x in user_input.split()]
                node.set_positions(positions)
                rclpy.spin_once(node, timeout_sec=0.1)
            except ValueError:
                print("Invalid input! Please enter 5 numbers separated by spaces.")
    
    except KeyboardInterrupt:
        pass
    
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
