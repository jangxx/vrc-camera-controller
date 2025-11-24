from pyxboxcontroller import XboxController, XboxControllerState
import numpy as np
from enum import Enum, auto
import math

class Actions(Enum):
	TakePhoto = auto()

class Modes(Enum):
	FastMove = auto()
	FastRotate = auto()

class Sticks(Enum):
	Left = auto()
	Right = auto()

class Trigger(Enum):
	Left = auto()
	Right = auto()

def apply_deadzone(value):
	if abs(value) < 0.15:
		return 0
	else:
		return value

class ControllerHandler:
	def __init__(self):
		self._controller = XboxController(0)
		self._current_state = self._controller.state.default_state()
		self._last_packet_number = -1
		self._has_change = False
		self._has_analog_input = False

		self._action_flags: dict[Actions, bool] = {
			Actions.TakePhoto: False,
		}
		self._mode_flags: dict[Modes, bool] = {
			Modes.FastMove: False,
			Modes.FastRotate: False,
		}
		self._button_down: dict[str, bool] = {
			"a": False,
		}

	# prevent a held button from triggering multiple actions by detecting the raising edge
	def _update_button_pressed(self, button_name: str) -> bool:
		current = self._current_state.buttons[button_name]
		previous = self._button_down[button_name]

		if current and not previous:
			self._button_down[button_name] = True
			return True
		else:
			self._button_down[button_name] = current
			return False

	def update(self):
		self._current_state = self._controller.state

		analog_inputs = (
			abs(apply_deadzone(self._current_state.l_thumb_x))
			+ abs(apply_deadzone(self._current_state.l_thumb_y))
			+ abs(apply_deadzone(self._current_state.r_thumb_x))
			+ abs(apply_deadzone(self._current_state.r_thumb_y))
			+ abs(apply_deadzone(self._current_state.l_trigger))
			+ abs(apply_deadzone(self._current_state.r_trigger))
		)

		self._has_analog_input = analog_inputs > 0

		if self._last_packet_number != self._current_state.packet_number or self._has_analog_input:
			self._last_packet_number = self._current_state.packet_number
			self._has_change = True

			if self._update_button_pressed("a"):
				self._action_flags[Actions.TakePhoto] = True

			self._mode_flags[Modes.FastMove] = self._current_state.rb
			self._mode_flags[Modes.FastRotate] = self._current_state.lb
		else:
			self._has_change = False
			
	def has_change(self) -> bool:
		return self._has_change
	
	def has_analog_input(self) -> bool:
		return self._has_analog_input

	def check_action(self, action: Actions) -> bool:
		if self._action_flags.get(action, False):
			self._action_flags[action] = False
			return True
		return False
	
	def check_mode(self, mode: Modes) -> bool:
		return self._mode_flags.get(mode, False)

	def get_stick_value(self, stick: Sticks) -> np.ndarray:
		match (stick):
			case Sticks.Left:
				return np.array([
					apply_deadzone(self._current_state.l_thumb_x), 
					apply_deadzone(self._current_state.l_thumb_y)
				])
			case Sticks.Right:
				return np.array([
					apply_deadzone(self._current_state.r_thumb_x), 
					apply_deadzone(self._current_state.r_thumb_y)
				])

		return np.array([0.0, 0.0])
	
	def get_trigger_value(self, trigger: Trigger) -> float:
		match (trigger):
			case Trigger.Left:
				return apply_deadzone(self._current_state.l_trigger)
			case Trigger.Right:
				return apply_deadzone(self._current_state.r_trigger)

		return 0.0