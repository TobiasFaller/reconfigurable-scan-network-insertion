module internal_scan_flipflop(
	// Flip-Flop Interface
	input CLOCK,
	input RESET,
	input D,
	output Q,
	output QN,

	// Client Interface
	input TCK,
	input RST,
	input SI,
	input MODE,
	input SEL,
	input SE,
	input CE,
	input UE,
	output SO
);

	wire data_out;
	internal_scan_flipflop_impl impl(
		.in_clock(TCK | CLOCK),
		.in_reset(RST | RESET),
		.in_scan_in(SI),
		.in_data_in(D),
		.in_scan_mode(MODE),
		.in_cell_select(SEL),
		.in_shift_enable(SE),
		.in_capture_enable(CE),
		.in_update_enable(UE),
		.out_scan_out(SO),
		.out_data_out(data_out)
	);
	assign Q = data_out;
	assign QN = ~data_out;

endmodule
