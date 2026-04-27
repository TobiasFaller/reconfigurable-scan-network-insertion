from typing import Dict, List, Union
from py_verilog_parser.verilog import Module, ModuleInstance, IdentifierIndexed


class Interface(object):

	def __init__(self, interface: str, element: 'RsnElement'):
		super().__init__()
		self.interface = interface
		self.element = element
		self.port_names = {}
		self.port_directions = {}
		self.port_sizes = {}

	def get_interface(self) -> str:
		return self.interface

	def get_element(self) -> 'RsnElement':
		return self.element

	def get_port_names(self) -> Dict[str, str]:
		return self.port_names

	def get_port_directions(self) -> Dict[str, str]:
		return self.port_directions

	def get_port_sizes(self) -> Dict[str, int]:
		return self.port_sizes

	def update_port_names(self, names: Dict[str, str]) -> None:
		for key, value in self.port_names.items():
			self.port_names[key] = names.get(key, value)

	def update_port_directions(self, directions: Dict[str, str]) -> None:
		for key, value in self.port_directions.items():
			self.port_directions[key] = directions.get(key, value)

	def update_port_sizes(self, sizes: Dict[str, int]) -> None:
		for key, value in self.port_sizes.items():
			self.port_sizes[key] = sizes.get(key, value)


class RsnInterface(Interface):

	def __init__(self, interface: str, element: 'RsnElement'):
		super().__init__(interface, element)
		self.port_names = {
			f'{self.interface}_scan_in': 'SI',
			f'{self.interface}_scan_out': 'SO',
			f'{self.interface}_select': 'SEL',
			f'{self.interface}_reset': 'RST',
			f'{self.interface}_capture_en': 'CE',
			f'{self.interface}_shift_en': 'SE',
			f'{self.interface}_update_en': 'UE',
			f'{self.interface}_mode': 'MODE',
			f'{self.interface}_clock': 'TCK',
		}
		self.port_directions = {
			f'{self.interface}_scan_in': 'input',
			f'{self.interface}_scan_out': 'output',
			f'{self.interface}_select': 'input',
			f'{self.interface}_reset': 'input',
			f'{self.interface}_capture_en': 'input',
			f'{self.interface}_shift_en': 'input',
			f'{self.interface}_update_en': 'input',
			f'{self.interface}_mode': 'input',
			f'{self.interface}_clock': 'input',
		}
		self.port_sizes = {
			f'{self.interface}_scan_in': 1,
			f'{self.interface}_scan_out': 1,
			f'{self.interface}_select': 1,
			f'{self.interface}_reset': 1,
			f'{self.interface}_capture_en': 1,
			f'{self.interface}_shift_en': 1,
			f'{self.interface}_update_en': 1,
			f'{self.interface}_mode': 1,
			f'{self.interface}_clock': 1,
		}


class BoundaryInterface(Interface):

	def __init__(self, interface: str, element: 'RsnElement'):
		super().__init__(interface, element)
		self.port_names = {
			'data_in': 'I',
			'data_out': 'O',
		}
		self.port_directions = {
			'data_in': 'input',
			'data_out': 'output',
		}
		self.port_sizes = {
			'data_in': 1,
			'data_out': 1,
		}


class FlipFlopInterface(Interface):

	def __init__(self, interface: str, element: 'RsnElement'):
		super().__init__(interface, element)
		self.port_names = {
			'clock': 'CLOCK',
			'async_reset': 'RESET',
			'async_set': 'SET',
			'sync_reset': None,
			'sync_set': None,
			'data_in': 'D',
			'data_out': 'Q',
			'data_out_inv': 'QN',
		}
		self.port_directions = {
			'clock': 'input',
			'async_reset': 'input',
			'async_set': 'input',
			'sync_reset': 'input',
			'sync_set': 'input',
			'data_in': 'input',
			'data_out': 'output',
			'data_out_inv': 'output',
		}
		self.port_sizes = {
			'clock': 1,
			'async_reset': 1,
			'async_set': 1,
			'sync_reset': 1,
			'sync_set': 1,
			'data_in': 1,
			'data_out': 1,
			'data_out_inv': 1,
		}


class DataInterface(Interface):

	def __init__(self, interface: str, element: 'RsnElement'):
		super().__init__(interface, element)
		self.port_names = {
			'data_in': 'DI',
			'data_out': 'DO',
		}
		self.port_directions = {
			'data_in': 'input',
			'data_out': 'output',
		}
		self.port_sizes = {
			'data_in': 1,
			'data_out': 1,
		}


class RsnElement(object):
	def __init__(self, instance_name: str, implementation: str):
		super().__init__()
		self.instance_name = instance_name
		self.implementation = implementation
		self.rsn_interfaces: List[Interface] = []

	def get_name(self) -> str:
		return self.instance_name

	def get_implementation(self) -> str:
		return self.implementation

	def get_rsn_port_name(self, name: str) -> str:
		return self.get_rsn_port_names().get(name, None)

	def get_rsn_port_direction(self, name: str) -> str:
		return self.get_rsn_port_directions().get(name, None)

	def get_rsn_port_size(self, name: str) -> int:
		return self.get_rsn_port_sizes().get(name, None)

	def get_rsn_port_names(self) -> Dict[str, str]:
		result = {}
		for interface in self.rsn_interfaces:
			result.update(interface.get_port_names())
		return result

	def get_rsn_port_directions(self) -> Dict[str, str]:
		result = {}
		for interface in self.rsn_interfaces:
			result.update(interface.get_port_directions())
		return result

	def get_rsn_port_sizes(self) -> Dict[str, int]:
		result = {}
		for interface in self.rsn_interfaces:
			result.update(interface.get_port_sizes())
		return result

	def update_rsn_port_names(self, names: Dict[str, str]) -> None:
		for interface in self.rsn_interfaces:
			interface.update_port_names(names)

	def update_rsn_port_directions(self, directions: Dict[str, str]) -> None:
		for interface in self.rsn_interfaces:
			interface.update_port_directions(directions)

	def update_rsn_port_sizes(self, sizes: Dict[str, int]) -> None:
		for interface in self.rsn_interfaces:
			interface.update_port_sizes(sizes)

	def __repr__(self) -> str:
		return f'{self.get_name()} / {self.get_implementation()} ({type(self).__name__})'


class RsnHostInterface(RsnElement):
	def __init__(self, instance_name: str, implementation: str, target: Union[Module, ModuleInstance]):
		super().__init__(instance_name, implementation)
		self.host_interface = RsnInterface('host', self)
		self.rsn_interfaces = [self.host_interface]

		self.target = target

	def get_target(self) -> Union[Module, ModuleInstance]:
		return self.target

	def get_host_interface(self) -> RsnInterface:
		return self.host_interface


class RsnClientInterface(RsnElement):
	def __init__(self, instance_name: str, implementation: str, target: Union[Module, ModuleInstance]):
		super().__init__(instance_name, implementation)
		self.client_interface = RsnInterface('client', self)
		self.rsn_interfaces = [self.client_interface]

		self.target = target

	def get_target(self) -> Union[Module, ModuleInstance]:
		return self.target

	def get_client_interface(self) -> RsnInterface:
		return self.client_interface


class RsnBoundaryCell(RsnElement):
	def __init__(self, instance_name: str, implementation: str, target: IdentifierIndexed, direction: str):
		super().__init__(instance_name, implementation)
		self.client_interface = RsnInterface('client', self)
		self.boundary_interface = BoundaryInterface('boundary', self)
		self.rsn_interfaces = [self.client_interface, self.boundary_interface]

		self.target = target
		self.direction = direction

	def get_client_interface(self) -> RsnInterface:
		return self.client_interface

	def get_boundary_interface(self) -> Interface:
		return self.boundary_interface

	def get_target(self) -> IdentifierIndexed:
		return self.target

	def get_direction(self) -> str:
		return self.direction


class RsnInternalScanCell(RsnElement):
	def __init__(self, instance_name: str, implementation: str, target: ModuleInstance, variant: str):
		super().__init__(instance_name, implementation)
		self.client_interface = RsnInterface('client', self)
		self.flipflop_interface = FlipFlopInterface('flipflop', self)
		self.rsn_interfaces = [self.client_interface, self.flipflop_interface]
		self.flipflop_interface.update_port_names({
			'clock': None
		})

		self.target_interface = FlipFlopInterface('flipflop', self)
		self.target_interface.update_port_names({
			'clock': None
		})
		self.target = target
		self.variant = variant

	def get_client_interface(self) -> RsnInterface:
		return self.client_interface

	def get_flipflop_interface(self) -> FlipFlopInterface:
		return self.flipflop_interface

	def get_target_interface(self) -> FlipFlopInterface:
		return self.target_interface

	def get_target_port_names(self) -> Dict[str, str]:
		return self.target_interface.get_port_names()

	def get_target_port_directions(self) -> Dict[str, str]:
		return self.target_interface.get_port_directions()

	def get_target_port_sizes(self) -> Dict[str, int]:
		return self.target_interface.get_port_sizes()

	def update_target_port_names(self, names: Dict[str, str]) -> None:
		self.target_interface.update_port_names(names)

	def update_target_port_directions(self, directions: Dict[str, str]) -> None:
		self.target_interface.update_port_directions(directions)

	def update_target_port_sizes(self, sizes: Dict[str, int]) -> None:
		self.target_interface.update_port_sizes(sizes)

	def get_target(self) -> ModuleInstance:
		return self.target

	def get_variant(self) -> str:
		return self.variant


class RsnDataRegister(RsnElement):

	def __init__(self, instance_name: str, implementation: str):
		super().__init__(instance_name, implementation)
		self.client_interface = RsnInterface('client', self)
		self.data_interface = DataInterface('data', self)
		self.rsn_interfaces = [self.client_interface, self.data_interface]

	def get_client_interface(self) -> RsnInterface:
		return self.client_interface

	def get_data_interface(self) -> DataInterface:
		return self.data_interface

	def set_data_size(self, size: int) -> None:
		self.data_interface.update_port_sizes({
			'data_in': size,
			'data_out': size
		})

	def get_data_size(self) -> int:
		return self.data_interface.port_sizes['data_in']


class RsnSib(RsnElement):

	def __init__(self, instance_name: str, implementation: str):
		super().__init__(instance_name, implementation)
		self.client_interface = RsnInterface('client', self)
		self.host_interface = RsnInterface('host', self)
		self.rsn_interfaces = [self.client_interface, self.host_interface]

		self.host_interface.update_port_names({
			'host_scan_in': 'toSI',
			'host_scan_out': 'fromSO',
			'host_select': 'toSEL',
			'host_reset': 'toRST',
			'host_capture_en': 'toCE',
			'host_shift_en': 'toSE',
			'host_update_en': 'toUE',
			'host_mode': 'toMODE',
			'host_clock': 'toTCK',
		})
		self.host_interface.update_port_directions({
			'host_scan_in': 'output',
			'host_scan_out': 'input',
			'host_select': 'output',
			'host_reset': 'output',
			'host_capture_en': 'output',
			'host_shift_en': 'output',
			'host_update_en': 'output',
			'host_mode': 'output',
			'host_clock': 'output',
		})

	def get_client_interface(self) -> RsnInterface:
		return self.client_interface

	def get_host_interface(self) -> RsnInterface:
		return self.host_interface
