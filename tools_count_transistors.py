import argparse
import json

from typing import Dict, Any

from py_verilog_parser import parse_verilog
from py_verilog_parser import generate_verilog
from py_verilog_parser.verilog import Module

from steps_normalize import *
from steps_check_drc import *


def walk_module(name: str, modules: Dict[str, Module], library: Dict[str, Any]) -> Dict[str, Any]:
    module = modules[name]

    submodule     = [instance for instance in module.module_instances if instance.module_name not in library]
    cell          = [instance for instance in module.module_instances if instance.module_name in library]
    combinational = [instance for instance in module.module_instances if library.get(instance.module_name, {}).get('combinational', False)]
    sequential    = [instance for instance in module.module_instances if library.get(instance.module_name, {}).get('sequential', False)]

    submodules = {}
    for instance in submodule:
        submodules[instance.instance_name] = walk_module(instance.module_name, modules, library)

    count_cell          = len(cell)
    count_combinational = len(combinational)
    count_sequential    = len(sequential)
    trans_cell          = sum([library[instance.module_name]['transistors'] for instance in cell])
    trans_combinational = sum([library[instance.module_name]['transistors'] for instance in combinational])
    trans_sequential    = sum([library[instance.module_name]['transistors'] for instance in sequential])

    cum_count_cell          = count_cell          + sum([submodule['self']['count']['cell'] for submodule in submodules])
    cum_count_combinational = count_combinational + sum([submodule['self']['count']['combinational'] for submodule in submodules])
    cum_count_sequential    = count_sequential    + sum([submodule['self']['count']['sequential'] for submodule in submodules])
    cum_trans_cell          = trans_cell          + sum([submodule['self']['transistors']['cell'] for submodule in submodules])
    cum_trans_combinational = trans_combinational + sum([submodule['self']['transistors']['combinational'] for submodule in submodules])
    cum_trans_sequential    = trans_sequential    + sum([submodule['self']['transistors']['sequential'] for submodule in submodules])

    return {
        'name': name,
        'self': {
            'count': {
                'cell': count_cell,
                'combinational': count_combinational,
                'sequential ': count_sequential,
            },
            'transistors': {
                'cell': trans_cell,
                'combinational': trans_combinational,
                'sequential ': trans_sequential,
            },
        },
        'cumulative': {
            'count': {
                'cell': cum_count_cell,
                'combinational': cum_count_combinational,
                'sequential ': cum_count_sequential,
            },
            'transistors': {
                'cell': cum_trans_cell,
                'combinational': cum_trans_combinational,
                'sequential ': cum_trans_sequential,
            },
        },
        'submodules': submodules
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Verilog transform utility')
    parser.add_argument('--input', required=True, dest='input_file', action='store', help='The Verilog input file')
    parser.add_argument('--top', required=True, dest='top_module', action='store', help='Top level module')
    parser.add_argument('--cell-library', dest='library', action='store', required=True, help='Metadata for cell library')
    parser.add_argument('--cell-transistors', dest='transistors', action='store', required=True, help='Metadata for cell transistor counts')
    parser.add_argument('--output', required=True, dest='output_file', action='store', help='The path to export the JSON data to')
    options = parser.parse_args()

    with open(options.library, 'rt', encoding='utf-8') as stream:
        library = json.load(stream)

    # Annotate cells with transistor counts
    with open(options.transistors, 'rt', encoding='utf-8') as stream:
        transistors = json.load(stream)
    for cell_name, transistor_count in transistors.items():
        library[cell_name]['transistors'] = transistor_count

    print(f'Info: Reading {options.input_file}')
    with open(options.input_file, 'rt', encoding='utf-8') as input:
        ast = parse_verilog(input.read())

    modules = {}
    for module in ast.modules:
        modules[module.module_name] = module

    if options.top_module not in modules:
        raise ValueError(f'Top module {options.top_module} not found')

    stats = walk_module(options.top_module, modules, library)
    with open(options.output_file, 'wt', encoding='utf-8') as stream:
        json.dump(stats, stream, indent=4)
