# Copyright (c) 2022 Tobias Faller.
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

from py_verilog_parser.verilog import *

def _is_valid_char(char):
	return (char >= 'a' and char <= 'z') \
		or (char >= 'A' and char <= 'Z') \
		or (char >= '0' and char <= '9') \
		or (char in ['_'])

def _escape_identifier(identifier) -> str:
	needs_escape = not all(_is_valid_char(char) for char in identifier.name)
	return identifier.name if not needs_escape else f'\\{identifier.name} '

def _get_element(element) -> str:
	if type(element) == Identifier:
		return f'{_escape_identifier(element)}'
	elif type(element) == IdentifierIndexed:
		return f'{_escape_identifier(element)}[{element.index}]'
	elif type(element) == IdentifierSliced:
		return f'{_escape_identifier(element)}[{element.range.start}:{element.range.end}]'
	elif type(element) == Concatenation:
		return '{' + ', '.join([_get_element(elem) for elem in element.elements]) + '}'
	elif type(element) == Number:
		if element.base is None:
			return f"{element.as_integer()}"
		elif element.length is None:
			return f"'{element.base} {element.mantissa}"
		else:
			return f"{element.length}'{element.base} {element.mantissa}"
	else:
		raise ValueError(f'Unexpected value {element}')

def _get_port(element: str) -> str:
	if type(element) == Identifier:
		return f'{_escape_identifier(element)}'
	elif type(element) == tuple:
		port, assignment = element
		return f'.{_escape_identifier(port)}({_get_element(assignment)})'
	else:
		raise ValueError(f'Unexpected value {element}')

def _get_module(module: Module, collapsed_modules: List[str]) -> str:
	header = f'module {_escape_identifier(module.module_name)} (\n'
	header += ',\n'.join([f'    {_get_port(port)}' for port in module.port_list])
	header += '\n);\n'

	inputs = ''.join([f'    input {f"{input.range} " if input.range is not None else ""}{", ".join([_escape_identifier(name) for name in input.net_names])};\n' for input in module.input_declarations])
	outputs = ''.join([f'    output {f"{output.range} " if output.range is not None else ""}{", ".join([_escape_identifier(name) for name in output.net_names])};\n' for output in module.output_declarations])
	inouts = ''.join([f'    inout {f"{inout.range} " if inout.range is not None else ""}{", ".join([_escape_identifier(name) for name in inout.net_names])};\n' for inout in module.inout_declarations])
	wires = ''.join([f'    wire {f"{wire.range} " if wire.range is not None else ""}{", ".join([_escape_identifier(name) for name in wire.net_names])};\n' for wire in module.net_declarations])
	assignments = ''.join([f'    assign {_get_element(assignment.left)} = {_get_element(assignment.right)};\n' for assignment in module.assignments])

	instances = ''
	for instance in module.module_instances:
		if instance.module_name.name in collapsed_modules:
			port_assignments = [f'.{_escape_identifier(name)}({_get_element(element)})' for name, element in instance.ports.items()]
			instances += f'    {_escape_identifier(instance.module_name)} {_escape_identifier(instance.instance_name)} ({", ".join(port_assignments)});\n'
		else:
			instances += f'    {_escape_identifier(instance.module_name)} {_escape_identifier(instance.instance_name)} (\n'
			instances += '        ' + ',\n        '.join([f'.{_escape_identifier(name)}({_get_element(element)})' for name, element in instance.ports.items()])
			instances += '\n    );\n'

	footer = 'endmodule\n'

	return ''.join([header, inputs, outputs, inouts, wires, assignments, instances, footer])

def generate_verilog(netlist: Netlist, collapsed_modules: List[str]) -> str:
	return '\n'.join(_get_module(module, collapsed_modules) for module in netlist.modules)
