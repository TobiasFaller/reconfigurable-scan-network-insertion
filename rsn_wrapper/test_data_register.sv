module test_data_register(
	// Data Interface
	input DI,
	output DO,

	// Client Interface
	input TCK,
	input RST,
	input SI,
	input SEL,
	input SE,
	input CE,
	input UE,
	output SO
);

	test_data_register_impl impl(
		.in_clock(TCK),
		.in_reset(RST),
		.in_scan_in(SI),
		.in_data_in(DI),
		.in_cell_select(SEL),
		.in_shift_enable(SE),
		.in_capture_enable(CE),
		.in_update_enable(UE),
		.out_scan_out(SO),
		.out_data_out(DO)
	);

endmodule
