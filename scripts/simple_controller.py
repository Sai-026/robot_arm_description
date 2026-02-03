#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import JointState
import math

class SimpleArmController(Node):
    def __init__(self):
        super().__init__('simple_arm_controller')
        
        self.publisher = self.create_publisher(JointState, '/joint_states', 10)
        self.timer = self.create_timer(0.1, self.timer_callback)
        
        self.joint_names = [
            'bottom2shoulder_joint',
            'shoulder2elbow0_joint',
            'elbow02elbow1_joint',
            'elbow12wrist_joint',
            'wrist2end_joint'
        ]
        
        self.counter = 0.0
        self.get_logger().info('Simple Arm Controller Started!')
    
    def timer_callback(self):
        msg = JointState()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.name = self.joint_names
        
        msg.position = [
            math.sin(self.counter * 0.5),
            math.sin(self.counter) * 0.3,
            math.sin(self.counter * 1.5) * 0.2,
            math.sin(self.counter * 2) * 0.2,
            math.sin(self.counter * 3) * 0.1
        ]
        
        msg.velocity = []
        msg.effort = []
        
        self.publisher.publish(msg)
        self.counter += 0.1

def main(args=None):
    rclpy.init(args=args)
    node = SimpleArmController()
    
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
