`timescale 1ns / 1ns

// Assignment 2 (240-228) - วงจรปุ่มกดแย่งตอบ 4 ผู้เล่น (Quiz Lockout)
// รหัสนักศึกษา 6810110571 Sec 02

module quiz_lockout_4p (led, buzzer, btn_n, rst_n);
    output [3:0] led;
    output       buzzer;
    input  [3:0] btn_n;  // ปุ่มผู้เล่น 4 คน (Active-Low: กด = 0)
    input        rst_n;  // ปุ่ม Reset ของพิธีกร (Active-Low: กด = 0)

    wire [3:0] p;
    wire       any_press;
    wire       unlocked;
    wire       clk_latch;
    reg  [3:0] q;

    // 74LS04: กลับสัญญาณปุ่มกดจาก Active-Low เป็น Active-High
    assign p = ~btn_n;

    // 74LS32: รวมสัญญาณปุ่มทั้ง 4 คน เช็กว่ามีคนกดเข้ามาไหม
    assign any_press = p[0] | p[1] | p[2] | p[3];

    // 74LS08: เช็กว่ายังไม่มีใครไฟติด (ปลดล็อกอยู่) แล้วค่อยปล่อยสัญญาณ Clock
    // ใส่ #1 ไว้กันสัญญาณชนกันตอนขา D กับ Clock เปลี่ยนค่าพร้อมกัน
    assign unlocked = ~q[0] & ~q[1] & ~q[2] & ~q[3];
    assign #1 clk_latch = any_press & unlocked;

    // 74LS175: จำค่าผู้กดคนแรกตอนขอบขาขึ้น หรือล้างเป็น 0 ทันทีเมื่อกด Reset
    always @(posedge clk_latch or negedge rst_n) begin
        if (!rst_n)
            q <= 4'b0000;
        else
            q <= p;
    end

    // ส่งค่าที่จำไว้ออก LED และเปิด Buzzer เมื่อระบบถูกล็อก
    assign led    = q;
    assign buzzer = ~unlocked;
endmodule


module stimulus;
    reg  [3:0] btn_n;
    reg        rst_n;
    wire [3:0] led;
    wire       buzzer;

    quiz_lockout_4p uut (
        .led(led),
        .buzzer(buzzer),
        .btn_n(btn_n),
        .rst_n(rst_n)
    );

    initial begin
        $timeformat(-9, 0, "", 6);
        $dumpfile("dump.vcd");
        $dumpvars(0, stimulus);

        $display("Time(ns) | rst_n | btn_n |  led  | buzzer");
        $display("---------+-------+-------+-------+-------");
        $monitor("%6t   |   %b   | %4b  | %4b  |   %b", $time, rst_n, btn_n, led, buzzer);
    end

    initial begin
        // 1. กด Reset เริ่มต้น แล้วปล่อยให้ระบบพร้อมทำงาน
        rst_n = 1'b0;
        btn_n = 4'b1111;
        #10;
        rst_n = 1'b1;
        #10;

        // 2. ผู้เล่น 1 กด -> ไฟ LED[0] ต้องติดค้าง + Buzzer ดัง แม้จะปล่อยปุ่มแล้ว
        btn_n = 4'b1110;
        #10;
        btn_n = 4'b1111;
        #10;

        // 3. ผู้เล่น 2 และ 3 ลองกดแทรก (ทีละคน และกดพร้อมกัน) -> ต้องล็อกค้างที่ผู้เล่น 1
        btn_n = 4'b1101;
        #10;
        btn_n = 4'b1011;
        #10;
        btn_n = 4'b1001;
        #10;
        btn_n = 4'b1111;
        #10;

        // 4. กด Reset -> ไฟดับหมด + Buzzer เงียบ
        rst_n = 1'b0;
        #10;
        rst_n = 1'b1;
        #10;

        // 5. รอบใหม่: ผู้เล่น 3 กด -> LED[2] ติดค้าง จากนั้นผู้เล่น 4 กดแทรกต้องถูกล็อก
        btn_n = 4'b1011;
        #10;
        btn_n = 4'b1111;
        #10;
        btn_n = 4'b0111;
        #10;
        btn_n = 4'b1111;
        #10;

        // 6. กด Reset ล้างค่าหลังจบรอบที่ 2
        rst_n = 1'b0;
        #10;
        rst_n = 1'b1;
        #10;

        // 7. ผู้เล่น 2 กดก่อน -> LED[1] ติดค้าง จากนั้นผู้เล่น 1 กดแทรกต้องถูกล็อก
        btn_n = 4'b1101;
        #10;
        btn_n = 4'b1111;
        #10;
        btn_n = 4'b1110;
        #10;
        btn_n = 4'b1111;
        #10;
        rst_n = 1'b0;
        #10;
        rst_n = 1'b1;
        #10;

        // 8. ผู้เล่น 4 กดก่อน -> LED[3] ติดค้าง จากนั้นผู้เล่น 3 กดแทรกต้องถูกล็อก
        btn_n = 4'b0111;
        #10;
        btn_n = 4'b1111;
        #10;
        btn_n = 4'b1011;
        #10;
        btn_n = 4'b1111;
        #10;
        rst_n = 1'b0;
        #10;
        rst_n = 1'b1;
        #10;

        $finish;
    end
endmodule
