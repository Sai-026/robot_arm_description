#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from std_srvs.srv import Empty
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint
from sensor_msgs.msg import JointState
import tkinter as tk
from tkinter import ttk
import threading
import math

class PickPlaceController(Node):
    def __init__(self):
        super().__init__('pick_place_controller')
        
        # Publishers
        self.traj_pub = self.create_publisher(
            JointTrajectory, 
            '/set_joint_trajectory', 
            10
        )
        
        # Subscribers
        self.joint_sub = self.create_subscription(
            JointState,
            '/joint_states',
            self.joint_callback,
            10
        )
        
        # Service clients for vacuum gripper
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
        
        self.get_logger().info('Pick and Place Controller Ready!')
    
    def joint_callback(self, msg):
        for i, name in enumerate(self.joint_names):
            if name in msg.name:
                idx = msg.name.index(name)
                self.current_joints[i] = msg.position[idx]
    
    def move_joints(self, positions, duration=3.0):
        traj = JointTrajectory()
        traj.joint_names = self.joint_names
        
        point = JointTrajectoryPoint()
        point.positions = positions
        point.time_from_start.sec = int(duration)
        point.time_from_start.nanosec = int((duration % 1) * 1e9)
        
        traj.points = [point]
        self.traj_pub.publish(traj)
        self.get_logger().info(f'Moving to: {positions}')
    
    def gripper_on(self):
        req = Empty.Request()
        future = self.gripper_on_client.call_async(req)
        self.get_logger().info('Gripper ON')
    
    def gripper_off(self):
        req = Empty.Request()
        future = self.gripper_off_client.call_async(req)
        self.get_logger().info('Gripper OFF')
    
    def pick_and_place(self, pick_x, pick_y, pick_z, place_x, place_y, place_z, max_height):
        # This is a simplified sequence using timers for delays
        
        # 1. Home position
        self.move_joints([0.0, 0.0, 0.0, 0.0, 0.0], 2.0)
        
        # 2. Move above pick location (Simple angle calc)
        angle = math.atan2(pick_y, pick_x)
        self.create_timer(2.0, lambda: self.move_joints([angle, -0.5, 1.0, -0.5, 0.0], 2.0))
        
        # 3. Lower to pick
        self.create_timer(4.0, lambda: self.move_joints([angle, -0.3, 0.8, -0.5, 0.0], 2.0))
        
        # 4. Activate gripper
        self.create_timer(6.0, self.gripper_on)
        
        # 5. Lift to max height
        self.create_timer(7.0, lambda: self.move_joints([angle, -0.5, 1.0, -0.5, 0.0], 2.0))
        
        # 6. Move to place location
        place_angle = math.atan2(place_y, place_x)
        self.create_timer(9.0, lambda: self.move_joints([place_angle, -0.5, 1.0, -0.5, 0.0], 3.0))
        
        # 7. Lower to place
        self.create_timer(12.0, lambda: self.move_joints([place_angle, -0.3, 0.8, -0.5, 0.0], 2.0))
        
        # 8. Release gripper
        self.create_timer(14.0, self.gripper_off)
        
        # 9. Return home
        self.create_timer(15.0, lambda: self.move_joints([0.0, 0.0, 0.0, 0.0, 0.0], 3.0))
        
        # Note: In a real robot, you would chain these using callbacks or a state machine,
        # but one-shot timers work for a simple simulation demo.

class PickPlaceGUI:
    def __init__(self, node):
        self.node = node
        self.window = tk.Tk()
        self.window.title("Pick and Place Control")
        self.window.geometry("500x450")
        
        # Title
        title = tk.Label(self.window, text="Pick and Place Controller", 
                        font=("Arial", 14, "bold"))
        title.pack(pady=10)
        
        # Pick position frame
        pick_frame = ttk.LabelFrame(self.window, text="Pick Position", padding=10)
        pick_frame.pack(padx=10, pady=5, fill="x")
