import argparse
import json

from typing import List, Dict, Any

from py_verilog_parser import parse_verilog
from py_verilog_parser.verilog import *

def _walk_module(instance: ModuleInstance, hierarchy: List[str], prefix: str, library: Dict[str, Any]):
	name = instance.module_name.name
	inst = instance.instance_name.name
	if name not in module_names:
		return
	module = module_names[name]

	full_name = inst if prefix == '' else f'{prefix}/{inst}'
	hierarchy.append(full_name)
	gates[full_name] = sum([1 for instance in module.module_instances if instance.module_name.name in library])
	ffs[full_name] = sum([1 for instance in module.module_instances if library.get(instance.module_name.name, {}).get('sequential', False)])
	comb[full_name] = sum([1 for instance in module.module_instances if library.get(instance.module_name.name, {}).get('combinational', False)])

	for index, instance in enumerate(module.module_instances):
		_walk_module(instance, hierarchy, full_name, library)


if __name__ == '__main__':
	parser = argparse.ArgumentParser(description='Hierarchy utility')
	parser.add_argument('--input', required=True, dest='input_file', action='store', help='The Verilog input file')
	parser.add_argument('--output', required=True, dest='output_file', action='store', help='The JSON output file')
	parser.add_argument('--cell-library', dest='library', action='store', required=True, help='Metadata for cell library')
	parser.add_argument('--top-module', required=True, action='store', dest='top_module', help='SoC top level Verilog module')
	options = parser.parse_args()

	with open(options.library, 'rt', encoding='utf-8') as stream:
		library = json.load(stream)

	print(f'Info: Reading {options.input_file}')
	with open(options.input_file, 'rt', encoding='utf-8') as stream:
		ast = parse_verilog(stream.read())

	#print(f'Info: Walking hierarchy')
	module_names = dict([(module.module_name.name, module) for module in ast.modules])
	hierarchy = []
	gates = {}
	ffs = {}
	comb = {}
	_walk_module(ModuleInstance(Identifier(options.top_module), Identifier(options.top_module), {}), hierarchy, '', library)

	print(f'Info: Writing {options.output_file}')
	with open(options.output_file, 'wt', encoding='utf-8') as stream:
		json.dump({
			'source': options.input_file,
			'top-level': options.top_module,
			'hiearchy': hierarchy,
			'gates': gates,
			'ffs': ffs,
			'comb': comb
		}, stream, indent=4)
