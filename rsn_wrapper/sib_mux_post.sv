module sib_mux_post(
	// Client Interface
	input TCK,
	input RST,
	input SI,
	input SEL,
	input SE,
	input CE,
	input UE,
	output SO,

	// Host Interface
	output toTCK,
	output toRST,
	output toSI,
	output toSEL,
	output toSE,
	output toCE,
	output toUE,
	input fromSO
);
	sib_mux_post_impl impl(
		.in_clock(TCK),
		.in_reset(RST),
		.in_scan_in(SI),
		.in_cell_select(SEL),
		.in_shift_enable(SE),
		.in_capture_enable(CE),
		.in_update_enable(UE),
		.out_scan_out(SO),

		.to_clock(toTCK),
		.to_reset(toRST),
		.to_scan_in(toSI),
		.to_cell_select(toSEL),
		.to_capture_enable(toSE),
		.to_shift_enable(toCE),
		.to_update_enable(toUE),
		.from_scan_out(fromSO)
	);

endmodule
