#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from gazebo_msgs.srv import SpawnEntity, DeleteEntity
from geometry_msgs.msg import Pose
import tkinter as tk
from tkinter import ttk
import threading

class BoxSpawner(Node):
    def __init__(self):
        super().__init__('box_spawner')
        
        self.spawn_client = self.create_client(SpawnEntity, '/spawn_entity')
        self.delete_client = self.create_client(DeleteEntity, '/delete_entity')
        
        while not self.spawn_client.wait_for_service(timeout_sec=1.0):
            self.get_logger().info('Waiting for spawn service...')
        
        self.box_counter = 0
        self.boxes = {}
        
        self.get_logger().info('Box Spawner Ready!')
    
    def spawn_box(self, x, y, z, size=0.05):
        box_name = f'box_{self.box_counter}'
        self.box_counter += 1
        
        sdf = f'''<?xml version="1.0"?>
<sdf version="1.6">
  <model name="{box_name}">
    <pose>{x} {y} {z + size/2} 0 0 0</pose>
    <link name="link">
      <inertial>
        <mass>0.1</mass>
        <inertia>
          <ixx>0.000166667</ixx>
          <ixy>0</ixy>
          <ixz>0</ixz>
          <iyy>0.000166667</iyy>
          <iyz>0</iyz>
          <izz>0.000166667</izz>
        </inertia>
      </inertial>
      <collision name="collision">
        <geometry>
          <box>
            <size>{size} {size} {size}</size>
          </box>
        </geometry>
        <surface>
          <contact>
            <collide_bitmask>0xffff</collide_bitmask>
          </contact>
          <friction>
            <ode>
              <mu>1.0</mu>
              <mu2>1.0</mu2>
            </ode>
          </friction>
        </surface>
      </collision>
      <visual name="visual">
        <geometry>
          <box>
            <size>{size} {size} {size}</size>
          </box>
        </geometry>
        <material>
          <ambient>0.8 0.2 0.2 1</ambient>
          <diffuse>0.8 0.2 0.2 1</diffuse>
        </material>
      </visual>
    </link>
  </model>
</sdf>'''
        
        req = SpawnEntity.Request()
        req.name = box_name
        req.xml = sdf
        req.robot_namespace = ''
        req.initial_pose = Pose()
        
        future = self.spawn_client.call_async(req)
        rclpy.spin_until_future_complete(self, future)
        
        if future.result() is not None:
            self.get_logger().info(f'Spawned {box_name} at ({x}, {y}, {z})')
            self.boxes[box_name] = (x, y, z)
            return box_name
        else:
            self.get_logger().error(f'Failed to spawn {box_name}')
            return None
    
    def delete_box(self, box_name):
        req = DeleteEntity.Request()
        req.name = box_name
        
        future = self.delete_client.call_async(req)
        rclpy.spin_until_future_complete(self, future)
        
        if future.result() is not None:
            self.get_logger().info(f'Deleted {box_name}')
            if box_name in self.boxes:
                del self.boxes[box_name]
        else:
            self.get_logger().error(f'Failed to delete {box_name}')

class BoxSpawnerGUI:
    def __init__(self, node):
        self.node = node
        self.window = tk.Tk()
        self.window.title("Box Spawner Control")
        self.window.geometry("400x300")
        
        # Title
        title = tk.Label(self.window, text="Spawn Boxes in Workspace", 
                        font=("Arial", 14, "bold"))
        title.pack(pady=10)
        
        # Input frame
        input_frame = ttk.LabelFrame(self.window, text="Box Position", padding=10)
        input_frame.pack(padx=10, pady=10, fill="x")
        
        # X coordinate
        ttk.Label(input_frame, text="X (meters):").grid(row=0, column=0, sticky="w", pady=5)
        self.x_entry = ttk.Entry(input_frame, width=15)
        self.x_entry.grid(row=0, column=1, pady=5)
        self.x_entry.insert(0, "0.3")
        
        # Y coordinate
        ttk.Label(input_frame, text="Y (meters):").grid(row=1, column=0, sticky="w", pady=5)
        self.y_entry = ttk.Entry(input_frame, width=15)
        self.y_entry.grid(row=1, column=1, pady=5)
        self.y_entry.insert(0, "0.0")
        
        # Z coordinate
        ttk.Label(input_frame, text="Z (meters):").grid(row=2, column=0, sticky="w", pady=5)
        self.z_entry = ttk.Entry(input_frame, width=15)
        self.z_entry.grid(row=2, column=1, pady=5)
        self.z_entry.insert(0, "0.0")
        
        # Size
        ttk.Label(input_frame, text="Size (meters):").grid(row=3, column=0, sticky="w", pady=5)
        self.size_entry = ttk.Entry(input_frame, width=15)
        self.size_entry.grid(row=3, column=1, pady=5)
        self.size_entry.insert(0, "0.05")
        
        # Buttons
        button_frame = tk.Frame(self.window)
        button_frame.pack(pady=10)
        
        spawn_btn = ttk.Button(button_frame, text="Spawn Box", 
                               command=self.spawn_box_callback)
        spawn_btn.grid(row=0, column=0, padx=5)
        
        clear_btn = ttk.Button(button_frame, text="Clear All Boxes", 
                              command=self.clear_all_callback)
        clear_btn.grid(row=0, column=1, padx=5)
        
        # Status
        self.status_label = tk.Label(self.window, text="Ready", 
                                     fg="green", font=("Arial", 10))
        self.status_label.pack(pady=5)
        
        # Info
        info_text = "Workspace radius: 0.6m (red circle)\nPlace boxes within the red circle"
        info_label = tk.Label(self.window, text=info_text, 
                             fg="blue", font=("Arial", 9))
        info_label.pack(pady=5)
    
    def spawn_box_callback(self):
        try:
            x = float(self.x_entry.get())
            y = float(self.y_entry.get())
            z = float(self.z_entry.get())
            size = float(self.size_entry.get())
            
            # Check if within workspace
            distance = (x**2 + y**2)**0.5
            if distance > 0.6:
                self.status_label.config(text="Warning: Outside workspace!", fg="red")
            else:
                self.status_label.config(text="Spawning box...", fg="orange")
            
            box_name = self.node.spawn_box(x, y, z, size)
            
            if box_name:
                self.status_label.config(text=f"Spawned {box_name}", fg="green")
            else:
                self.status_label.config(text="Failed to spawn box", fg="red")
                
        except ValueError:
            self.status_label.config(text="Invalid input values!", fg="red")
    
    def clear_all_callback(self):
        boxes_to_delete = list(self.node.boxes.keys())
        for box_name in boxes_to_delete:
            self.node.delete_box(box_name)
        self.status_label.config(text="All boxes cleared", fg="green")
    
    def run(self):
        self.window.mainloop()

def main(args=None):
    rclpy.init(args=args)
    
    node = BoxSpawner()
    gui = BoxSpawnerGUI(node)
    
    # Run ROS2 spinning in separate thread
    spin_thread = threading.Thread(target=rclpy.spin, args=(node,), daemon=True)
    spin_thread.start()
    
    # Run GUI in main thread
    gui.run()
    
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
