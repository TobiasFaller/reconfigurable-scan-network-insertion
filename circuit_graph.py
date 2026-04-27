from dataclasses import dataclass, field
from typing import List, Dict, Union
from itertools import chain
from collections import defaultdict
from dataclasses_json import dataclass_json

import math

from py_verilog_parser.verilog import Module, Identifier, IdentifierIndexed, IdentifierSliced, Concatenation, Number
from py_verilog_parser.verilog import ModuleElement, InputDeclaration, OutputDeclaration, NetDeclaration, ContinuousAssign, ModuleInstance

@dataclass_json
@dataclass
class Node:
	type: str = ''
	sub_type: str = ''
	names: List[str] = field(default_factory=lambda: [])
	inputs: Dict[str, List[str]] = field(default_factory=lambda: defaultdict(list))
	outputs: Dict[str, List[str]] = field(default_factory=lambda: defaultdict(list))

@dataclass_json
@dataclass
class Graph:
	names: Dict[str, Node] = field(default_factory=lambda: {})
	elements: List[Node] = field(default_factory=lambda: [])
	inputs: List[Node] = field(default_factory=lambda: [])
	outputs: List[Node] = field(default_factory=lambda: [])
	wires: List[Node] = field(default_factory=lambda: [])
	assignments: List[Node] = field(default_factory=lambda: [])
	constants: List[Node] = field(default_factory=lambda: [])
	gates: List[Node] = field(default_factory=lambda: [])
	modules: List[Node] = field(default_factory=lambda: [])

def convert_to_graph(top: str, modules: Dict[str, Module]) -> Graph:
	graph = Graph()
	_convert_to_graph(graph, top, modules, '')

	# Find common names for element by using shared sets
	common_names = {}
	for element in graph.elements:
		for name in element.names:
			if name in common_names:
				names = common_names[name]
				break
		else:
			names = set()

		names.update(element.names)
		for name in element.names:
			common_names[name] = names

	# Assign the common names to all elements
	for name, names in common_names.items():
		if name in graph.names:
			graph.names[name].names = names

	return graph

def _convert_to_graph(graph: Graph, name: Module, modules: Dict[str, Module], prefix: str = ''):
	def _prefix(name: str) -> str:
		if prefix != '':
			return f'{prefix}/{name}'
		return str(name)

	def _add_node(name: str, type: str, sub_type: str='') -> Node:
		node = Node(type=type, sub_type=sub_type, names=[name])
		graph.elements += [node]
		graph.names[name] = node
		return node

	def _get_constant(constant: int) -> int:
		if constant not in graph.names:
			graph.constants += [_add_node(str(constant), 'constant')]
		return str(constant)

	def _get_names(element, module) -> List[str]:
		if isinstance(element, Identifier):
			target = module.get_identifier_target(element)
			indices = [0] if target.range is None else target.range.to_indices()
			return [_prefix(f'{element.name} [{index}]') for index in indices]
		elif isinstance(element, IdentifierIndexed):
			return [_prefix(f'{element.name} [{element.index}]')]
		elif isinstance(element, IdentifierSliced):
			start = element.range.start.as_integer()
			end = element.range.end.as_integer()
			sign = int(math.copysign(1, end-start))
			return [_prefix(f'{element.name} [{index}]') \
				for index in range(start, end + sign, sign)]
		elif isinstance(element, Concatenation):
			return list(chain.from_iterable([_get_names(e, module) for e in element.elements]))
		elif isinstance(element, Number):
			return [_get_constant(constant) for constant in element.as_bits_msb_first()]

	module = modules[name]

	for input in module.input_declarations:
		for identifier in input.net_names:
			start = 0 if input.range is None else input.range.start.as_integer()
			end = 0 if input.range is None else input.range.end.as_integer()
			sign = int(math.copysign(1, end-start))
			for index in range(start, end + sign, sign):
				graph.inputs += [_add_node(_prefix(f'{identifier.name} [{index}]'), 'input')]

	for output in module.output_declarations:
		for identifier in output.net_names:
			start = 0 if output.range is None else output.range.start.as_integer()
			end = 0 if output.range is None else output.range.end.as_integer()
			sign = int(math.copysign(1, end-start))
			for index in range(start, end + sign, sign):
				graph.outputs += [_add_node(_prefix(f'{identifier.name} [{index}]'), 'output')]

	for net in module.net_declarations:
		for identifier in net.net_names:
			start = 0 if net.range is None else net.range.start.as_integer()
			end = 0 if net.range is None else net.range.end.as_integer()
			sign = int(math.copysign(1, end-start))
			for index in range(start, end + sign, sign):
				graph.wires += [_add_node(_prefix(f'{identifier.name} [{index}]'), 'net')]

	for index, assignment in enumerate(module.assignments):
		left = _get_names(assignment.left, module)
		right = _get_names(assignment.right, module)
		assert len(left) == len(right)
		for elem_index, (elem_left, elem_right) in enumerate(zip(left, right)):
			name = f'assignment_{index}_{elem_index}'
			node = _add_node(_prefix(name), 'assignment')
			graph.assignments += [node]
			node.outputs['0'] = [ str(elem_left) ]
			node.inputs['1'] = [ str(elem_right) ]
			graph.names[str(elem_left)].inputs['1'] += [ _prefix(f'{name}/0 [0]') ]
			graph.names[str(elem_right)].outputs['0'] += [ _prefix(f'{name}/1 [0]') ]

	for instance in module.module_instances:
		default = {
			'tie0': ({'0': 'O'}, False),
			'tie1': ({'0': 'O'}, False),
			'tieX': ({'0': 'O'}, False),
			'not': ({'0': 'O', '1': 'I'}, False),
			'buf': ({'0': 'O', '1': 'I'}, False),
			'and': ({'0': 'O'}, True),
			'nand': ({'0': 'O'}, True),
			'or': ({'0': 'O'}, True),
			'nor': ({'0': 'O'}, True),
			'xor': ({'0': 'O'}, True),
			'xnor': ({'0': 'O'}, True),
			'flipflop': ({
				'D': 'I', 'CLOCK': 'I', 'SET': 'I', 'RESET': 'I',
				'Q': 'O', 'QN': 'O'
            }, False),
			'latch': ({
				'D': 'I', 'ENABLE': 'I', 'SET': 'I', 'RESET': 'I',
				'Q': 'O', 'QN': 'O'
            }, False),
			'clockgate': ({
				'CLOCK': 'I', 'GATE': 'I', 'GATEDCLOCK': 'O'
            }, False),
		}.get(str(instance.module_name), None)

		if default is not None:
			ports, infine_inputs = default

			node = _add_node(_prefix(instance.instance_name), 'gate', str(instance.module_name))
			graph.gates += [node]
			for key, value in instance.ports.items():
				if isinstance(key, int):
					if str(key) not in ports and not infine_inputs:
						raise ValueError(f'Port {key} was not found for instance {instance.instance_name} ({instance.module_name})')
				else:
					if str(key) not in ports:
						raise ValueError(f'Port {key} was not found for instance {instance.instance_name} ({instance.module_name})')

				value = _get_names(value, module)
				assert len(value) == 1

				port_type = ports[str(key)] if str(key) in ports else 'I'
				if port_type == 'I':
					node.inputs[str(key)] = [ str(value[0]) ]
					# graph.names[_prefix(f'{instance.instance_name}/{key} [0]')].inputs['1'] += [ str(value[0]) ]
					graph.names[str(value[0])].outputs['0'] += [ _prefix(f'{instance.instance_name}/{key} [0]') ]
				else:
					node.outputs[str(key)] = [ str(value[0]) ]
					# graph.names[_prefix(f'{instance.instance_name}/{key} [0]')].outputs['0'] += [ str(value[0]) ]
					graph.names[str(value[0])].inputs['1'] += [ _prefix(f'{instance.instance_name}/{key} [0]') ]

		elif str(instance.module_name) in modules:
			_convert_to_graph(graph, str(instance.module_name), modules, _prefix(instance.instance_name))

			child = modules[str(instance.module_name)]
			ports = {}
			for input in child.input_declarations:
				for name in input.net_names:
					start = 0 if input.range is None else input.range.start.as_integer()
					end = 0 if input.range is None else input.range.end.as_integer()
					ports[str(name)] = ('I', start, end)
			for output in child.output_declarations:
				for name in output.net_names:
					start = 0 if output.range is None else output.range.start.as_integer()
					end = 0 if output.range is None else output.range.end.as_integer()
					ports[str(name)] = ('O', start, end)

			node = _add_node(_prefix(instance.instance_name), 'module', str(instance.module_name))
			graph.modules += [node]
			for key, value in instance.ports.items():
				if str(key) not in ports:
					raise ValueError(f'Port {key} was not found for instance {instance.instance_name} ({instance.module_name})')

				port_type, start, end = ports[str(key)]
				sign = int(math.copysign(1, end-start))
				expression = _get_names(value, module)
				assert len(expression) == abs(start-end) + 1

				for index, value in zip(range(start, end + sign, sign), expression):
					if port_type == 'I':
						node.inputs[f'{key} [{index}]'] = [ str(value) ]
						graph.names[_prefix(f'{instance.instance_name}/{key} [{index}]')].inputs['1'] += [ str(value) ]
						graph.names[str(value)].outputs['0'] += [ _prefix(f'{instance.instance_name}/{key} [{index}]') ]
					else:
						node.outputs[f'{key} [{index}]'] = [ str(value) ]
						graph.names[_prefix(f'{instance.instance_name}/{key} [{index}]')].outputs['0'] += [ str(value) ]
						graph.names[str(value)].inputs['1'] += [ _prefix(f'{instance.instance_name}/{key} [{index}]') ]

		else:
			raise ValueError(f'Module {instance.module_name} not found')

def convert_to_verilog(name: str, graph: Graph) -> Module:
	ports: List[Union[Identifier]] = []
	items: List[ModuleElement] = []

	for port in graph.inputs:
		ports.append(Identifier(port.names[0]))
		items.append(InputDeclaration([Identifier(port.names[0])], None))

	for port in graph.outputs:
		ports.append(Identifier(port.names[0]))
		items.append(OutputDeclaration([Identifier(port.names[0])], None))

	for wire in graph.wires:
		items.append(NetDeclaration([Identifier(wire.names[0])], None))

	for assignment in graph.assignments:
		left = Concatenation()
		right = Concatenation()
		for _, connections in assignment.outputs.items():
			left.elements.append(Identifier(connections[0]))
		for _, connections in assignment.inputs.items():
			right.elements.append(Identifier(connections[0]))
		items.append(ContinuousAssign(left, right))

	for element in [*graph.gates, *graph.modules]:
		instance_ports = {}
		for port_name, connections in element.inputs.items():
			instance_ports[Identifier(port_name)] = Identifier(connections[0])
		for port_name, connections in element.outputs.items():
			instance_ports[Identifier(port_name)] = Identifier(connections[0])
		items.append(ModuleInstance(Identifier(element.sub_type), Identifier(element.names[0]), instance_ports))

	return Module(Identifier(name), ports, items)
