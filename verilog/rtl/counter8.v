// 8bit counter with power pins
// divider: output toggles every (2^N) clocks
module counter8 (
`ifdef USE_POWER_PINS
    inout vccd1,
    inout vssd1,
`endif
    input  wire       clk,
    input  wire       rst,
    input  wire [1:0] div_sel,  // 00=÷1, 01=÷4, 10=÷16
    output reg  [7:0] count
);
    reg [3:0] pre_div;
    reg       clk_en;

    // Prescaler
    always @(posedge clk) begin
        if (rst) begin
            pre_div <= 4'h0;
            clk_en  <= 1'b0;
        end else begin
            case (div_sel)
                2'b00: begin clk_en <= 1'b1; end          // ÷1 : always enable
                2'b01: begin                               // ÷4
                    pre_div <= pre_div + 1;
                    clk_en  <= (pre_div == 4'd2);
                    if (pre_div == 4'd2) pre_div <= 4'h0;
                end
                2'b10: begin                               // ÷16
                    pre_div <= pre_div + 1;
                    clk_en  <= (pre_div == 4'd14);
                    if (pre_div == 4'd14) pre_div <= 4'h0;
                end
                default: clk_en <= 1'b0;
            endcase
        end
    end

    // Counter
    always @(posedge clk) begin
        if (rst)
            count <= 8'h00;
        else if (clk_en)
            count <= count + 1;
    end

endmodule
