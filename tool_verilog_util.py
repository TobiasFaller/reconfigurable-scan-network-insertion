import argparse
import json

from py_verilog_parser import parse_verilog
from py_verilog_parser import generate_verilog

from steps_normalize import *
from steps_check_drc import *

if __name__ == '__main__':
	parser = argparse.ArgumentParser(description='Verilog transform utility')
	parser.add_argument('--input', required=True, dest='input_file', action='store', help='The Verilog input file')
	parser.add_argument('--output', required=True, dest='output_file', action='store', help='The Verilog output file')
	parser.add_argument('--step', dest='steps', default=[], action='append', help='The steps to apply')
	parser.add_argument('--cell-library', dest='library', action='store', required=True, help='Technology library to use')
	options = parser.parse_args()

	with open(options.library, 'rt', encoding='utf-8') as stream:
		library = json.load(stream)

	print(f'Info: Reading {options.input_file}')
	with open(options.input_file, 'rt', encoding='utf-8') as input:
		ast = parse_verilog(input.read())

	for step in options.steps:
		print(f'Info: Running step {step}')
		if step == 'normalize-combine-constants':
			normalize_combine_constants(ast)
		elif step == 'normalize-remove-unnecessary-concatenations':
			normalize_remove_unnecessary_concatentations(ast)
		elif step == 'normalize-replace-port-assignments':
			normalize_replace_port_assignments(ast)
		elif step == 'normalize-combine-assignments':
			normalize_combine_assignments(ast)
		elif step == 'normalize-combine-concatenations':
			normalize_combine_concatenations(ast)
		elif step == 'normalize-combine-wire-arrays':
			normalize_combine_wire_arrays(ast)
		elif step == 'check-no-sequential-cells':
			check_no_sequential(ast, library)
		elif step == 'check-no-latches-cells':
			check_no_latches(ast, library)
		elif step == 'check-no-flip-flops-cells':
			check_no_flipflops(ast, library)
		elif step == 'check-no-clock-cells':
			check_no_clock(ast, library)
		elif step == 'check-no-test-cells':
			check_no_test(ast, library)
		elif step == 'check-no-tri-state-cells':
			check_no_tristate(ast, library)
		elif step == 'check-no-constant-cells':
			check_no_constant(ast, library)
		elif step == 'check-no-fill-cells':
			check_no_fill(ast, library)
		elif step == 'check-range-endianess':
			check_range_endianess(ast)
		elif step == 'check-range-boundaries':
			check_range_boundaries(ast)
		else:
			print(f'Error: Step {step} is not known')

	print(f'Info: Writing {options.output_file}')
	with open(options.output_file, 'wt', encoding='utf-8') as output:
		output.write(generate_verilog(ast, collapsed_modules=library['all-cells']))
