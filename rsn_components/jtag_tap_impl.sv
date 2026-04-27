`default_nettype none

module jtag_tap_impl (
    // JTAG Interface
    input  wire jtag_in_trst,
    input  wire jtag_in_tck,
    input  wire jtag_in_tdi,
    input  wire jtag_in_tms,
    output wire jtag_out_tdo,

    // Host Interface
    output wire rsn_out_clock,
    output wire rsn_out_reset,
    output wire rsn_out_scan_in,
    output wire rsn_out_scan_mode,
    output wire rsn_out_cell_select,
    output wire rsn_out_shift_enable,
    output wire rsn_out_capture_enable,
    output wire rsn_out_update_enable,
    input  wire rsn_in_scan_out
);

    // ------------------------------------------------------------------------
    // TAP controller state
    // ------------------------------------------------------------------------

    typedef enum {
        state_reset, state_run,
        state_select_dr, state_capture_dr, state_shift_dr, state_exit1_dr, state_pause_dr, state_exit2_dr, state_update_dr,
        state_select_ir, state_capture_ir, state_shift_ir, state_exit1_ir, state_pause_ir, state_exit2_ir, state_update_ir
    } tap_state_t;

    tap_state_t tap_state = state_reset;

    // Transition state machine for TAP controller
    always_ff @(posedge jtag_in_tck)
    begin
        case (tap_state)
            state_reset:      tap_state <= (jtag_in_tms == 1'b 0) ? state_run        : state_reset;
            state_run:        tap_state <= (jtag_in_tms == 1'b 0) ? state_run        : state_select_dr;

            state_select_dr:  tap_state <= (jtag_in_tms == 1'b 0) ? state_capture_dr : state_select_ir;
            state_capture_dr: tap_state <= (jtag_in_tms == 1'b 0) ? state_shift_dr   : state_exit1_dr;
            state_shift_dr:   tap_state <= (jtag_in_tms == 1'b 0) ? state_shift_dr   : state_exit1_dr;
            state_exit1_dr:   tap_state <= (jtag_in_tms == 1'b 0) ? state_pause_dr   : state_update_dr;
            state_pause_dr:   tap_state <= (jtag_in_tms == 1'b 0) ? state_pause_dr   : state_exit2_dr;
            state_exit2_dr:   tap_state <= (jtag_in_tms == 1'b 0) ? state_shift_dr   : state_update_dr;
            state_update_dr:  tap_state <= (jtag_in_tms == 1'b 0) ? state_run        : state_select_dr;

            state_select_ir:  tap_state <= (jtag_in_tms == 1'b 0) ? state_capture_ir : state_reset;
            state_capture_ir: tap_state <= (jtag_in_tms == 1'b 0) ? state_shift_ir   : state_exit1_ir;
            state_shift_ir:   tap_state <= (jtag_in_tms == 1'b 0) ? state_shift_ir   : state_exit1_ir;
            state_exit1_ir:   tap_state <= (jtag_in_tms == 1'b 0) ? state_pause_ir   : state_update_ir;
            state_pause_ir:   tap_state <= (jtag_in_tms == 1'b 0) ? state_pause_ir   : state_exit2_ir;
            state_exit2_ir:   tap_state <= (jtag_in_tms == 1'b 0) ? state_shift_ir   : state_update_ir;
            state_update_ir:  tap_state <= (jtag_in_tms == 1'b 0) ? state_run        : state_select_dr;
        endcase

        if (jtag_in_trst) tap_state <= state_reset;
    end

    // ------------------------------------------------------------------------
    // TAP controller register
    // ------------------------------------------------------------------------

    // Registers numbers are equal to the instruction register command for simplicity
    typedef enum bit[7:0] {
        register_bypass = 8'h FF, // BYPASS
        register_idcode = 8'h 01, // IDCODE
        register_rsn    = 8'h 02  // EXTEST, INTEST
    } tap_register_t;

    tap_register_t reg_data = register_bypass;

    wire reg_ir_capture = (tap_state == state_capture_ir);
    wire reg_ir_shift   = (tap_state == state_shift_ir);
    wire reg_ir_update  = (tap_state == state_update_ir);

    wire reg_dr_capture = (tap_state == state_capture_ir);
    wire reg_dr_shift   = (tap_state == state_shift_ir);
    wire reg_dr_update  = (tap_state == state_update_ir);

    reg [ 7:0] reg_instr  = 8'h  XX;
    reg        reg_bypass = 1'h  X;
    reg [31:0] reg_idcode = 32'h XXXXXXXX;

    // TAP controller register state update
    always_ff @(posedge jtag_in_tck)
    begin
        if (reg_ir_capture) reg_instr <= 8'h 01; // Constant value ending in 1 required
        if (reg_ir_shift)   reg_instr <= { jtag_in_tdi, reg_instr[7:1] };
        if (reg_ir_update)  reg_data  <= reg_instr;

        case (reg_data)
        register_bypass: begin
            if (reg_dr_capture) reg_bypass <= 1'h 0;
            if (reg_dr_shift)   reg_bypass <= { jtag_in_tdi };
        end
        register_idcode: begin
            if (reg_dr_capture) reg_idcode <= 32'h 01234567; // "Magic number"
            if (reg_dr_shift)   reg_idcode <= { jtag_in_tdi, reg_idcode[31:1] };
        end
        endcase
    end

    // TAP scan output multiplexer
    always_comb begin
        jtag_out_tdo = 1'b X;

        if (reg_ir_shift)        jtag_out_tdo = reg_instr[0];
        if (reg_dr_shift) begin
            case (reg_data)
                register_bypass: jtag_out_tdo = reg_bypass[0];
                register_idcode: jtag_out_tdo = reg_idcode[0];
                register_rsn:    jtag_out_tdo = rsn_in_scan_out;
            endcase
        end
    end

    // ------------------------------------------------------------------------
    // RSN Interface
    // ------------------------------------------------------------------------

    assign rsn_out_clock = jtag_in_tck;
    assign rsn_out_reset = (tap_state == state_reset);
    assign rsn_out_scan_in = jtag_in_tdi;
    assign rsn_out_scan_mode = (reg_data == register_rsn);
    assign rsn_out_cell_select = 1'h 1;
    assign rsn_out_capture_enable = rsn_out_scan_mode & reg_dr_capture;
    assign rsn_out_shift_enable   = rsn_out_scan_mode & reg_dr_shift;
    assign rsn_out_update_enable  = rsn_out_scan_mode & reg_dr_update;

endmodule
