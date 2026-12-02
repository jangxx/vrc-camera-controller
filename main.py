import time
from typing import Optional
from pyxboxcontroller import XboxController, XboxControllerState
from pythonosc import udp_client
from zeroconf import ServiceBrowser, ServiceListener, Zeroconf
import requests
from pydantic import BaseModel

from controller_handler import ControllerHandler
from vrchat_instance import VRChatInstance
from camera_controller import CameraController

running_vrchat_instances: dict[str, tuple[VRChatInstance, udp_client.SimpleUDPClient]] = {}
active_controller: Optional[CameraController] = None

class OSCJsonListener(ServiceListener):
	def remove_service(self, zc: Zeroconf, type_: str, name: str) -> None:
		global active_controller

		del running_vrchat_instances[name]

		if active_controller is not None and active_controller.vrchat_instance.mdns_name == name:
			if len(running_vrchat_instances) > 0:
				instance_info, osc_client = next(iter(running_vrchat_instances.values()))

				active_controller = CameraController(
					vrchat_instance=instance_info,
					osc_client=osc_client,
					controller_handler=controller_handler,
				)
				print(f"Set active VRChat instance to: {instance_info.name}")

	def add_service(self, zc: Zeroconf, type_: str, name: str) -> None:
		global active_controller

		if not name.startswith("VRChat-Client"):
			return

		info = zc.get_service_info(type_, name)
		oscquery_port = info.port # type: ignore

		try:
			host_info_req = requests.get(f"http://127.0.0.1:{oscquery_port}/?HOST_INFO")
			host_info_req.raise_for_status()

			host_info = host_info_req.json()

			instance_info = VRChatInstance(
				name=host_info["NAME"],
				mdns_name=name,
				osc_port=host_info["OSC_PORT"],
				oscquery_port=oscquery_port,
			)

			osc_client=udp_client.SimpleUDPClient(host_info["OSC_IP"], host_info["OSC_PORT"])

			running_vrchat_instances[name] = ( instance_info, osc_client )

			print(f"Added VRChat instance with name: {instance_info.name}, OSC port: {instance_info.osc_port}, OSCQuery port: {instance_info.oscquery_port}")

			if active_controller is None:
				active_controller = CameraController(
					vrchat_instance=instance_info,
					osc_client=osc_client,
					controller_handler=controller_handler,
				)
				print(f"Set active VRChat instance to: {instance_info.name}")
		except Exception as e:
			print("Error fetching OSQQuery data", e)

zeroconf = Zeroconf()
listener = OSCJsonListener()
browser = ServiceBrowser(zeroconf, "_oscjson._tcp.local.", listener)

controller_handler = ControllerHandler()

try:
	step = 1 / 60

	start = time.monotonic()

	while True:
		controller_handler.update()

		if active_controller is not None:
			active_controller.update()

		sleep = step - (time.monotonic() - start)

		if sleep > 0:
			time.sleep(sleep)
			
		start = time.monotonic()
finally:
	zeroconf.close()