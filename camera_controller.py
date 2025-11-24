from vrchat_instance import VRChatInstance
from pythonosc import udp_client
from controller_handler import ControllerHandler, Actions, Modes, Sticks, Trigger
import numpy as np
from pyquaternion import Quaternion
import math

class CameraController:
	def __init__(self, vrchat_instance: VRChatInstance, osc_client: udp_client.SimpleUDPClient, controller_handler: ControllerHandler):
		self.vrchat_instance = vrchat_instance
		self.osc_client = osc_client
		self.controller_handler = controller_handler

		self.camera_position = np.array([0.0, 0.0, 0.0])
		self.camera_rotation_x = 0
		self.camera_rotation_y = 0

	def update(self):
		if not self.controller_handler.has_change():
			return
		
		if self.controller_handler.check_action(Actions.TakePhoto):
			self.osc_client.send_message("/usercamera/Capture", True)

		if self.controller_handler.has_analog_input():
			motion = np.array([
				self.controller_handler.get_stick_value(Sticks.Left)[0],
				self.controller_handler.get_trigger_value(Trigger.Right) - self.controller_handler.get_trigger_value(Trigger.Left),
				self.controller_handler.get_stick_value(Sticks.Left)[1],
			])

			rotate_speed = 0.06 if self.controller_handler.check_mode(Modes.FastRotate) else 0.02

			self.camera_rotation_x += self.controller_handler.get_stick_value(Sticks.Right)[1] * -rotate_speed
			self.camera_rotation_y += self.controller_handler.get_stick_value(Sticks.Right)[0] * rotate_speed

			rotation_y = Quaternion._from_axis_angle(
				np.array([0.0, 1.0, 0.0]),
				self.camera_rotation_y
			)
			rotation_x = Quaternion._from_axis_angle(
				np.array([1.0, 0.0, 0.0]),
				self.camera_rotation_x
			)

			camera_rotation = rotation_y * rotation_x

			# print(motion, camera_rotation.rotate(motion))

			motion_length = np.linalg.norm(motion)
			rad2deg = 180 / math.pi
			move_speed = 0.3 if self.controller_handler.check_mode(Modes.FastMove) else 0.1

			if motion_length > 0:
				motion_direction = motion / motion_length
				self.camera_position += camera_rotation.rotate(motion_direction) * motion_length * move_speed

			self.osc_client.send_message("/usercamera/Pose", [
				float(self.camera_position[0]),
				float(self.camera_position[1]),
				float(self.camera_position[2]),
				float(self.camera_rotation_x * rad2deg),
				float(self.camera_rotation_y * rad2deg),
				float(0),
			])