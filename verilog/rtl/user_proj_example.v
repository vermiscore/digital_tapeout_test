// =============================================================
//  user_proj_example.v
//  3x 8bit counters sharing vccd1/vssd1 (common VDD/GND)
//
//  Counter A : ÷1  (full speed)   → la_data_out[7:0]
//  Counter B : ÷4                 → la_data_out[15:8]
//  Counter C : ÷16                → la_data_out[23:16]
//
//  IO mapping:
//    io_out[7:0]   = counter_a
//    io_out[15:8]  = counter_b
//    io_out[23:16] = counter_c
// =============================================================

`default_nettype none

module user_proj_example #(
    parameter BITS = 32
)(
`ifdef USE_POWER_PINS
    inout vccd1,   // User area 1 1.8V supply  (shared by all 3 counters)
    inout vssd1,   // User area 1 digital ground(shared by all 3 counters)
`endif

    // Wishbone (unused but required by Caravel interface)
    input  wire        wb_clk_i,
    input  wire        wb_rst_i,
    input  wire        wbs_stb_i,
    input  wire        wbs_cyc_i,
    input  wire        wbs_we_i,
    input  wire [3:0]  wbs_sel_i,
    input  wire [31:0] wbs_dat_i,
    input  wire [31:0] wbs_adr_i,
    output wire        wbs_ack_o,
    output wire [31:0] wbs_dat_o,

    // Logic Analyzer (128bit)
    input  wire [127:0] la_data_in,
    output wire [127:0] la_data_out,
    input  wire [127:0] la_oenb,

    // IO Pads (38本)
    input  wire [`MPRJ_IO_PADS-1:0] io_in,
    output wire [`MPRJ_IO_PADS-1:0] io_out,
    output wire [`MPRJ_IO_PADS-1:0] io_oeb,

    // IRQ
    output wire [2:0] irq
);

    // ----------------------------------------------------------------
    // Wishbone: not implemented, tie off
    // ----------------------------------------------------------------
    assign wbs_ack_o = 1'b0;
    assign wbs_dat_o = 32'h0000_0000;
    assign irq       = 3'b000;

    // ----------------------------------------------------------------
    // Clock & Reset (from Wishbone clock / LA override)
    // ----------------------------------------------------------------
    wire clk = (~la_oenb[64]) ? la_data_in[64] : wb_clk_i;
    wire rst = (~la_oenb[65]) ? la_data_in[65] : wb_rst_i;

    // ----------------------------------------------------------------
    // Counter outputs
    // ----------------------------------------------------------------
    wire [7:0] count_a;   // ÷1
    wire [7:0] count_b;   // ÷4
    wire [7:0] count_c;   // ÷16

    // ----------------------------------------------------------------
    // Instantiate counter A  (÷1, full speed) — shares vccd1/vssd1
    // ----------------------------------------------------------------
    counter8 counter_a (
`ifdef USE_POWER_PINS
        .vccd1 (vccd1),
        .vssd1 (vssd1),
`endif
        .clk     (clk),
        .rst     (rst),
        .div_sel (2'b00),
        .count   (count_a)
    );

    // ----------------------------------------------------------------
    // Instantiate counter B  (÷4) — shares vccd1/vssd1
    // ----------------------------------------------------------------
    counter8 counter_b (
`ifdef USE_POWER_PINS
        .vccd1 (vccd1),
        .vssd1 (vssd1),
`endif
        .clk     (clk),
        .rst     (rst),
        .div_sel (2'b01),
        .count   (count_b)
    );

    // ----------------------------------------------------------------
    // Instantiate counter C  (÷16) — shares vccd1/vssd1
    // ----------------------------------------------------------------
    counter8 counter_c (
`ifdef USE_POWER_PINS
        .vccd1 (vccd1),
        .vssd1 (vssd1),
`endif
        .clk     (clk),
        .rst     (rst),
        .div_sel (2'b10),
        .count   (count_c)
    );

    // ----------------------------------------------------------------
    // Logic Analyzer output  (127:0)
    //   [7:0]   = counter_a
    //   [15:8]  = counter_b
    //   [23:16] = counter_c
    //   [127:24] = 0
    // ----------------------------------------------------------------
    assign la_data_out = {104'b0, count_c, count_b, count_a};

    // ----------------------------------------------------------------
    // IO Pads
    //   io_oeb = 0 → output, 1 → input (high-Z)
    //   [7:0]   → counter_a  (output)
    //   [15:8]  → counter_b  (output)
    //   [23:16] → counter_c  (output)
    //   [37:24] → unused (hi-Z)
    // ----------------------------------------------------------------
    assign io_out[7:0]                        = count_a;
    assign io_out[15:8]                       = count_b;
    assign io_out[23:16]                      = count_c;
    assign io_out[`MPRJ_IO_PADS-1:24]        = '0;

    assign io_oeb[23:0]                       = 24'h000000; // output
    assign io_oeb[`MPRJ_IO_PADS-1:24]        = '1;         // hi-Z

endmodule

`default_nettype wire
