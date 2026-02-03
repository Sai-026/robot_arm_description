#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import JointState
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint

class SliderToGazebo(Node):
    def __init__(self):
        super().__init__('slider_to_gazebo')
        
        # 1. Listen to the sliders (on a custom topic to avoid conflicts)
        self.subscription = self.create_subscription(
            JointState,
            '/slider_commands',  # We will remap the GUI to this topic
            self.slider_callback,
            10)
            
        # 2. Talk to Gazebo
        self.publisher = self.create_publisher(
            JointTrajectory,
            '/set_joint_trajectory',
            10)
            
        self.get_logger().info('Slider Bridge Ready! Moving robot...')

    def slider_callback(self, msg):
        # Create the trajectory message Gazebo expects
        traj = JointTrajectory()
        traj.joint_names = msg.name
        
        point = JointTrajectoryPoint()
        point.positions = msg.position
        point.time_from_start.sec = 0
        point.time_from_start.nanosec = 50000000 # 50ms (fast response)
        
        traj.points = [point]
        self.publisher.publish(traj)

def main(args=None):
    rclpy.init(args=args)
    node = SliderToGazebo()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
