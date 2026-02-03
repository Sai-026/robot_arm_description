#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import JointState
import serial
import time
import math

# CONFIGURATION
SERIAL_PORT = '/dev/ttyUSB0'  # Check your port (Windows: 'COM3', Linux: '/dev/ttyUSB0')
BAUD_RATE = 115200

class SerialBridge(Node):
    def __init__(self):
        super().__init__('serial_bridge')
        
        # Subscribe to joint states (from Gazebo or Sliders)
        self.subscription = self.create_subscription(
            JointState,
            '/joint_states',
            self.listener_callback,
            10)
            
        # Initialize Serial Connection
        try:
            self.ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
            self.get_logger().info(f'Connected to Physical Robot on {SERIAL_PORT}')
            time.sleep(2)  # Wait for Arduino to reset
        except serial.SerialException as e:
            self.get_logger().error(f'Could not open serial port: {e}')
            self.ser = None

        # Order of joints matching your Arduino code
        self.joint_order = [
            'bottom2shoulder_joint',  # Base
            'shoulder2elbow0_joint',  # Shoulder
            'elbow02elbow1_joint',    # Elbow
            'elbow12wrist_joint',     # Wrist Pitch
            'wrist2end_joint'         # Wrist Roll
        ]

    def listener_callback(self, msg):
        if self.ser is None:
            return

        # Extract positions in the correct order
        angles_deg = []
        try:
            for name in self.joint_order:
                if name in msg.name:
                    index = msg.name.index(name)
                    angle_rad = msg.position[index]
                    
                    # Convert Radians to Degrees (Physical servos usually use degrees)
                    angle_deg = int(math.degrees(angle_rad))
                    
                    # OPTIONAL: Map to Servo Range (0-180) if needed
                    # angle_deg = map_range(angle_deg, -90, 90, 0, 180)
                    
                    angles_deg.append(angle_deg)
            
            if len(angles_deg) == 5:
                # Format string: "J1,J2,J3,J4,J5\n" (Comma separated)
                command = f"{angles_deg[0]},{angles_deg[1]},{angles_deg[2]},{angles_deg[3]},{angles_deg[4]}\n"
                
                # Send to Arduino
                self.ser.write(command.encode('utf-8'))
                # self.get_logger().info(f'Sent: {command.strip()}')

        except Exception as e:
            self.get_logger().warn(f'Error processing joints: {e}')

def main(args=None):
    rclpy.init(args=args)
    node = SerialBridge()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
