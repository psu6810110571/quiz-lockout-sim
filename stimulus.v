`timescale 1ns / 1ns

// =============================================================================
// Course  : 240-228 Digital Systems / Logic Design (Assignment 2)
// Project : 4-Player First-Responder Quiz Lockout System
// Hardware Mapping (4 ICs):
//   - IC1: 74LS04 (Hex Inverter)       : Active-Low btn_n[3:0] -> Active-High p[3:0]
//                                        and unlocked -> buzzer
//   - IC2: 74LS32 (Quad 2-Input OR)    : Combines p[3:0] -> any_press
//   - IC3: 74LS08 (Quad 2-Input AND)   : Checks unlocked = ~q[0]&~q[1]&~q[2]&~q[3]
//                                        and gates clock clk_latch = any_press & unlocked
//   - IC4: 74LS175 (Quad D Flip-Flop)  : Latches first-responder p[3:0] -> led[3:0]
// =============================================================================

module quiz_lockout_4p (led, buzzer, btn_n, rst_n);
    output [3:0] led;
    output       buzzer;
    input  [3:0] btn_n;   // Active-Low push buttons: btn_n[0]=P1, [1]=P2, [2]=P3, [3]=P4
    input        rst_n;   // Active-Low master reset button (Host)

    // Internal wires and flip-flop storage
    wire [3:0] p;         // Active-High button signals (74LS04 output)
    wire       any_press; // High when any player presses a button (74LS32 output)
    wire       unlocked;  // High when no player is latched yet (74LS08 output)
    wire       clk_latch; // Gated clock pulse to latch first responder (74LS08 output)
    reg  [3:0] q;         // 74LS175 Quad D Flip-Flop Q outputs

    // -------------------------------------------------------------------------
    // IC1: 74LS04 (Hex Inverter)
    // Inverts Active-Low buttons btn_n[3:0] to Active-High p[3:0]
    // -------------------------------------------------------------------------
    assign p = ~btn_n;

    // -------------------------------------------------------------------------
    // IC2: 74LS32 (Quad 2-Input OR Gate)
    // ORs all 4 player button signals into any_press
    // -------------------------------------------------------------------------
    assign any_press = p[0] | p[1] | p[2] | p[3];

    // -------------------------------------------------------------------------
    // IC3: 74LS08 (Quad 2-Input AND Gate)
    // 1) unlocked  = ~q[0] & ~q[1] & ~q[2] & ~q[3] (uses Q_bar from 74LS175)
    // 2) clk_latch = any_press & unlocked with #1 propagation delay to prevent
    //    delta-cycle race between D inputs (p) and CLK (clk_latch)
    // -------------------------------------------------------------------------
    assign unlocked = ~q[0] & ~q[1] & ~q[2] & ~q[3];
    assign #1 clk_latch = any_press & unlocked;

    // -------------------------------------------------------------------------
    // IC4: 74LS175 (Quad D Flip-Flop with Asynchronous Active-Low Clear)
    // Captures p[3:0] on posedge clk_latch; clears to 4'b0000 on negedge rst_n
    // -------------------------------------------------------------------------
    always @(posedge clk_latch or negedge rst_n) begin
        if (!rst_n)
            q <= 4'b0000;
        else
            q <= p;
    end

    // -------------------------------------------------------------------------
    // Outputs: Player indicator LEDs and Buzzer (74LS04 inverter on unlocked)
    // -------------------------------------------------------------------------
    assign led    = q;
    assign buzzer = ~unlocked;

endmodule


// =============================================================================
// Test Bench: stimulus
// =============================================================================
module stimulus;
    reg  [3:0] btn_n;
    reg        rst_n;
    wire [3:0] led;
    wire       buzzer;

    // Instantiate Device Under Test (DUT)
    quiz_lockout_4p dut (
        .led    (led),
        .buzzer (buzzer),
        .btn_n  (btn_n),
        .rst_n  (rst_n)
    );

    // Waveform dump and transcript monitor
    initial begin
        $timeformat(-9, 0, "", 8);
        $dumpfile("dump.vcd");
        $dumpvars(0, stimulus);

        $display("======================================================================");
        $display("  4-Player First-Responder Quiz Lockout System - Simulation Log");
        $display("  Course: 240-228 (Assignment 2)");
        $display("======================================================================");
        $display("Time(ns) | rst_n | btn_n[3:0] | led[3:0] | buzzer");
        $display("---------+-------+------------+----------+-------");
        $monitor("%8t |   %b   |    %4b    |   %4b   |   %b", $time, rst_n, btn_n, led, buzzer);
    end

    // Test sequence covering all 6 required cases
    initial begin
        // ---------------------------------------------------------------------
        // Case 1: Initial Reset
        // ---------------------------------------------------------------------
        $display("--- [Case 1] Initial Reset (rst_n=0, no buttons pressed) ---");
        rst_n = 1'b0;
        btn_n = 4'b1111;
        #10;

        $display("--- [Case 1b] Release Reset (System Ready / Unlocked) ---");
        rst_n = 1'b1;
        #10;

        // ---------------------------------------------------------------------
        // Case 2: Player 1 presses -> LED[0] stays latched + Buzzer ON
        // ---------------------------------------------------------------------
        $display("--- [Case 2] Player 1 presses (btn_n=1110) -> Expect led=0001, buzzer=1 ---");
        btn_n = 4'b1110; // Player 1 presses
        #10;

        $display("--- [Case 2b] Player 1 releases (btn_n=1111) -> Expect led=0001 latched, buzzer=1 ---");
        btn_n = 4'b1111; // Player 1 releases; LED[0] must remain latched
        #10;

        // ---------------------------------------------------------------------
        // Case 3: Players 2 and 3 press to interrupt -> Must stay locked on P1
        // ---------------------------------------------------------------------
        $display("--- [Case 3a] Player 2 interrupts (btn_n=1101) -> Must stay locked at led=0001 ---");
        btn_n = 4'b1101; // Player 2 presses
        #10;

        $display("--- [Case 3b] Player 3 interrupts (btn_n=1011) -> Must stay locked at led=0001 ---");
        btn_n = 4'b1011; // Player 3 presses
        #10;

        $display("--- [Case 3c] Players 2 & 3 press together (btn_n=1001) -> Must stay locked at led=0001 ---");
        btn_n = 4'b1001; // Players 2 and 3 press simultaneously
        #10;

        $display("--- [Case 3d] Release buttons (btn_n=1111) -> Must stay locked at led=0001 ---");
        btn_n = 4'b1111; // Release all buttons
        #10;

        // ---------------------------------------------------------------------
        // Case 4: Press Reset -> LEDs OFF + Buzzer silent
        // ---------------------------------------------------------------------
        $display("--- [Case 4] Host presses Reset (rst_n=0) -> Expect led=0000, buzzer=0 ---");
        rst_n = 1'b0;
        #10;

        $display("--- [Case 4b] Host releases Reset (rst_n=1) -> System Ready for Round 2 ---");
        rst_n = 1'b1;
        #10;

        // ---------------------------------------------------------------------
        // Case 5: Player 3 presses -> LED[2] latched + Buzzer ON; P4 interrupts -> locked
        // ---------------------------------------------------------------------
        $display("--- [Case 5a] Player 3 presses (btn_n=1011) -> Expect led=0100, buzzer=1 ---");
        btn_n = 4'b1011; // Player 3 presses
        #10;

        $display("--- [Case 5b] Player 3 releases (btn_n=1111) -> Expect led=0100 latched, buzzer=1 ---");
        btn_n = 4'b1111; // Player 3 releases
        #10;

        $display("--- [Case 5c] Player 4 interrupts (btn_n=0111) -> Must stay locked at led=0100 ---");
        btn_n = 4'b0111; // Player 4 presses to interrupt
        #10;

        $display("--- [Case 5d] Player 4 releases (btn_n=1111) -> Must stay locked at led=0100 ---");
        btn_n = 4'b1111; // Player 4 releases
        #10;

        // ---------------------------------------------------------------------
        // Case 6: Final Reset to end simulation
        // ---------------------------------------------------------------------
        $display("--- [Case 6] Final Reset (rst_n=0) -> Expect led=0000, buzzer=0 ---");
        rst_n = 1'b0;
        #10;

        $display("--- [Case 6b] Release Reset (rst_n=1) & Finish Simulation ---");
        rst_n = 1'b1;
        #10;

        $display("======================================================================");
        $display("  Simulation Completed Successfully at Time = %0t ns", $time);
        $display("======================================================================");
        $finish;
    end
endmodule
