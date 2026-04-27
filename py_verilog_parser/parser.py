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

from lark import Lark, Token, Transformer, v_args

from py_verilog_parser.verilog import *

# http://www.verilog.com/VerilogBNF.html
# http://www.externsoft.ch/download/verilog.html

verilog_grammar = r"""
    start: (description | "`celldefine" | "`endcelldefine")*

    ?description: module

    ?module: "module" identifier list_of_ports? ";" module_item* "endmodule"

    list_of_ports: "(" ( port ("," port)* )? ")"
    ?port: identifier
        | named_port_connection

    ?module_item: input_declaration
        | output_declaration
        | inout_declaration
        | net_declaration
        | continuous_assign
        | module_instantiation

    input_declaration: "input" range? list_of_variables ";"

    output_declaration: "output" range? list_of_variables ";"

    inout_declaration: "inout" range? list_of_variables ";"

    net_declaration: "wire" range? list_of_variables ";"

    continuous_assign: "assign" lvalue "=" expression ";"

    ?lvalue: identifier
        | identifier_indexed
        | identifier_sliced
        | concatenation

    concatenation: "{" expression ("," expression)* "}"

    ?expression: identifier
        | identifier_indexed
        | identifier_sliced
        | concatenation
        | number

    identifier_indexed: identifier "[" number "]"
    identifier_sliced: identifier range

    module_instantiation: identifier module_instance ("," module_instance)* ";"

    module_instance: identifier "(" list_of_module_connections? ")"

    list_of_module_connections: ( module_port_connection ("," module_port_connection)* )
        | ( named_port_connection ("," named_port_connection)* )

    module_port_connection: expression

    named_port_connection: "." identifier "(" expression ")"

    ?identifier: simple_identifier | escaped_identifier
    simple_identifier: SIMPLE_IDENTIFIER
    escaped_identifier: ESCAPED_IDENTIFIER

    ?range: "[" number ":" number "]"

    ?list_of_variables: identifier ("," identifier)*

    // FIXME TODO: Use INT
    unsigned_hex_str: HEXDIGITS
    signed_hex_str: ( "-" | "+" ) unsigned_hex_str
    HEXDIGITS: /([a-fA-Fa-f0-9xX]+)/

    number:
        | unsigned_hex_str -> number
        | signed_hex_str -> number
        | unsigned_hex_str base unsigned_hex_str -> number_explicit_length
        | base unsigned_hex_str -> number_implicit_length

    base: BASE
    BASE: "'b" | "'B" | "'h" | "'H" | "'o" | "'O'" | "'d" | "'D"

    COMMENT_SLASH: /\/\*(\*(?!\/)|[^*])*\*\//
    COMMENT_BRACE: /\(\*(\*(?!\))|[^*])*\*\)/
    COMMENT: "//" /[^\n]*/ NEWLINE

    SIMPLE_IDENTIFIER: /([a-zA-Z_][a-zA-Z0-9_$]*)/
    ESCAPED_IDENTIFIER: /\\([^\s]+)/
    NEWLINE: /\\?\r?\n/

    //%import common.WORD
    //%import common.ESCAPED_STRING
    //%import common.CNAME
    //%import common.SIGNED_NUMBER
    //%import common.INT
    //%import common.SIGNED_INT
    %import common.WS
    %import common.HEXDIGIT

    %ignore WS
    %ignore COMMENT_SLASH
    %ignore COMMENT_BRACE
    %ignore COMMENT
    %ignore NEWLINE
"""

def get_range_and_names(args):
    if len(args) > 0 and isinstance(args[0], Range):
        range = args[0]
        variable_names = args[1]
    else:
        range = None
        variable_names = args[0]

    if not isinstance(variable_names, list):
        variable_names = [variable_names]

    return range, variable_names

class VerilogTransformer(Transformer):
    list_of_ports = list
    list_of_variables = list
    list_of_module_connections = list

    @v_args(inline=True)
    def unsigned_hex_str(self, hexstr: Token):
        assert isinstance(hexstr, Token)
        return str(hexstr)

    @v_args(inline=True)
    def signed_hex_str(self, sign: Token, hexstr: Token):
        assert isinstance(sign, Token)
        assert isinstance(hexstr, Token)
        return str(sign + hexstr)

    @v_args(inline=True)
    def base(self, base: Token):
        assert isinstance(base, Token)
        return str(base)[1]

    @v_args(inline=True)
    def simple_identifier(self, name: Token) -> Identifier:
        assert isinstance(name, Token)
        assert not name.startswith('\\')
        return Identifier(str(name))

    @v_args(inline=True)
    def escaped_identifier(self, name: Token) -> Identifier:
        assert isinstance(name, Token)
        assert name.startswith('\\')
        return Identifier(str(name[1:]))

    @v_args(inline=True)
    def identifier_sliced(self, ident: Identifier, range: Range) -> IdentifierSliced:
        assert isinstance(ident, Identifier)
        assert isinstance(range, Range)
        return IdentifierSliced(ident.name, range)

    @v_args(inline=True)
    def identifier_indexed(self, ident: Identifier, index: Number) -> IdentifierIndexed:
        assert isinstance(ident, Identifier)
        assert isinstance(index, Number)
        return IdentifierIndexed(ident.name, index)

    @v_args(inline=True)
    def named_port_connection(self, port_name: Identifier, expression: Expression) -> Tuple[Identifier, Expression]:
        assert isinstance(port_name, Identifier)
        assert isinstance(expression, Identifier) \
            or isinstance(expression, IdentifierIndexed) \
            or isinstance(expression, IdentifierSliced) \
            or isinstance(expression, Concatenation) \
            or isinstance(expression, Number)
        return (port_name, expression)

    @v_args(inline=True)
    def module_port_connection(self, expression: Expression) -> Tuple[Identifier, Expression]:
        assert isinstance(expression, Identifier) \
            or isinstance(expression, IdentifierIndexed) \
            or isinstance(expression, IdentifierSliced) \
            or isinstance(expression, Concatenation) \
            or isinstance(expression, Number)
        return (None, expression)

    @v_args(inline=True)
    def continuous_assign(self, left: LValue, right: Expression) -> ContinuousAssign:
        assert isinstance(left, Identifier) \
            or isinstance(left, IdentifierIndexed) \
            or isinstance(left, IdentifierSliced) \
            or isinstance(left, Concatenation)
        assert isinstance(right, Identifier) \
            or isinstance(right, IdentifierIndexed) \
            or isinstance(right, IdentifierSliced) \
            or isinstance(right, Concatenation) \
            or isinstance(right, Number)
        return ContinuousAssign(left, right)

    @v_args(inline=True)
    def module(self, module_name, list_of_ports, *module_items):
        items = []
        for it in module_items:
            if isinstance(it, list):
                items.extend(it)
            else:
                items.append(it)

        return Module(module_name, list_of_ports, items)

    @v_args(inline=True)
    def module_instance(self, instance_name: Identifier, module_connections: List[Tuple[Identifier, Expression]]):
        return (instance_name, module_connections)

    @v_args(inline=True)
    def module_instantiation(self, module_name, *module_instances) -> List[ModuleInstance]:
        instances = []
        for module_instance in module_instances:
            instance_name, list_of_ports = module_instance

            ports = {}
            unnamed_index = 0
            for (name, expression) in list_of_ports:
                if name is None:
                    ports[unnamed_index] = expression
                    unnamed_index += 1
                else:
                    ports[name] = expression

            instances.append(ModuleInstance(module_name, instance_name, ports))

        return instances

    def net_declaration(self, args) -> List[NetDeclaration]:
        _range, names = get_range_and_names(args)
        return NetDeclaration(names, range=_range)

    def output_declaration(self, args) -> List[OutputDeclaration]:
        _range, names = get_range_and_names(args)
        return OutputDeclaration(names, range=_range)

    def input_declaration(self, args) -> List[InputDeclaration]:
        _range, names = get_range_and_names(args)
        return InputDeclaration(names, range=_range)

    def inout_declaration(self, args) -> List[InOutDeclaration]:
        _range, names = get_range_and_names(args)
        return InOutDeclaration(names, range=_range)

    @v_args(inline=True)
    def range(self, start: Number, end: Number):
        return Range(start, end)

    @v_args(inline=True)
    def number(self, string: str):
        assert isinstance(string, str)
        return Number(None, None, string)

    @v_args(inline=True)
    def number_explicit_length(self, length: str, base: str, mantissa: str):
        assert isinstance(length, str)
        assert isinstance(base, str)
        assert isinstance(mantissa, str)
        length = int(length)
        return Number(length, base, mantissa)

    @v_args(inline=True)
    def number_implicit_length(self, base: str, mantissa: str):
        assert isinstance(base, str)
        assert isinstance(mantissa, str)
        return Number(None, base, mantissa)

    def concatenation(self, args) -> Concatenation:
        result = []
        for x in args:
            if isinstance(x, Concatenation):
                result.extend(x.elements)
            else:
                result.append(x)
        return Concatenation(result)

    @v_args(inline=True)
    def start(self, *description):
        return Netlist(list(description))


def parse_verilog(data: str) -> Netlist:
    """
    Parse a string containing data of a verilog file.
    :param data: Raw verilog string.
    :return:
    """
    verilog_parser = Lark(verilog_grammar, parser='lalr', transformer=VerilogTransformer())
    netlist = verilog_parser.parse(data)
    assert isinstance(netlist.modules, list)
    return netlist


_testdata_1 = r"""
module blabla(port1, port_2);
    input [0:1234] asdf;
    output [1:3] qwer;
    wire [1234:45] mywire;

    assign a = b;

    assign {a, b[1], c[0: 39]} = {x, y[5], z[1:40]};
    assign {a, b[1], c[0: 39]} = {x, y[5], 1'h0 };
    (* asdjfasld ajsewkea 3903na ;lds *)
    wire zero_set;
    OR _blabla_ ( .A(netname), .B (qwer) );
    OR blabla2 ( .A(netname), .B (1'b0) );

wire zero_res;
  (* src = "alu_shift.v:23" *)
  wire zero_set;
  NOT _072_ (
    .A(func_i[2]),
    .Y(_008_)
  );

endmodule
"""

_testdata_2 = r"""
module something (A, B);
  input A;
  output B;
  not gate(A, B);
endmodule
"""

_testdata_3 = r"""
not gate(B, A);
"""

def test_parse_verilog1():
	"""
    >>> parse_verilog(_testdata_1)
    Netlist([module blabla(port1, port_2);
        input [0:1234] asdf;
        output [1:3] qwer;
        wire [1234:45] mywire;
        assign a = b;
        assign {a, b[1], c[0:39]} = {x, y[5], z[1:40]};
        assign {a, b[1], c[0:39]} = {x, y[5], 1'h0};
        wire zero_set;
        OR _blabla_(.A(netname), .B(qwer));
        OR blabla2(.A(netname), .B(1'b0));
        wire zero_res;
        wire zero_set;
        NOT _072_(.A(func_i[2]), .Y(_008_));
    endmodule])
    """


def test_parse_verilog2():
	"""
    >>> parse_verilog(_testdata_2)
    Netlist([module something(A, B);
        input A;
        output B;
        not gate(.0(A), .1(B));
    endmodule])
    """

def test_parse_verilog3():
	"""
    >>> verilog_parser = Lark(verilog_grammar, parser='lalr', transformer=VerilogTransformer(), start='module_instantiation')
    >>> verilog_parser.parse(_testdata_3)
    [not gate(.0(B), .1(A))]
    """
