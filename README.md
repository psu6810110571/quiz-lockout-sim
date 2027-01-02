# 4-Player First-Responder Quiz Lockout System (240-228 Assignment 2)

- **Course:** 240-228 ตรรกศาสตร์ดิจิทัลและไมโครคอนโทรลเลอร์ (Digital Logic and Microcontroller)
- **Student:** นายชิษณุ แซ่เลี่ยง — รหัสนักศึกษา `6810110571` กลุ่มเรียน (Section) `02`
- **Advisor:** รศ.ดร. ทวีศักดิ์ เรื่องพีระกุล
- **Live Interactive Web Simulator:** https://quiz-lockout-sim.vercel.app/

---

## Repository Files

| File | Description |
| :--- | :--- |
| `stimulus.v` | โมดูล `quiz_lockout_4p` (4 ICs: `74LS04`, `74LS32`, `74LS08`, `74LS175`) + Test Bench 8 เคส (`0–280 ns`) |
| `limits_tb.v` | Test Bench เสริมทดสอบกรณีขอบเขตทางเวลา (กดพร้อมกันภายในความหน่วงเกต / กดปุ่มค้างขณะปล่อย Reset) |
| `simulation_log.txt` | ผลรัน Transcript จาก Icarus Verilog 13.0 (`iverilog` / `vvp`) |
| `dump.vcd` | ข้อมูลคลื่นสัญญาณ VCD จากการจำลองทั้ง 8 เคส (`0–280 ns`) |
| `plot_waveform.py` | สคริปต์ Python (`matplotlib`) สำหรับวาดกราฟคลื่นสัญญาณ `waveform.png` |
| `waveform.png` | กราฟคลื่นสัญญาณดิจิทัลทั้ง 8 เคส ความละเอียด 300 DPI |
| `schematic.png` / `schematic.svg` | ผังวงจรสมบูรณ์ตรงตามบอร์ดจริง (Wish Board 206) และโค้ด Verilog |
| `draw_schematic.py` | สคริปต์ Python สำหรับสร้างผังวงจร `schematic.png` และ `schematic.svg` |
| `index.html` | เว็บจำลองวงจรแบบโต้ตอบออนไลน์ (3D Hardware Console, Stage, 4-IC Circuit, Real-Time Waveform) |

---

## Complete Hardware Schematic (Wish Board 206 — 4× 74LS ICs)

![Schematic Diagram](schematic.png)

---

## Verilog Simulation Waveform (8 Test Cases, `0–280 ns`)

![Simulation Waveform](waveform.png)
