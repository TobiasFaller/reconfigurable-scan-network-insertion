module jtag_tap (
	// JTAG Interface
	input TRST,
	input TCK,
	input TDI,
	input TMS,
	output TDO,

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

	jtag_tap_impl impl(
		.jtag_in_trst(TRST),
		.jtag_in_tck(TCK),
		.jtag_in_tdi(TDI),
		.jtag_in_tms(TMS),
		.jtag_out_tdo(TDO),

		.rsn_out_clock(toTCK),
		.rsn_out_reset(toRST),
		.rsn_out_scan_in(toSI),
		.rsn_out_scan_mode(toMODE),
		.rsn_out_cell_select(toSEL),
		.rsn_out_shift_enable(toSE),
		.rsn_out_capture_enable(toCE),
		.rsn_out_update_enable(toUE),
		.rsn_in_scan_out(fromSO)
	);

endmodule
