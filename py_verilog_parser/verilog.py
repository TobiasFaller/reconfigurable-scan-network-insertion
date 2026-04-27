# Copyright (c) 2018-2021 T. {Benz,Kramer}.
# Copyright (c) 2016 Tobias Faller
#
# This file is part of verilog-parser
# (see https://codeberg.org/tok/py-verilog-parser).
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as
# published by the Free Software Foundation, either version 3 of the
# License, or (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU Affero General Public License for more details.
#
# You should have received a copy of the GNU Affero General Public License
# along with this program. If not, see <http://www.gnu.org/licenses/>.

from typing import Dict, List, Tuple, Optional, Union
from math import copysign
from lark import Token

class Number:

	def __init__(self, length: Optional[int], base: Optional[str], mantissa: str):
		assert isinstance(mantissa, str) and not isinstance(mantissa, Token), "Mantissa is expected to be a string."
		assert length is None or isinstance(length, int)
		assert base is None or (base in ['h', 'b', 'd', 'o'] and not isinstance(base, Token))
		assert base is not None or self._is_int(mantissa, base)

		self.length = length
		self.base = base
		self.mantissa = mantissa

	def _is_int(self, mantissa: str, base: str) -> bool:
		base_map = {
			'h': 16,
			'b': 2,
			'd': 10,
			'o': 8
		}

		mantissa = mantissa.replace('x', '0').replace('X', '0')

		if base is None:
			int_base = 10
		else:
			base = base.lower()
			assert base in base_map, "Unknown base: '{}'".format(base)
			int_base = base_map[base]

		try:
			int(mantissa, base=int_base)
			return True
		except ValueError:
			return False

	def as_integer(self) -> int:
		base_map = {
			'h': 16,
			'b': 2,
			'd': 10,
			'o': 8
		}

		if self.base is None:
			int_base = 10
		else:
			base = self.base.lower()
			assert base in base_map, "Unknown base: '{}'".format(base)
			int_base = base_map[base]

		return int(self.mantissa, base=int_base)

	def __int__(self):
		return self.as_integer()

	def as_bits_lsb_first(self):
		"""
		Get integer value as a list of bits.
		If the length of the Number is not None then the list is either extended or truncated to the given length.
		Extension is sign extended.

		>>> Number(None, None, '12').as_bits_lsb_first()
		[0, 0, 1, 1]
		"""
		value = self.as_integer()
		x = value
		bits = []
		while x != 0:
			bits.append(x & 1)
			x //= 2

		if self.length is not None:
			if len(bits) < self.length:
				sign = 1 if value < 0 else 0
				# Extend.
				bits.extend([sign] * (self.length - len(bits)))
			elif len(bits) > self.length:
				# Truncate
				bits = bits[0:self.length]

		return bits

	def as_bits_msb_first(self):
		"""
		>>> Number(None, None, '12').as_bits_msb_first()
		[1, 1, 0, 0]
		>>> Number(5, None, '12').as_bits_msb_first()
		[0, 1, 1, 0, 0]
		>>> Number(3, None, '12').as_bits_msb_first()
		[1, 0, 0]
		>>> Number(3, 'h', 'c').as_bits_msb_first()
		[1, 0, 0]
		"""
		return list(reversed(self.as_bits_lsb_first()))

	def __repr__(self):
		if self.base is None:
			return "{}".format(self.as_integer())
		elif self.length is None:
			return "'{}{}".format(self.base, self.mantissa)
		else:
			return "{}'{}{}".format(self.length, self.base, self.mantissa)

	def __eq__(self, other: object) -> bool:
		return False if not isinstance(other, Range) else \
			self.base == other.base and self.length == other.length and self.mantissa == other.mantissa

	def __hash__(self) -> int:
		return hash(self.base) << 4 ^ hash(self.length) << 2 ^ hash(self.mantissa)


class Range:

	def __init__(self, start: Number, end: Number):
		assert isinstance(start, Number)
		assert isinstance(end, Number)

		self.start = start
		self.end = end

	def to_indices(self):
		"""
		Convert to list of indices in the range.

		>>> Range(Number(None, None, '2'), Number(None, None, '0')).to_indices()
		[2, 1, 0]
		>>> Range(Number(None, None, '5'), Number(None, None, '10')).to_indices()
		[5, 6, 7, 8, 9, 10]
		"""
		start = self.start.as_integer()
		end = self.end.as_integer()
		if start > end:
			return list(reversed(range(end, start + 1)))
		else:
			return list(range(start, end + 1))

	def get_size(self):
		"""
		>>> Range(Number(None, None, '2'), Number(None, None, '0')).get_size()
		3
		>>> Range(Number(None, None, '5'), Number(None, None, '10')).get_size()
		6
		"""
		start = self.start.as_integer()
		end = self.end.as_integer()
		return abs(start - end) + 1

	def get_index_order(self) -> str:
		"""
		Returns 1 for ascending indices and -1 for descending,
		0 if the range is only one element.

		>>> Range(Number(None, None, '2'), Number(None, None, '0')).get_index_order()
		-1
		>>> Range(Number(None, None, '5'), Number(None, None, '10')).get_index_order()
		1
		>>> Range(Number(None, None, '5'), Number(None, None, '5')).get_index_order()
		0
		"""
		start = self.start.as_integer()
		end = self.end.as_integer()
		return 0 if start == end else int(copysign(1, end - start))

	def __repr__(self):
		"""
		>>> Range(Number(None, None, '2'), Number(None, None, '0')).__repr__()
		'[2:0]'
		>>> Range(Number(None, None, '5'), Number(None, None, '10')).__repr__()
		'[5:10]'
		>>> Range(Number(None, None, '5'), Number(None, None, '5')).__repr__()
		'[5:5]'
		"""
		return "[{}:{}]".format(self.start, self.end)

	def __eq__(self, other: object) -> bool:
		return False if not isinstance(other, Range) else \
			self.start == other.start and self.end == other.end

	def __hash__(self) -> int:
		return hash(self.start) << 2 ^ hash(self.end)

class Identifier:

	def __init__(self, name: str):
		assert isinstance(name, str) and not isinstance(name, Token)

		self.name = name

	def __repr__(self):
		"""
		>>> Identifier('test').__repr__()
		'test'
		"""
		return self.name

	def __eq__(self, other: object) -> bool:
		return False if not isinstance(other, Identifier) else \
			self.name == other.name

	def __hash__(self) -> int:
		return hash(self.name)


class IdentifierIndexed:

	def __init__(self, name: str, index: Number):
		assert isinstance(name, str) and not isinstance(name, Token)
		assert isinstance(index, Number)

		self.name = name
		self.index = index

	def __repr__(self):
		"""
		>>> IdentifierIndexed('test', Number(None, None, '2')).__repr__()
		'test[2]'
		>>> IdentifierIndexed('test', Number(None, None, '5')).__repr__()
		'test[5]'
		"""
		return "{}[{}]".format(self.name, self.index)

	def __eq__(self, other: object) -> bool:
		return False if not isinstance(other, IdentifierIndexed) \
			else self.name == other.name and self.index == other.index

	def __hash__(self) -> int:
		return hash(self.name) << 2 ^ hash(self.index)


class IdentifierSliced:

	def __init__(self, name: str, range: Range):
		assert isinstance(name, str) and not isinstance(name, Token)
		assert isinstance(range, Range)

		self.name = name
		self.range = range

	def __repr__(self):
		"""
		>>> IdentifierSliced('test', Range(Number(None, None, '2'), Number(None, None, '0'))).__repr__()
		'test[2:0]'
		>>> IdentifierSliced('test', Range(Number(None, None, '5'), Number(None, None, '10'))).__repr__()
		'test[5:10]'
		"""
		return "{}{}".format(self.name, self.range)

	def __eq__(self, other: object) -> bool:
		return False if not isinstance(other, IdentifierSliced) else \
			self.name == other.name and self.range == other.range

	def __hash__(self) -> int:
		return hash(self.name) << 2 ^ hash(self.range)


LValue = Union[Identifier,IdentifierIndexed,IdentifierSliced,'Concatenation']
Expression = Union[Identifier,IdentifierIndexed,IdentifierSliced,'Concatenation',Number]

class Concatenation:

	def __init__(self, elements: List[Expression]):
		assert isinstance(elements, list)
		for element in elements:
			assert isinstance(element, Identifier) \
				or isinstance(element, IdentifierIndexed) \
				or isinstance(element, IdentifierSliced) \
				or isinstance(element, Concatenation) \
				or isinstance(element, Number)

		self.elements = elements

	def __repr__(self):
		"""
		>>> Concatenation([]).__repr__()
		'{}'
		>>> Concatenation([Number(2, 'b', '10'), Number(3, 'b', '100')]).__repr__()
		"{2'b10, 3'b100}"
		>>> Concatenation([Identifier('test'), IdentifierIndexed('test2', Number(None, None, '5'))]).__repr__()
		'{test, test2[5]}'
		"""
		return "{{{}}}".format(", ".join([str(e) for e in self.elements]))


class ModuleInstance:

	def __init__(self, module_name: Identifier, instance_name: Identifier, ports: Dict[Identifier, Expression]):
		assert isinstance(module_name, Identifier)
		assert isinstance(instance_name, Identifier)
		assert isinstance(ports, dict)
		for name, assignment in ports.items():
			assert isinstance(name, int) or isinstance(name, Identifier)
			assert isinstance(assignment, Identifier) \
				or isinstance(assignment, IdentifierIndexed) \
				or isinstance(assignment, IdentifierSliced) \
				or isinstance(assignment, Concatenation) \
				or isinstance(assignment, Number)

		self.module_name = module_name
		self.instance_name = instance_name
		self.ports = ports

	def __repr__(self):
		"""
		>>> ModuleInstance(Identifier('test'), Identifier('test1'), {Identifier('a'): Identifier('b')}).__repr__()
		'test test1(.a(b))'
		>>> ModuleInstance(Identifier('mymod'), Identifier('inst'), {Identifier('a'): Identifier('b'), Identifier('c'): Identifier('d')}).__repr__()
		'mymod inst(.a(b), .c(d))'
		"""
		ports = ", ".join([".{}({})".format(port, assignment) for port, assignment in self.ports.items()])
		return "{} {}({})".format(self.module_name, self.instance_name, ports)


class NetDeclaration:
	def __init__(self, net_names: List[Identifier], range: Range):
		assert isinstance(net_names, list)
		for name in net_names:
			assert isinstance(name, Identifier)
		assert range is None or isinstance(range, Range)

		self.net_names = net_names
		self.range = range

	def __repr__(self):
		"""
		>>> NetDeclaration([Identifier('test1'), Identifier('test2')], None).__repr__()
		'wire test1, test2'
		>>> NetDeclaration([Identifier('test1'), Identifier('test2')], Range(Number(None, None, '2'), Number(None, None, '0'))).__repr__()
		'wire [2:0] test1, test2'
		"""
		names = ', '.join("{}".format(name) for name in self.net_names)
		if self.range is not None:
			return "wire {} {}".format(self.range, names)
		else:
			return "wire {}".format(names)


class OutputDeclaration(NetDeclaration):
	def __repr__(self):
		"""
		>>> OutputDeclaration([Identifier('test1'), Identifier('test2')], None).__repr__()
		'output test1, test2'
		>>> OutputDeclaration([Identifier('test1'), Identifier('test2')], Range(Number(None, None, '2'), Number(None, None, '0'))).__repr__()
		'output [2:0] test1, test2'
		"""
		names = ', '.join("{}".format(name) for name in self.net_names)
		if self.range is not None:
			return "output {} {}".format(self.range, names)
		else:
			return "output {}".format(names)


class InputDeclaration(NetDeclaration):
	def __repr__(self):
		"""
		>>> InputDeclaration([Identifier('test1'), Identifier('test2')], None).__repr__()
		'input test1, test2'
		>>> InputDeclaration([Identifier('test1'), Identifier('test2')], Range(Number(None, None, '2'), Number(None, None, '0'))).__repr__()
		'input [2:0] test1, test2'
		"""
		names = ', '.join("{}".format(name) for name in self.net_names)
		if self.range is not None:
			return "input {} {}".format(self.range, names)
		else:
			return "input {}".format(names)


class InOutDeclaration(NetDeclaration):
	def __repr__(self):
		"""
		>>> InOutDeclaration([Identifier('test1'), Identifier('test2')], None).__repr__()
		'inout test1, test2'
		>>> InOutDeclaration([Identifier('test1'), Identifier('test2')], Range(Number(None, None, '2'), Number(None, None, '0'))).__repr__()
		'inout [2:0] test1, test2'
		"""
		names = ', '.join("{}".format(name) for name in self.net_names)
		if self.range is not None:
			return "inout {} {}".format(self.range, names)
		else:
			return "inout {}".format(names)


class ContinuousAssign:
	def __init__(self, left: LValue, right: Expression):
		assert isinstance(left, Identifier) \
			or isinstance(left, IdentifierIndexed) \
			or isinstance(left, IdentifierSliced) \
			or isinstance(left, Concatenation)
		assert isinstance(right, Identifier) \
			or isinstance(right, IdentifierIndexed) \
			or isinstance(right, IdentifierSliced) \
			or isinstance(right, Concatenation) \
			or isinstance(right, Number)

		self.left = left
		self.right = right

	def __repr__(self):
		"""
		>>> ContinuousAssign(Identifier('target'), Number(5, 'b', '01001')).__repr__()
		"assign target = 5'b01001"
		"""
		return "assign {} = {}".format(self.left, self.right)

ModuleElement = Union[OutputDeclaration, InputDeclaration, InOutDeclaration, NetDeclaration, ModuleInstance, ContinuousAssign, 'Module']

class Module:

	def __init__(self, module_name: Identifier, port_list: List[Union[Identifier,Tuple[Identifier, Expression]]], module_items: List[ModuleElement]):
		assert isinstance(module_name, Identifier)
		assert isinstance(port_list, list)
		assert isinstance(module_items, list)
		for port in port_list:
			assert isinstance(port, Identifier) \
				or (isinstance(port, Tuple) \
					and isinstance(port[0], Identifier) \
					and (isinstance(port[1], Identifier) \
						or isinstance(port[1], IdentifierIndexed) \
						or isinstance(port[1], IdentifierSliced) \
						or isinstance(port[1], Concatenation) \
						or isinstance(port[1], Number)))
		for item in module_items:
			assert isinstance(item, OutputDeclaration) \
				or isinstance(item, InputDeclaration) \
				or isinstance(item, InOutDeclaration) \
				or isinstance(item, NetDeclaration) \
				or isinstance(item, ModuleInstance) \
				or isinstance(item, ContinuousAssign) \
				or isinstance(item, Module)

		self.module_name: str = module_name
		self.port_list: List[Union[Identifier,Tuple[Identifier,Expression]]] = port_list
		self.module_items: List[ModuleElement] = module_items

		self.net_declarations: List[NetDeclaration] = []
		self.output_declarations: List[OutputDeclaration] = []
		self.input_declarations: List[InputDeclaration] = []
		self.inout_declarations: List[InOutDeclaration] = []
		self.module_instances: List[ModuleInstance] = []
		self.assignments: List[ContinuousAssign] = []
		self.sub_modules: List[Module] = []

		for it in module_items:
			if isinstance(it, OutputDeclaration):
				self.output_declarations.append(it)
			elif isinstance(it, InputDeclaration):
				self.input_declarations.append(it)
			elif isinstance(it, InOutDeclaration):
				self.inout_declarations.append(it)
			elif isinstance(it, NetDeclaration):
				self.net_declarations.append(it)
			elif isinstance(it, ModuleInstance):
				self.module_instances.append(it)
			elif isinstance(it, ContinuousAssign):
				self.assignments.append(it)
			elif isinstance(it, Module):
				self.sub_modules.append(it)

		self.update_port_index()
		self.update_net_index()
		self.update_assignment_index()
		self.update_instance_index()
		self.update_module_index()

	def __repr__(self):
		"""
		>>> module = Module(Identifier('test'), [Identifier('a'), Identifier('b')], [NetDeclaration([Identifier('a')], Range(Number(None, None, '5'), Number(None, None, '0')))])
		>>> module.__repr__()
		'module test(a, b);\\n    wire [5:0] a;\\nendmodule'
		"""
		ports = ", ".join("{}".format(port) for port in self.port_list)
		content = "".join(["    {};\n".format(item) for item in self.module_items])
		return "module {}({});\n{}endmodule".format(self.module_name, ports, content)

	def update_port_index(self):
		self.port_index = dict([(port[0].name if isinstance(port, tuple) else port.name, index) for index, port in enumerate(self.port_list)])
		self.input_index = dict([(name.name, index) for index, input in enumerate(self.input_declarations) for name in input.net_names])
		self.output_index = dict([(name.name, index) for index, output in enumerate(self.output_declarations) for name in output.net_names])
		self.inout_index = dict([(name.name, index) for index, inout in enumerate(self.inout_declarations) for name in inout.net_names])

	def update_net_index(self):
		self.net_index = dict([(name.name, index) for index, net in enumerate(self.net_declarations) for name in net.net_names])

	def update_assignment_index(self):
		self.assignments_index = dict([(name.name, index) for index, assignment in enumerate(self.assignments) for name in self.get_expression_identifiers(assignment.left)])
		self.assignments_index.update([(name.name, index) for index, assignment in enumerate(self.assignments) for name in self.get_expression_identifiers(assignment.right)])

	def update_instance_index(self):
		self.instance_index = dict([(instance.instance_name.name, index) for index, instance in enumerate(self.module_instances)])

	def update_module_index(self):
		self.modules_index = dict([(module.module_name.name, index) for index, module in enumerate(self.sub_modules)])

	def get_port(self, name: str) -> Union[InputDeclaration, OutputDeclaration, InOutDeclaration]:
		assert isinstance(name, str)

		if name in self.input_index and self.input_declarations[self.input_index[name]] is not None:
			return self.input_declarations[self.input_index[name]]
		elif name in self.output_index and self.output_declarations[self.output_index[name]] is not None:
			return self.output_declarations[self.output_index[name]]
		elif name in self.inout_index and self.inout_declarations[self.inout_index[name]] is not None:
			return self.inout_declarations[self.inout_index[name]]
		else:
			raise ValueError(f'Port {name} not found')

	def get_net(self, name: str) -> NetDeclaration:
		assert isinstance(name, str)

		if name in self.net_index and self.net_declarations[self.net_index[name]] is not None:
			return self.net_declarations[self.net_index[name]]
		else:
			raise ValueError(f'Net {name} not found')

	def get_instance(self, name: str) -> ModuleInstance:
		assert isinstance(name, str)

		if name in self.instance_index and self.module_instances[self.instance_index[name]] is not None:
			return self.module_instances[self.instance_index[name]]
		else:
			raise ValueError(f'Instance {name} not found')

	def get_module(self, name: str) -> 'Module':
		assert isinstance(name, str)

		if name in self.modules_index and self.sub_modules[self.modules_index[name]] is not None:
			return self.sub_modules[self.modules_index[name]]
		else:
			raise ValueError(f'Module {name} not found')

	def get_expression_identifiers(self, element: Expression) -> List[Union[Identifier,IdentifierIndexed,IdentifierSliced]]:
		if isinstance(element, Concatenation):
			result = set()
			for elem in element.elements:
				result |= self.get_expression_identifiers(elem)
			return result
		elif isinstance(element, Identifier) \
			or isinstance(element, IdentifierIndexed) \
			or isinstance(element, IdentifierSliced):
			return set([ element ])
		elif isinstance(element, Number):
			return set()
		else:
			raise ValueError(f'Unknown element {element}')

	def get_expression_size(self, element: Expression) -> int:
		"""
		>>> module = Module(Identifier('test'), [], [NetDeclaration([Identifier('a')], Range(Number(None, None, '5'), Number(None, None, '0')))])
		>>> module.get_expression_size(Number(5, 'b', '10101'))
		5
		>>> module.get_expression_size(Identifier('a'))
		6
		>>> module.get_expression_size(IdentifierSliced('a', Range(Number(None, None, '2'), Number(None, None, '0'))))
		3
		>>> module.get_expression_size(Concatenation([Identifier('a'), Identifier('a')]))
		12
		"""
		if isinstance(element, Concatenation):
			return sum([self.get_expression_size(child) for child in element.elements])
		elif isinstance(element, Identifier):
			target = self.get_identifier_target(element)
			return 1 if target.range is None else target.range.get_size()
		elif isinstance(element, IdentifierIndexed):
			return 1
		elif isinstance(element, IdentifierSliced):
			return 1 if element.range is None else element.range.get_size()
		elif isinstance(element, Number):
			return element.length

	def flatten_expression(self, element: Expression) -> List[Union[Identifier,IdentifierIndexed,IdentifierSliced,Number]]:
		if isinstance(element, Concatenation):
			return [ expression for child in element.elements for expression in self.flatten_expression(child)]
		elif isinstance(element, Identifier) \
			or isinstance(element, IdentifierIndexed) \
			or isinstance(element, IdentifierSliced) \
			or isinstance(element, Number):
			return [ element ]

	def get_identifier_target(self, identifier: Union[Identifier,IdentifierIndexed,IdentifierSliced]):
		assert isinstance(identifier, Identifier) \
			or isinstance(identifier, IdentifierIndexed) \
			or isinstance(identifier, IdentifierSliced)
		return self.get_named_target(identifier.name)

	def get_named_target(self, name: str):
		assert isinstance(name, str)

		if name in self.input_index and self.input_declarations[self.input_index[name]] is not None:
			return self.input_declarations[self.input_index[name]]
		elif name in self.output_index and self.output_declarations[self.output_index[name]] is not None:
			return self.output_declarations[self.output_index[name]]
		elif name in self.inout_index and self.inout_declarations[self.inout_index[name]] is not None:
			return self.inout_declarations[self.inout_index[name]]
		elif name in self.net_index and self.net_declarations[self.net_index[name]] is not None:
			return self.net_declarations[self.net_index[name]]
		else:
			raise ValueError(f'Identifier {name} not found')

	def _filter_list(self, declaration, names):
		declaration.net_names = [ident for ident in declaration.net_names if ident.name not in names]
		return declaration if len(declaration.net_names) != 0 else None

	def remove_port_declarations(self, names: List[str]):
		assert isinstance(names, list)
		for name in names:
			assert isinstance(name, str)

		self.input_declarations = list(filter(None, [self._filter_list(declaration, names) for declaration in self.input_declarations]))
		self.output_declarations = list(filter(None,  [self._filter_list(declaration, names) for declaration in self.output_declarations]))
		self.inout_declarations = list(filter(None, [self._filter_list(declaration, names) for declaration in self.inout_declarations]))

	def remove_net_declarations(self, names: List[str]):
		assert isinstance(names, list)
		for name in names:
			assert isinstance(name, str)

		self.net_declarations = list(filter(None, [self._filter_list(declaration, names) for declaration in self.net_declarations]))

	def replace_targets_in_expression(self, expression: Expression, replacements: Dict[str, Expression]) -> Expression:
		for name, replacement in replacements.items():
			target = self.get_named_target(name)
			assert (1 if target.range is None else target.range.get_size()) == self.get_expression_size(replacement)

		def _map_index(index: Number, target: Union[InputDeclaration,OutputDeclaration,InOutDeclaration,NetDeclaration]):
			target_order = 0 if not hasattr(target, 'range') or target.range is None \
				else target.range.get_index_order()

			index = index.as_integer()
			if target_order == -1:
				return target.range.start.as_integer() - index
			else:
				return index

		def _replace(expression: Expression):
			if isinstance(expression, Concatenation):
				return Concatenation([_replace(element) for element in expression.elements])
			elif isinstance(expression, Number):
				return expression

			target = self.get_named_target(expression.name)
			target_order = 0 if not hasattr(target, 'range') or target.range is None \
				else target.range.get_index_order()

			replacement = replacements.get(expression.name, None)
			if replacement is None:
				return expression

			if isinstance(expression, Identifier):
				return replacement
			elif isinstance(expression, IdentifierIndexed):
				index = _map_index(expression.index, target)
				return self.slice_expression(replacement, index, index)
			elif isinstance(expression, IdentifierSliced):
				assert expression.range is not None

				original_order = expression.range.get_index_order()
				assert (original_order == target_order)

				start = _map_index(expression.range.start, target)
				end = _map_index(expression.range.end, target)
				return self.slice_expression(replacement, start, end)
			else:
				raise ValueError(f'Unsupported type {expression}')

		return _replace(expression)

	def slice_expression(self, expression: Expression, start: int, end: int) -> Expression:
		size = self.get_expression_size(expression)
		assert (size is not None)

		result_size = end - start + 1
		if result_size == 0:
			return Concatenation()
		elif result_size == size:
			return expression

		expression = self._slice_expression_side(expression, size - end, 'right')
		expression = self._slice_expression_side(expression, start, 'left')
		return expression

	def _slice_expression_side(self, expression: Expression, remove_bits: int, side) -> Expression:
		"""
		>>> module = Module(Identifier('test'), [], [])
		>>> module._slice_expression_side(Number(5, 'b', '10101'), 2, 'left')
		3'b101
		>>> module._slice_expression_side(Number(4, 'b', '1100'), 2, 'right')
		2'b11
		>>> module._slice_expression_side(Concatenation([Number(1, 'b', '1'), Number(2, 'b', '00'), Number(1, 'b', '1')]), 2, 'right')
		{1'b1, 1'b0}
		"""
		if isinstance(expression, Number):
			assert (expression.length is not None)
			assert (expression.base == 'b')
			if side == 'left':
				return Number(expression.length - remove_bits, 'b', expression.mantissa[remove_bits:])
			elif side == 'right':
				return Number(expression.length - remove_bits, 'b', expression.mantissa[:-remove_bits])

		elif isinstance(expression, Identifier) \
			or isinstance(expression, IdentifierSliced):

			if isinstance(expression, Identifier):
				target = self.get_identifier_target(expression)
				start = 0 if target.range.start is None else target.range.start.as_integer()
				end = 0 if target.range.end is None else target.range.end.as_integer()
			elif isinstance(expression, IdentifierSliced):
				start = 0 if expression.range.start is None else expression.range.start.as_integer()
				end = 0 if expression.range.end is None else expression.range.end.as_integer()

			if side == 'left':
				start += int(copysign(remove_bits, end - start))
			elif side == 'right':
				end -= int(copysign(remove_bits, end - start))

			return IdentifierSliced(expression.name, Range(
				Number(None, None, f'{start}'),
				Number(None, None, f'{end}')
			))

		elif isinstance(expression, Concatenation):
			elements = expression.elements[:]
			if side == 'right':
				elements.reverse()

			result = []
			for element in elements:
				size = self.get_expression_size(element)
				assert (size is not None)

				if remove_bits <= 0:
					result += [element]
					continue
				elif remove_bits < size:
					result += [self._slice_expression_side(element, remove_bits, side)]
				remove_bits -= size

			if side == 'right':
				result.reverse()

			return Concatenation(result)


class Netlist:
	def __init__(self, modules: List[Module]):
		assert isinstance(modules, list)
		for module in modules:
			assert isinstance(module, Module)

		self.modules = modules

	def __repr__(self):
		return "Netlist({})".format(self.modules)
