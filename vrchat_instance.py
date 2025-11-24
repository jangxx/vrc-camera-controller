from pydantic import BaseModel


class VRChatInstance(BaseModel):
	name: str
	mdns_name: str
	osc_port: int
	oscquery_port: int