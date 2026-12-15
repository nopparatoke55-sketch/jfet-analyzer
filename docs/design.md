# Design — JFET Analyzer (Lab 05)

เอกสารนี้อธิบาย Requirements, Data Contract และ Architecture ของโปรแกรม
N-channel JFET Analyzer สำหรับ Lab 5 (DC Transfer + Self-Bias)

---

## 1. Problem Statement

นักศึกษา Electrical Engineering ต้องหา Transfer Characteristic และ Q-point
ของวงจร Self-Bias ด้วยมือบ่อยครั้ง กระบวนการนี้ต้องแก้สมการ Shockley ร่วมกับ
เส้นไบอัส ทำให้ได้สมการกำลังสองที่มีสองราก และยังต้องตรวจเงื่อนไข Saturation
(`VDS >= VGS - VP`) อีกชั้นหนึ่ง โปรแกรมนี้รวบขั้นตอนเหล่านั้นไว้ในคำสั่งเดียว
แสดงผลพร้อมหน่วย และ **ปฏิเสธ/เตือน** เมื่อคำตอบอยู่นอกขอบเขตของแบบจำลอง
แทนที่จะคืนตัวเลขที่ดูถูกต้องแต่ใช้ไม่ได้

## 2. Functional Requirements

| ID | ข้อกำหนด | Input | Output |
|---|---|---|---|
| FR-01 | คำนวณกระแส `ID` จาก `IDSS`, `VP`, `VGS` ตาม Shockley และแยกช่วง Cutoff/Saturation | `IDSS` (mA), `VP` (V), `VGS` (V) | `ID` (mA) + `region` |
| FR-02 | สร้างชุดข้อมูล Transfer Curve ตั้งแต่ `VP` ถึง `0 V` และบันทึกเป็นกราฟที่มีหน่วย | `IDSS`, `VP`, จำนวนจุด, path | list ของ `(VGS, ID)` และไฟล์ `.png` |
| FR-03 | แก้สมการ Self-Bias หา Q-point และรายงาน `IDQ`, `VGSQ`, `VDSQ`, `VD`, `VS` | `VDD` (V), `RD` (kΩ), `RS` (kΩ), `IDSS`, `VP` | dict ของ Q-point + `status` |
| FR-04 | ตรวจ Operating Region ด้วย `VDS >= VGS - VP` และเตือนเมื่อไม่ผ่าน | ผลจาก FR-03 | `status` = `SATURATION` / `WARNING` |
| FR-05 | ปฏิเสธ Input ที่ผิดแบบจำลองพร้อมข้อความอธิบาย (ไม่คืนค่าตัวเลข) | `VP >= 0`, `IDSS <= 0`, `VGS > 0`, `RS <= 0` | ข้อความ error ทาง stderr + exit code 2 |
| FR-06 | รันชุดทดสอบ J1–J6 แล้วสรุป PASS/FAIL ได้ในคำสั่งเดียว | ไม่มี | ตารางผล + จำนวนเคสที่ผ่าน |
| FR-07 | วาดกราฟ Q-point ที่แสดงเส้น Transfer, เส้นไบอัส `VGS = −ID·RS`, จุด Q และกล่องค่า `IDQ/VGSQ/VDSQ/STATUS` | `BiasParams`, ผลจาก FR-03 | ไฟล์ `.png` |

## 3. Non-functional Requirements

| ID | ข้อกำหนด |
|---|---|
| NFR-01 | ทุก Output ที่เป็นตัวเลขต้องมีหน่วยกำกับ (V, mA, kΩ) และใช้ระบบหน่วยเดียวตลอดโปรแกรม |
| NFR-02 | โปรแกรมต้องไม่รายงานผล "สำเร็จ" เมื่อ Input ผิดหรือโมเดลใช้ไม่ได้ — ต้องมี Warning/Error ที่แยกแยะได้ |
| NFR-03 | ต้องรันซ้ำได้ด้วย Python 3.10+ และ dependency เดียวคือ `matplotlib` (ถ้าไม่มี จะ fallback เป็นกราฟ ASCII) |
| NFR-04 | ฟังก์ชันคำนวณต้องแยกจากส่วนแสดงผล เพื่อให้ตรวจด้วยมือและนำไปใช้ซ้ำได้ |

## 4. Acceptance Criteria (Input → Expected Behavior)

| ID | Input | Expected Behavior |
|---|---|---|
| AC-01 (J1) | `IDSS = 8 mA, VP = −4 V, VGS = 0 V` | `ID = IDSS = 8.000 mA` |
| AC-02 (J2) | `VGS = VP = −4 V` | `ID = 0 mA`, region = `cutoff` |
| AC-03 (J3) | `VGS = −2 V` | `ID = 2.000 mA` (ตรงกับการคำนวณมือ) |
| AC-04 (J4) | `VDD = 15 V, RD = 2 kΩ, RS = 1 kΩ, IDSS = 8 mA, VP = −4 V` | `IDQ = 2.000 mA`, `VGSQ = −2.000 V`, `VDSQ = 9.000 V`, `SATURATION` |
| AC-05 (J5) | เปลี่ยนเฉพาะ `VDD = 6 V` | `STATUS = WARNING` (ไม่ใช่ Q-point ที่เชื่อถือได้) |
| AC-06 (J6) | `VP >= 0` หรือ `VGS > 0` | ปฏิเสธ Input พร้อมข้อความ error ที่อ่านเข้าใจ |

## 5. Input / Output Contract

หน่วยที่เลือก: **mA, kΩ, V** (ทำให้ `V = I[mA] × R[kΩ]` โดยไม่ต้องแปลง)

### Input

| ชื่อ | สัญลักษณ์ | หน่วย | ชนิด | ช่วงที่ยอมรับ | หมายเหตุ |
|---|---|---|---|---|---|
| `idss_ma` | IDSS | mA | float | `> 0` | กระแสอิ่มตัวที่ `VGS = 0` |
| `vp_v` | VP | V | float | `< 0` | `VP = VGS(off)` ของ N-channel |
| `vgs_v` | VGS | V | float | `VP <= VGS <= 0` | ค่านอกช่วง → cutoff หรือ error |
| `vdd_v` | VDD | V | float | `> 0` | แหล่งจ่ายฝั่ง Drain |
| `rd_kohm` | RD | kΩ | float | `>= 0` | ตัวต้านทาน Drain |
| `rs_kohm` | RS | kΩ | float | `> 0` | ตัวต้านทาน Source (ใช้สร้างไบอัส) |
| `points` | — | จำนวน | int | `>= 2` | จำนวนจุดบนกราฟ |

### Output

| ชื่อ | หน่วย | ความหมาย |
|---|---|---|
| `id_ma` | mA | กระแส Drain ที่คำนวณได้ |
| `region` | — | `cutoff` / `saturation` (ระดับจุดเดียว) |
| `idq_ma` | mA | กระแส Drain ที่ Q-point |
| `vgsq_v` | V | แรงดัน Gate–Source ที่ Q-point (`= −IDQ·RS`) |
| `vdsq_v` | V | แรงดัน Drain–Source ที่ Q-point (`= VDD − IDQ·(RD+RS)`) |
| `vd_v`, `vs_v` | V | แรงดันที่ขา Drain และ Source เทียบกราวด์ |
| `vds_min_v` | V | ขอบเขต Saturation `= VGSQ − VP` |
| `status` | — | `SATURATION` / `WARNING` / `NO_VALID_ROOT` |
| `message` | — | คำอธิบายผลหรือเหตุผลของ Warning |

**สัญญาพิเศษ:** ถ้า `status != "SATURATION"` ตัวเลข Q-point ห้ามถูกนำไปใช้
เป็นคำตอบสุดท้ายโดยไม่แสดง `message` ประกอบ

## 6. Architecture / Data Flow

```mermaid
flowchart LR
    A["User Inputs<br/>CLI arguments"] --> B["Validate<br/>units + ranges"]
    B -->|invalid| E["Error message<br/>exit code 2"]
    B -->|valid| C["Transfer Model<br/>ID(VGS), curve samples"]
    B -->|valid| D["Self-Bias Solver<br/>bisection + region check"]
    C --> F["Results<br/>table + plot"]
    D --> F
    F --> G["Student Verify<br/>validation.md vs hand calc"]
```

```
src/jfet_model.py   JfetParams.validate()        ตรวจ IDSS/VP
                    transfer_current()           ID ที่ VGS หนึ่งค่า + region
                    transfer_curve()             ชุดข้อมูล VP..0 V
src/self_bias.py    BiasParams.validate()        ตรวจ VDD/RD/RS
                    solve_qpoint()               bisection + VDS check
src/main.py         cmd_transfer()               CLI: ตาราง + CSV + กราฟ
                    cmd_qpoint()                 CLI: Q-point + status
                    cmd_validate()               รัน J1–J6
```

### Module responsibilities

| Module | รับอะไร | คืนอะไร | ไม่ทำอะไร |
|---|---|---|---|
| `jfet_model` | `JfetParams`, `VGS` | `ID`, `region`, `note` | ไม่รู้จัก RD/RS/VDD |
| `self_bias` | `BiasParams` | Q-point, `status`, `message` | ไม่สร้างกราฟ ไม่พิมพ์ผล |
| `main` | argv | ข้อความ/stdout/ไฟล์ | ไม่คำนวณสมการเอง |

## 7. Design Decisions

1. **bisection บนช่วง `[0, min(IDSS, |VP|/RS)]`** — `f(0) = IDSS > 0` และ
   `f(|VP|/RS) = −|VP|/RS < 0` จึงมีรากเดียวในช่วงนี้ และรากที่ได้มี
   `VGS` อยู่ในช่วงฟิสิกส์เสมอ ไม่ต้องเลือกจากรากกำลังสอง
2. **คืนค่าเป็น dict พร้อม `status`** — ป้องกันการเอาเลขไปใช้โดยไม่ดู Warning
3. **แยก Transfer กับ Self-Bias** — ทดสอบทีละส่วนตามลำดับ Step 5 → Step 6
4. **matplotlib เป็น optional** — ถ้าไม่มีจะพิมพ์กราฟ ASCII เพื่อให้ยังมีหลักฐานการรัน
5. **ไม่ใช้ dependency อื่น** — ไม่มี SciPy/NumPy/Flask ตาม Scope ของ Lab 5
6. **กราฟ Q-point มีเส้นไบอัสและจุดตัด** — ใช้เป็นหลักฐานเชิงภาพว่า Q-point
   คือจุดตัดของ Transfer กับเส้น `VGS = −ID·RS` ไม่ใช่แค่ตัวเลขที่คำนวณได้
   และใช้สี/กล่อง STATUS ต่างกันเมื่อผลเป็น WARNING

## 8. Approval

**Design reviewed and approved by me.**

เหตุผล: โครงสร้างนี้แยกความรับผิดชอบตรงตาม Data Flow ในใบงาน (Input → Validate
→ Transfer/Self-Bias → Result) ทำให้ตรวจ Transfer ด้วยมือได้ก่อน แล้วจึงต่อ
Self-Bias โดยไม่ต้องรื้อโค้ด และทุก Output ยังตรวจเทียบกับ `validation.md` ได้
