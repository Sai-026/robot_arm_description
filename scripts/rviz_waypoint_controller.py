#!/usr/bin/env python3
"""
RViz Waypoint Controller - Moves robot arm in RViz visualization only
No Gazebo physics - just joint position commands
"""

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import JointState
import math
import time
import threading

class RVizWaypointController(Node):
    def __init__(self):
        super().__init__('rviz_waypoint_controller')
        
        # Publish to /joint_states for RViz
        self.joint_pub = self.create_publisher(JointState, '/joint_states', 10)
        
        self.joint_names = [
            'bottom2shoulder_joint',
            'shoulder2elbow0_joint',
            'elbow02elbow1_joint',
            'elbow12wrist_joint',
            'wrist2end_joint'
        ]
        
        # SAFE WAYPOINTS - Positions in the air (no collision)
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
        self.get_logger().info('RViz WAYPOINT CONTROLLER READY')
        self.get_logger().info('='*60)
    
    def move_to_waypoint(self, waypoint_name):
        """Move to a named waypoint"""
        if waypoint_name not in self.waypoints:
            self.get_logger().error(f'Unknown waypoint: {waypoint_name}')
            return False
        
        positions = self.waypoints[waypoint_name]
        self.get_logger().info(f'Moving to: {waypoint_name}')
        return self.publish_joint_positions(positions)
    
    def publish_joint_positions(self, positions):
        """Publish joint positions to RViz"""
        msg = JointState()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.name = self.joint_names
        msg.position = positions
        msg.velocity = []
        msg.effort = []
        
        self.joint_pub.publish(msg)
        self.get_logger().info(f'Positions: {[f"{p:.2f}" for p in positions]}')
        return True
    
    def interpolate_movement(self, start_pos, end_pos, steps=20, delay=0.05):
        """Smooth movement between two positions"""
        for i in range(steps + 1):
            alpha = i / steps
            interpolated = [
                start + (end - start) * alpha 
                for start, end in zip(start_pos, end_pos)
            ]
            self.publish_joint_positions(interpolated)
            time.sleep(delay)
    
    def execute_sequence(self, waypoint_list, smooth=True):
        """Execute a sequence of waypoints"""
        self.get_logger().info(f'Sequence: {" → ".join(waypoint_list)}')
        
        current_pos = self.waypoints[waypoint_list[0]]
        
        for waypoint in waypoint_list:
            target_pos = self.waypoints[waypoint]
            
            if smooth:
                self.interpolate_movement(current_pos, target_pos, steps=20, delay=0.05)
            else:
                self.move_to_waypoint(waypoint)
                time.sleep(1.0)
            
            current_pos = target_pos
        
        self.get_logger().info('✓ Sequence complete')
    
    def demo_circle(self):
        """Circle motion demo"""
        sequence = ['home', 'ready', 'reach_front', 'reach_right', 
                   'high_up', 'reach_left', 'reach_front', 'ready', 'home']
        self.execute_sequence(sequence, smooth=True)
    
    def demo_wave(self):
        """Wave motion demo"""
        sequence = ['home', 'high_up', 'mid_right', 'high_up', 
                   'mid_left', 'high_up', 'home']
        self.execute_sequence(sequence, smooth=True)
    
    def demo_scan(self):
        """Scanning motion demo"""
        sequence = ['home', 'reach_right', 'sweep', 'reach_left', 'sweep', 'home']
        self.execute_sequence(sequence, smooth=True)
    
    def move_to_xyz(self, x, y, z):
        """
        Simple inverse kinematics to reach approximate XYZ position
        This is a simplified approach for demonstration
        """
        # Calculate base rotation
        theta_base = math.atan2(y, x)
        
        # Calculate horizontal reach
        r_xy = math.sqrt(x*x + y*y)
        
        # Simple 2-link arm approximation
        # Link lengths (approximate from your URDF)
        L1 = 0.20  # shoulder to elbow
        L2 = 0.20  # elbow to wrist
        
        # Calculate shoulder and elbow angles (simplified 2D IK)
        r = math.sqrt(r_xy*r_xy + z*z)
        
        if r > (L1 + L2):
            self.get_logger().warn('Target out of reach, moving to closest position')
            r = L1 + L2 - 0.01
        
        # Law of cosines
        cos_elbow = (L1*L1 + L2*L2 - r*r) / (2 * L1 * L2)
        cos_elbow = max(-1.0, min(1.0, cos_elbow))  # Clamp
        theta_elbow = math.acos(cos_elbow)
        
        # Shoulder angle
        alpha = math.atan2(z, r_xy)
        beta = math.acos((L1*L1 + r*r - L2*L2) / (2 * L1 * r))
        theta_shoulder = alpha + beta - math.pi/2
        
        # Create joint positions
        positions = [
            theta_base,           # Base rotation
            theta_shoulder,       # Shoulder
            theta_elbow - math.pi,  # Elbow
            -theta_shoulder - theta_elbow + math.pi,  # Wrist (keep level)
            0.0                   # End effector
        ]
        
        self.get_logger().info(f'Moving to XYZ: ({x:.2f}, {y:.2f}, {z:.2f})')
        self.publish_joint_positions(positions)


def main(args=None):
    rclpy.init(args=args)
    node = RVizWaypointController()
    
    print("\n" + "="*60)
    print("RViz WAYPOINT CONTROLLER - INTERACTIVE MODE")
    print("="*60)
    print("\nCommands:")
    print("  1-10       : Move to waypoint (instant)")
    print("  circle     : Circle demo (smooth)")
    print("  wave       : Wave demo (smooth)")
    print("  scan       : Scan demo (smooth)")
    print("  xyz X Y Z  : Move to XYZ coordinates (e.g., 'xyz 0.3 0.2 0.4')")
    print("  list       : List all waypoints")
    print("  q          : Quit")
    print("="*60)
    
    waypoint_keys = list(node.waypoints.keys())
    print("\nAvailable Waypoints:")
    for i, wp in enumerate(waypoint_keys, 1):
        print(f"  {i}. {wp:<15} {node.waypoints[wp]}")
    print()
    
    # Spin in background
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
            elif cmd.startswith('xyz '):
                try:
                    parts = cmd.split()
                    x, y, z = float(parts[1]), float(parts[2]), float(parts[3])
                    node.move_to_xyz(x, y, z)
                except:
                    print("Usage: xyz X Y Z  (e.g., 'xyz 0.3 0.1 0.4')")
            elif cmd.isdigit() and 1 <= int(cmd) <= len(waypoint_keys):
                wp_name = waypoint_keys[int(cmd) - 1]
                node.move_to_waypoint(wp_name)
            else:
                print(f"Unknown command: {cmd}")
    
    except KeyboardInterrupt:
        pass
    
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
