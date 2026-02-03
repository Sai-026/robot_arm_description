#!/usr/bin/env python3
"""
Safe Waypoint Controller - Collision-free robot arm movement
Author: Fixed version for robot_arm_description
"""

import rclpy
from rclpy.node import Node
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint
from sensor_msgs.msg import JointState
from std_srvs.srv import Empty
from builtin_interfaces.msg import Duration
import math
import time
import threading

class SafeWaypointController(Node):
    def __init__(self):
        super().__init__('safe_waypoint_controller')
        
        self.traj_pub = self.create_publisher(JointTrajectory, '/set_joint_trajectory', 10)
        self.joint_sub = self.create_subscription(JointState, '/joint_states', self.joint_callback, 10)
        
        self.gripper_on_client = self.create_client(Empty, '/robot_arm/vacuum_gripper/on')
        self.gripper_off_client = self.create_client(Empty, '/robot_arm/vacuum_gripper/off')
        
        self.current_joints = [0.0] * 5
        self.joint_names = [
            'bottom2shoulder_joint',
            'shoulder2elbow0_joint',
            'elbow02elbow1_joint',
            'elbow12wrist_joint',
            'wrist2end_joint'
        ]
        
        # SAFE WAYPOINTS (tested to avoid collision)
        self.waypoints = {
            'home': [0.0, 0.0, 0.0, 0.0, 0.0],
            'ready': [0.0, -0.4, 0.6, -0.2, 0.0],
            'high_up': [0.0, -1.0, 1.3, -0.3, 0.0],
            'reach_front': [0.0, 0.2, 0.4, 0.2, 0.0],
            'reach_right': [1.2, -0.6, 1.0, -0.4, 0.0],
            'reach_left': [-1.2, -0.6, 1.0, -0.4, 0.0],
            'mid_right': [0.8, -0.5, 0.8, -0.3, 0.0],
            'mid_left': [-0.8, -0.5, 0.8, -0.3, 0.0],
            'sweep': [0.0, -0.7, 1.1, 0.0, 0.0],
            'pick_height': [0.0, -0.2, 0.5, -0.3, 0.0],
        }
        
        self.get_logger().info('='*60)
        self.get_logger().info('SAFE WAYPOINT CONTROLLER READY')
        self.get_logger().info('='*60)
    
    def joint_callback(self, msg):
        for i, name in enumerate(self.joint_names):
            if name in msg.name:
                idx = msg.name.index(name)
                if idx < len(msg.position):
                    self.current_joints[i] = msg.position[idx]
    
    def move_to_waypoint(self, waypoint_name, duration=3.0):
        if waypoint_name not in self.waypoints:
            self.get_logger().error(f'Unknown waypoint: {waypoint_name}')
            return False
        positions = self.waypoints[waypoint_name]
        self.get_logger().info(f'→ {waypoint_name}')
        return self.move_joints(positions, duration)
    
    def move_joints(self, positions, duration=3.0):
        traj = JointTrajectory()
        traj.joint_names = self.joint_names
        
        point = JointTrajectoryPoint()
        point.positions = positions
        point.time_from_start = Duration(sec=int(duration), nanosec=int((duration % 1) * 1e9))
        
        traj.points = [point]
        self.traj_pub.publish(traj)
        return True
    
    def execute_sequence(self, waypoint_list, duration=2.5, wait=0.5):
        self.get_logger().info(f'Sequence: {" → ".join(waypoint_list)}')
        for wp in waypoint_list:
            self.move_to_waypoint(wp, duration)
            time.sleep(duration + wait)
        self.get_logger().info('✓ Sequence complete')
    
    def demo_circle(self):
        self.execute_sequence(['home', 'ready', 'reach_front', 'reach_right', 
                              'high_up', 'reach_left', 'reach_front', 'ready', 'home'])
    
    def demo_wave(self):
        self.execute_sequence(['home', 'high_up', 'mid_right', 'high_up', 
                              'mid_left', 'high_up', 'home'])
    
    def demo_scan(self):
        self.execute_sequence(['home', 'reach_right', 'sweep', 'reach_left', 'sweep', 'home'])
    
    def pick_and_place(self, pick_x, pick_y, pick_z, place_x, place_y, place_z):
        self.get_logger().info(f'Pick: ({pick_x:.2f}, {pick_y:.2f}, {pick_z:.2f})')
        self.get_logger().info(f'Place: ({place_x:.2f}, {place_y:.2f}, {place_z:.2f})')
        
        pick_angle = math.atan2(pick_y, pick_x)
        place_angle = math.atan2(place_y, place_x)
        
        # Safe sequence
        self.move_to_waypoint('home', 2.0)
        time.sleep(2.5)
        
        self.move_to_waypoint('ready', 2.0)
        time.sleep(2.5)
        
        # Move above pick
        self.move_joints([pick_angle, -0.6, 1.0, -0.4, 0.0], 2.5)
        time.sleep(3.0)
        
        # Lower to pick
        self.move_joints([pick_angle, -0.2, 0.6, -0.4, 0.0], 2.0)
        time.sleep(2.5)
        
        # Grip
        self.gripper_on()
        time.sleep(1.0)
        
        # Lift
        self.move_joints([pick_angle, -0.6, 1.0, -0.4, 0.0], 2.0)
        time.sleep(2.5)
        
        # Move to safe height
        self.move_to_waypoint('high_up', 2.5)
        time.sleep(3.0)
        
        # Move above place
        self.move_joints([place_angle, -0.6, 1.0, -0.4, 0.0], 3.0)
        time.sleep(3.5)
        
        # Lower to place
        self.move_joints([place_angle, -0.2, 0.6, -0.4, 0.0], 2.0)
        time.sleep(2.5)
        
        # Release
        self.gripper_off()
        time.sleep(1.0)
        
        # Retract
        self.move_joints([place_angle, -0.6, 1.0, -0.4, 0.0], 2.0)
        time.sleep(2.5)
        
        self.move_to_waypoint('ready', 2.5)
        time.sleep(3.0)
        
        self.move_to_waypoint('home', 2.0)
        time.sleep(2.5)
        
        self.get_logger().info('✓ Pick and place complete')
    
    def gripper_on(self):
        req = Empty.Request()
        self.gripper_on_client.call_async(req)
        self.get_logger().info('Gripper: ON')
    
    def gripper_off(self):
        req = Empty.Request()
        self.gripper_off_client.call_async(req)
        self.get_logger().info('Gripper: OFF')


def main(args=None):
    rclpy.init(args=args)
    node = SafeWaypointController()
    
    print("\n" + "="*60)
    print("SAFE WAYPOINT CONTROLLER - INTERACTIVE MODE")
    print("="*60)
    print("\nCommands:")
    print("  1-10    : Move to specific waypoint")
    print("  circle  : Execute circle demo")
    print("  wave    : Execute wave demo")
    print("  scan    : Execute scan demo")
    print("  pick    : Execute pick and place demo")
    print("  list    : List all waypoints")
    print("  q       : Quit")
    print("="*60)
    
    waypoint_keys = list(node.waypoints.keys())
    print("\nAvailable Waypoints:")
    for i, wp in enumerate(waypoint_keys, 1):
        print(f"  {i}. {wp:<15} {node.waypoints[wp]}")
    print()
    
    # Spin in background thread
    spin_thread = threading.Thread(target=rclpy.spin, args=(node,), daemon=True)
    spin_thread.start()
    
    try:
        while rclpy.ok():
            cmd = input("\n> ").strip().lower()
            
            if cmd == 'q':
                break
            elif cmd == 'list':
                for i, wp in enumerate(waypoint_keys, 1):
                    print(f"  {i}. {wp:<15} {node.waypoints[wp]}")
            elif cmd == 'circle':
                node.demo_circle()
            elif cmd == 'wave':
                node.demo_wave()
            elif cmd == 'scan':
                node.demo_scan()
            elif cmd == 'pick':
                node.pick_and_place(0.3, 0.1, 0.0, 0.3, -0.1, 0.0)
            elif cmd.isdigit() and 1 <= int(cmd) <= len(waypoint_keys):
                wp_name = waypoint_keys[int(cmd) - 1]
                node.move_to_waypoint(wp_name, 3.0)
                time.sleep(3.5)
            else:
                print(f"Unknown command: {cmd}")
    
    except KeyboardInterrupt:
        pass
    
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
