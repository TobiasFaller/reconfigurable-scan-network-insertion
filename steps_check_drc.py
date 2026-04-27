from py_verilog_parser.verilog import *


def _find_instances(module, search):
	found = set()
	for instance in module.module_instances:
		if instance.module_name in search:
			found.add(instance.module_name)

	return list(sorted(found))


def check_no_sequential(ast: Netlist, library: dict):
	for module in ast.modules:
		sequential = _find_instances(module, [name for name, cell in library.items() if cell.get('sequential', False)])
		if len(sequential) != 0:
			print(f'Warning: Found sequential cells in module {module.module_name}: {", ".join(sequential)}')


def check_no_latches(ast: Netlist, library: dict):
	for module in ast.modules:
		latches = _find_instances(module, [name for name, cell in library.items() if cell.get('latch', False)])
		if len(latches) != 0:
			print(f'Warning: Found latches cells in module {module.module_name}: {", ".join(latches)}')


def check_no_flipflops(ast: Netlist, library: dict):
	for module in ast.modules:
		flipflops = _find_instances(module, [name for name, cell in library.items() if cell.get('flipflop', False)])
		if len(flipflops) != 0:
			print(f'Warning: Found flip-flops cells in module {module.module_name}: {", ".join(flipflops)}')


def check_no_clock(ast: Netlist, library: dict):
	for module in ast.modules:
		clock = _find_instances(module, [name for name, cell in library.items() if len(cell.get('clocks', [])) > 0])
		if len(clock) != 0:
			print(f'Warning: Found clock cells in module {module.module_name}: {", ".join(clock)}')


def check_no_test(ast: Netlist, library: dict):
	for module in ast.modules:
		test = _find_instances(module, [name for name, cell in library.items() if cell.get('test', False)])
		if len(test) != 0:
			print(f'Warning: Found test cells in module {module.module_name}: {", ".join(test)}')


def check_no_tristate(ast: Netlist, library: dict):
	for module in ast.modules:
		tristate = _find_instances(module, [name for name, cell in library.items() if cell.get('tristate', False)])
		if len(tristate) != 0:
			print(f'Warning: Found tri-state cells in module {module.module_name}: {", ".join(tristate)}')


def check_no_constant(ast: Netlist, library: dict):
	for module in ast.modules:
		constant = _find_instances(module, [name for name, cell in library.items() if cell.get('constant', False)])
		if len(constant) != 0:
			print(f'Warning: Found constant cells in module {module.module_name}: {", ".join(constant)}')


def check_no_fill(ast: Netlist, library: dict):
	for module in ast.modules:
		fill = _find_instances(module, [name for name, cell in library.items() if cell.get('fill', False)])
		if len(fill) != 0:
			print(f'Warning: Found fill cells in module {module.module_name}: {", ".join(fill)}')


def check_range_endianess(ast: Netlist):
	def _describe_order(order: int):
		return "none" if order == 0 else ("ascending" if order > 0 else "descending")

	def _check_expression(module: Module, expression: Expression):
		if isinstance(expression, Concatenation):
			for element in expression.elements:
				_check_expression(module, element)

		elif isinstance(expression, IdentifierSliced):
			target = module.get_identifier_target(expression)
			if target is None:
				print(f'Warning: Found port or wire reference {expression.name} that could not be found')

			identifier_order = 0 if expression.range is None else expression.range.get_index_order()
			target_order = 0 if target.range is None else target.range.get_index_order()
			if identifier_order != target_order:
				print(f'Warning: Endianess mismatch: {_describe_order(identifier_order)} (identifier) vs {_describe_order(target_order)} (target)')

	for module in ast.modules:
		for assignment in module.assignments:
			_check_expression(module, assignment.left)
			_check_expression(module, assignment.right)
		for instance in module.module_instances:
			for port in instance.ports:
				if isinstance(port, IdentifierSliced) \
					or isinstance(port, Concatenation):
					_check_expression(module, port)


def check_range_boundaries(ast: Netlist):
	def _check_in_bounds(expression: Expression, index: int):
		target = module.get_identifier_target(expression)
		if target is None:
			print(f'Warning: Found port or wire reference {expression.name} that could not be found')

		start = 0 if target.range is None else target.range.start.as_integer()
		end = 0 if target.range is None else target.range.end.as_integer()

		if index < min(start, end) or index > max(start, end):
			print(f'Warning: Index {index} for {expression.name} is out of bounds')

	def _check_expression(module: Module, expression: Expression):
		if isinstance(expression, Concatenation):
			for element in expression.elements:
				_check_expression(module, element)

		elif isinstance(expression, IdentifierIndexed):
			index = 0 if expression.index is None else expression.index.as_integer()
			_check_in_bounds(expression, index)

		elif isinstance(expression, IdentifierSliced):
			start = 0 if expression.range is None else expression.range.start.as_integer()
			end = 0 if expression.range is None else expression.range.end.as_integer()
			_check_in_bounds(expression, start)
			_check_in_bounds(expression, end)

	for module in ast.modules:
		for assignment in module.assignments:
			_check_expression(module, assignment.left)
			_check_expression(module, assignment.right)
		for instance in module.module_instances:
			for port in instance.ports:
				if isinstance(port, IdentifierSliced) \
					or isinstance(port, Concatenation):
					_check_expression(module, port)
