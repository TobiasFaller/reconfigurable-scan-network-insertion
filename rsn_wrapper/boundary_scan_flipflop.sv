module boundary_scan_flipflop(
	// Boundary Interface
	input I,
	output O,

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

	boundary_scan_flipflop_impl impl(
		.in_clock(TCK),
		.in_reset(RST),
		.in_scan_in(SI),
		.in_data_in(I),
		.in_scan_mode(MODE),
		.in_cell_select(SEL),
		.in_shift_enable(SE),
		.in_capture_enable(CE),
		.in_update_enable(UE),
		.out_scan_out(SO),
		.out_data_out(O)
	);

endmodule
