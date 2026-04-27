import argparse
import json

from py_verilog_parser import parse_verilog
from circuit_graph import convert_to_graph

def _buf(curr: str) -> str:
	return curr

def _not(curr: str) -> str:
	return {
		'0': '1',
		'1': '0',
		'X': 'X'
	}.get(curr)

def _and(prev: str, curr: str) -> str:
	return {
		('0', '0'): '0',
		('1', '0'): '0',
		('X', '0'): '0',
		('0', '1'): '0',
		('1', '1'): '1',
		('X', '1'): 'X',
		('0', 'X'): '0',
		('1', 'X'): 'X',
		('X', 'X'): 'X',
	}.get((prev, curr))

def _or(prev: str, curr: str) -> str:
	return {
		('0', '0'): '0',
		('1', '0'): '1',
		('X', '0'): 'X',
		('0', '1'): '1',
		('1', '1'): '1',
		('X', '1'): '1',
		('0', 'X'): 'X',
		('1', 'X'): '1',
		('X', 'X'): 'X',
	}.get((prev, curr))

def _xor(prev: str, curr: str) -> str:
	return {
		('0', '0'): '0',
		('1', '0'): '1',
		('X', '0'): 'X',
		('0', '1'): '1',
		('1', '1'): '0',
		('X', '1'): 'X',
		('0', 'X'): 'X',
		('1', 'X'): 'X',
		('X', 'X'): 'X',
	}.get((prev, curr))

if __name__ == '__main__':
	parser = argparse.ArgumentParser(description='Verilog transform utility')
	parser.add_argument('--input', required=True, dest='input_files', action='append', default=[], help='The Verilog input file')
	parser.add_argument('--graph', required=False, dest='graph_file', action='store', default=None, help='The graph output file')
	parser.add_argument('--output', required=True, dest='output_file', action='store', help='The constants output file')
	parser.add_argument('--top', required=True, dest='top_module', action='store', help='The top-level module')
	parser.add_argument('--constant', dest='constants', action='append', default=[], help='The constants')
	options = parser.parse_args()

	modules = []
	for input_file in options.input_files:
		print(f'Info: Reading {input_file}')
		with open(input_file, 'rt', encoding='utf-8') as input:
			ast = parse_verilog(input.read())
			modules += ast.modules

	modules = dict([(module.module_name, module) for module in modules])
	if options.top_module not in modules:
		print(f'Could not find top-level module {options.top_module}')
		exit(1)

	circuit_graph = convert_to_graph(options.top_module, modules)
	propagation_front = {}
	propagation_next = {}
	propagation_stable = {}

	def _get(name):
		if name not in propagation_stable:
			return 'X'
		return propagation_stable[name]

	def _propagate(names, value):
		assert isinstance(names, list)
		for name in names:
			assert isinstance(name, str)
			if name in propagation_stable:
				assert propagation_stable[name] == value or propagation_stable[name] == 'X'
				continue

			if name in propagation_front:
				assert propagation_front[name] == value or propagation_front[name] == 'X'
				if propagation_front[name] != 'X':
					continue

			propagation_next[name] = value

	# Starting nodes
	for constant in options.constants:
		name, value = constant.split('=', 1)
		_propagate([name], value)
	for node in circuit_graph.elements:
		if node.type == 'constant':
			_propagate(node.outputs['0'], node.names[0])

	# Propagation loop
	while len(propagation_next) > 0:
		propagation_front = propagation_next
		propagation_next = {}

		for name, value in propagation_front.items():
			propagation_stable[name] = value

		for name, value in propagation_front.items():
			if name in circuit_graph.names:
				node = circuit_graph.names[name]
			else:
				node_name, port = name.rsplit('/', 1)
				node = circuit_graph.names[node_name]

			if node.type in ['input', 'output', 'net', 'assignment']:
				if value != 'X':
					_propagate(node.outputs['0'], value)

			elif node.type in ['tie0', 'tie1', 'tieX']:
				continue  # Should not happen

			elif node.type in ['not', 'buf', 'and', 'nand', 'or', 'nor', 'xor', 'xnor']:
				transform, end = {
					'buf': (None, _buf),
					'not': (None, _not),
					'and': (_and, _buf),
					'nand': (_and, _not),
					'or': (_or, _buf),
					'nor': (_or, _not),
					'xor': (_xor, _buf),
					'xnor': (_xor, _not),
				}.get(node.type)
				input_values = list(node.inputs.values())
				current = _get(input_values[0][0])
				for input in input_values[1:]:
					current = transform(current, _get(input[0]))
				current = end(current)
				if current != 'X':
					_propagate(node.outputs['0'], current)

			elif node.type in ['flipflop', 'latch']:
				data_in = _get(node.inputs['D'][0]) if node.inputs['D'] != [] else 'X'
				set_in = _get(node.inputs['SET'][0]) if node.inputs['SET'] != [] else 'X'
				reset_in = _get(node.inputs['RESET'][0]) if node.inputs['RESET'] != [] else 'X'
				data_out = _and(_or(data_in, set_in), _not(reset_in))
				if data_out != 'X':
					_propagate(node.outputs['Q'], data_out)
					_propagate(node.outputs['QN'], _not(data_out))

			elif node.type in ['clockgate']:
				clock_in = _get(node.inputs['CLOCK'][0]) if node.inputs['CLOCK'] != [] else 'X'
				gate_in = _get(node.inputs['GATE'][0]) if node.inputs['GATE'] != [] else 'X'
				clock_out = _and(clock_in, _not(gate_in))
				if clock_out != 'X':
					_propagate(node.outputs['GATEDCLOCK'], clock_out)

	print(f'Info: Writing constants {options.output_file}')
	with open(options.output_file, 'wt', encoding='utf-8') as stream:
		constants = list(sorted(propagation_stable.keys()))
		for constant in constants:
			print(f'{constant}={propagation_stable[constant]}', file=stream)

	if options.graph_file is not None:
		print(f'Info: Writing graph {options.graph_file}')
		with open(options.graph_file, 'wt', encoding='utf-8') as stream:
			stream.write(circuit_graph.to_json(indent=4))
