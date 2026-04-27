`default_nettype none

module sib_mux_post_impl(
	input in_clock,
	input in_reset,
	input in_scan_in,
	input in_cell_select,
	input in_shift_enable,
	input in_capture_enable,
	input in_update_enable,
	output out_scan_out,

	output to_clock,
	output to_reset,
	output to_scan_in,
	output to_cell_select,
	output to_shift_enable,
	output to_capture_enable,
	output to_update_enable,
	input from_scan_out
);

	reg reg_capture = 1'h x;
	reg reg_update = 1'h x;

	wire wire_mux_shift_enable;
	wire wire_mux_capture_enable;
	wire wire_mux_update_enable;
	wire wire_mux_post;

	assign wire_mux_shift_enable = (in_shift_enable & in_cell_select)
		? in_scan_in : reg_capture;

	assign wire_mux_capture_enable = (in_capture_enable & in_cell_select)
		? reg_update : wire_mux_shift_enable;

	assign wire_mux_update_enable = (in_update_enable & in_cell_select)
		? reg_capture : reg_update;

	always_ff @(posedge in_clock) reg_capture <= in_reset
		? 1'h 0 : wire_mux_capture_enable;
	always_ff @(posedge in_clock) reg_update <= in_reset
		? 1'h 0 : wire_mux_update_enable;

	assign out_scan_out = reg_update ? from_scan_out : reg_capture;

	assign to_clock = in_clock;
	assign to_reset = in_reset;
	assign to_scan_in = reg_capture;
	assign to_cell_select = (reg_update & in_cell_select);
	assign to_shift_enable = (in_shift_enable & in_cell_select);
	assign to_capture_enable = (in_capture_enable & in_cell_select);
	assign to_update_enable = (in_update_enable & in_cell_select);

endmodule
