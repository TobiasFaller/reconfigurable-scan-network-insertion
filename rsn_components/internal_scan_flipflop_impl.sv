`default_nettype none

module internal_scan_flipflop_impl(
	input in_clock,
	input in_reset,
	input in_scan_in,
	input in_data_in,
	input in_scan_mode,
	input in_cell_select,
	input in_shift_enable,
	input in_capture_enable,
	input in_update_enable,
	output out_scan_out,
	output out_data_out
);

	reg reg_capture = 1'h x;
	reg reg_update = 1'h x;

	wire wire_mux_shift_enable;
	wire wire_mux_capture_enable;
	wire wire_mux_update_enable;

	assign wire_mux_shift_enable = (in_shift_enable & in_cell_select)
		? in_scan_in : reg_capture;

	assign wire_mux_capture_enable = (in_capture_enable & in_cell_select)
		? in_data_in : wire_mux_shift_enable;

	assign wire_mux_update_enable = (in_update_enable & in_cell_select)
		? reg_capture : reg_update;

	always_ff @(posedge in_clock) reg_capture <= in_reset
		? 1'h 0 : wire_mux_capture_enable;
	always_ff @(posedge in_clock) reg_update <= in_reset
		? 1'h 0 : (in_scan_mode ? wire_mux_update_enable : in_data_in);

	assign out_scan_out = reg_capture;
	assign out_data_out = reg_update;

endmodule
