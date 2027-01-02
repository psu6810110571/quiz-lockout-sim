`timescale 1ns / 1ns
// ทดสอบพฤติกรรมขอบของวงจร (ใช้ร่วมกับโมดูล quiz_lockout_4p ใน stimulus.v)
// รัน: iverilog -o limits.out limits_tb.v stimulus.v -s limits_tb && vvp limits.out
module limits_tb;
    reg  [3:0] btn_n;
    reg        rst_n;
    wire [3:0] led;
    wire       buzzer;

    quiz_lockout_4p uut (.led(led), .buzzer(buzzer), .btn_n(btn_n), .rst_n(rst_n));

    initial begin
        // A) ผู้เล่น 1 และ 2 กดในจังหวะเดียวกัน
        btn_n = 4'b1111; rst_n = 1'b0; #10; rst_n = 1'b1; #10;
        btn_n = 4'b1100; #10;
        $display("A) P1+P2 same time          : led=%b buzzer=%b", led, buzzer);

        // B) ผู้เล่น 1 กดค้างไว้ขณะปล่อย Reset แล้วผู้เล่น 2 กด
        btn_n = 4'b1110; rst_n = 1'b0; #10; rst_n = 1'b1; #10;
        btn_n = 4'b1100; #10;
        $display("B) P1 held at reset, P2 press: led=%b buzzer=%b", led, buzzer);

        // C) ปล่อยทุกปุ่ม แล้วผู้เล่น 2 กดใหม่
        btn_n = 4'b1111; #10; btn_n = 4'b1101; #10;
        $display("C) release all, P2 again     : led=%b buzzer=%b", led, buzzer);
        $finish;
    end
endmodule
