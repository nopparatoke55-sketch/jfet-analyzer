# jfet-analyzer

**ENG29 2121 — Lab 06 · FET Bias & Q-Point Analyzer (ต่อยอดจาก Lab 05)**
Web UI + ตัวแก้สมการ DC Q-point สำหรับ **N-channel JFET, d-MOSFET และ e-MOSFET**
ครอบคลุม **EE01–EE09** และวิธีไบอัสทั้ง 4 แบบ (Fixed, Self, Voltage-Divider,
Drain-to-Gate Feedback) พร้อมกราฟ Transfer × Bias Line, DC Drain Load Line,
Node Voltages, สมการแบบแทนค่า และการตรวจ Operating Region / คำเตือน

- ทุกหน่วยเป็น **V, kΩ, mA** และ **K ใน mA/V²** (`V = I[mA] × R[kΩ]`)
- ผลตัวเลข กราฟ และสถานะทุกชิ้นคำนวณจาก Input ปัจจุบันชุดเดียวกัน
- โปรแกรม **ไม่รายงานเป็น Q-point ที่ใช้ได้** เมื่ออยู่ผิด Region หรือผิดขอบเขตโมเดล
  (Cutoff / WARNING / INPUT_INVALID) และไม่แสดงค่าค้างจาก Input ก่อนหน้า
- Web UI ใช้ Python standard library (`http.server`) + vanilla HTML/CSS/JS/SVG
  ไม่ต้องติดตั้ง Flask/Node/Playwright

---

## เริ่มใช้งาน Web UI (Lab 06)

ต้องมี Python 3.10 ขึ้นไป (ทดสอบด้วย 3.12.7) — ไม่ต้องติดตั้ง dependency สำหรับ Web UI

```bash
python -m src.server --port 8000
```

เปิดเบราว์เซอร์อัตโนมัติที่ `http://127.0.0.1:8000/` (ถ้าไม่ต้องการให้เปิดเอง ใช้
`--no-browser`; ถ้า port ไม่ว่างเปลี่ยนเป็น `--port 8080`)

วิธีใช้:

1. เลือกกรณีศึกษา **EE01–EE09** จาก dropdown (จัดกลุ่มตามชนิด FET: JFET / d-MOSFET /
   e-MOSFET) — การเลือกกรณีคือการเลือกชนิด FET + วงจรไบอัส
2. แก้ค่าพารามิเตอร์ในช่อง Input (`VDD`, `RD`, `RS`, `R1`, `R2`, `VG`, `IDSS`, `VP`,
   `VT`, `K` ตามวงจร) ระบบจะเรียก `POST /api/analyze` และอัปเดต Q-point, Node Voltages,
   สมการ, Schematic, กราฟทั้งสอง และสถานะให้ทันที
3. ดู **Operating Status** (`SATURATION`, `CUTOFF`, `WARNING`, `INPUT_INVALID`)
   และข้อความอธิบายเหตุผล; กด **Reset ค่าเริ่มต้น** เพื่อกลับค่าอ้างอิงของกรณีนั้น
4. Deep-link สำหรับสาธิต/ตรวจซ้ำ (ใช้ได้เช่นเดียวกับการแก้ค่าใน UI):
   - `http://127.0.0.1:8000/?case=EE09` — e-MOSFET Drain Feedback
   - `http://127.0.0.1:8000/?case=EE02&rs=1.5` — เปลี่ยน `RS`
   - `http://127.0.0.1:8000/?case=EE07&vg=1` — ลด `VG` ต่ำกว่า `VT` → Cutoff
   - `http://127.0.0.1:8000/?case=EE02&vdd=6` — ลด `VDD` → Warning (VDS ≤ 0)
   - `http://127.0.0.1:8000/?case=EE01&vg=1` — JFET `VGS > 0` → Warning (model limit)
   - `http://127.0.0.1:8000/?case=EE01&vp=2` — `VP ≥ 0` → Input Invalid

### JSON API (ใช้โดย Web UI)

| Method | Path | หน้าที่ |
|---|---|---|
| GET | `/api/cases` | metadata ของ EE01–EE09 (device, bias, fields, units, defaults) |
| POST | `/api/analyze` | รับ `{ "case_id": "EE02", "params": {...} }` หรือ `{ "device": "...", "bias": "...", "params": {...} }` แล้วคืน Q-point, node voltages, steps, status, graph data |
| GET | `/api/health` | `{"ok": true}` |

---

## ผลลัพธ์ EE01–EE09 (ค่าเริ่มต้นตามใบงาน / ค่าที่เลือกเอง)

รันตรวจซ้ำได้ด้วย:

```bash
python -m src.validate_lab06
```

ผลจริง (2026-12-22, `ALL CHECKS PASSED`):

| Case | Device | Bias | IDQ [mA] | VGSQ [V] | VDSQ [V] | VG / VS / VD [V] | Status |
|---|---|---|---:|---:|---:|---|---|
| EE01 | JFET | Fixed | 2.0000 | −2.0000 | 11.0000 | −2.000 / 0.000 / 11.000 | SATURATION |
| EE02 | JFET | Self | 2.0000 | −2.0000 | 9.0000 | 0.000 / 2.000 / 11.000 | SATURATION |
| EE03 | JFET | Divider | 4.1270 | −1.1270 | 6.7460 | 3.000 / 4.127 / 10.873 | SATURATION |
| EE04 | d-MOSFET | Fixed | 12.5000 | 1.0000 | 8.7500 | 1.000 / 0.000 / 8.750 | SATURATION |
| EE05 | d-MOSFET | Self | 2.0000 | −2.0000 | 11.0000 | 0.000 / 2.000 / 13.000 | SATURATION |
| EE06 | d-MOSFET | Divider | 11.2660 | 0.7468 | 7.1138 | 3.000 / 2.253 / 9.367 | SATURATION |
| EE07 | e-MOSFET | Fixed | 4.0000 | 4.0000 | 7.0000 | 4.000 / 0.000 / 7.000 | SATURATION |
| EE08 | e-MOSFET | Divider | 2.0000 | 4.0000 | 10.0000 | 5.000 / 1.000 / 11.000 | SATURATION |
| EE09 | e-MOSFET | Drain Feedback | 4.0000 | 4.0000 | 4.0000 | 4.000 / 0.000 / 4.000 | SATURATION |

- **EE01 (เลือกเอง):** `VDD=15, RD=2, VG=−2, IDSS=8, VP=−4` — ใช้ `VG = −2 V`
  เดียวกับ `VGSQ` ของ EE02 เพื่อเทียบ Fixed กับ Self-Bias
- **EE05 (เลือกเอง):** `VDD=15, RD=1, RS=1, IDSS=8, VP=−4` — ใช้ `IDSS/VP/RS`
  ชุดเดียวกับ EE02 แต่ `RD=1 kΩ` ทำให้เห็นผลของ `RD` ต่อ `VD`/`VDS`
- EE03, EE06, EE08, EE09 มีสมการกำลังสองสองราก — ระบบเลือกรากทางฟิสิกส์
  (รายละเอียดการคำนวณมือและเหตุผลการปฏิเสธอีกรากอยู่ใน
  [`docs/lab06_validation.md`](docs/lab06_validation.md))

---

## หลักฐานการใช้งาน Web UI จริง (`outputs/web_*.png`)

ภาพทั้งหมดถ่ายจากหน้าเว็บที่เรียกเซิร์ฟเวอร์จริง (`src.server`) ผ่าน Chrome headless

**EE02 — JFET Self-Bias (ค่าเริ่มต้น)** — Transfer (Shockley) ตัดเส้นไบอัส
`VGS = −ID·RS` ที่ `(−2 V, 2 mA)` และ Q อยู่บน Drain Load Line ที่ `(9 V, 2 mA)`

![Web UI EE02](outputs/web_ui.png)

**EE06 — d-MOSFET Voltage-Divider** — ใช้ Shockley โดยยอมให้ `VGSQ = +0.747 V`
กราฟ Transfer/Bias ตัดที่ `(0.747 V, 11.266 mA)` และ Load Line มี Q `(7.114 V, 11.266 mA)`

![Web UI EE06 d-MOSFET](outputs/web_EE06.png)

**EE09 — e-MOSFET Drain-to-Gate Feedback** — Square-law ตัดเส้น Feedback
`VGS = VDD − ID·RD` ที่ `(4 V, 4 mA)` และได้ `VG = VD = VGSQ = VDSQ = 4 V`, `VS = 0`

![Web UI EE09 e-MOSFET feedback](outputs/web_EE09.png)

**Sensitivity — EE02 เปลี่ยน `RS` 1 → 1.5 kΩ** — เส้นไบอัสแบนลง, Q เลื่อนเป็น
`IDQ = 1.509 mA, VGSQ = −2.263 V, VDSQ = 9.720 V` ทั้งตัวเลขและกราฟเปลี่ยนตาม Input

![Web UI RS sensitivity](outputs/web_sensitivity_rs.png)

**Cutoff — EE07 ลด `VG` 4 → 1 V (< VT = 2 V)** — `IDQ = 0 mA, VGSQ = 1 V, VDSQ = 15 V`
สถานะ `CUTOFF` (ไม่ใช้ Shockley กับ e-MOSFET)

![Web UI cutoff](outputs/web_cutoff.png)

**Warning (Operating Region) — EE02 ลด `VDD` 15 → 6 V** — สมการให้ `IDQ = 2 mA`
แต่ `VDSQ = 0 V < VGS − VP = 2 V` จึงเป็น `WARNING` ไม่รับรองเป็น Q-point ที่ใช้ได้

![Web UI warning](outputs/web_warning.png)

**Warning (Model Limit) — EE01 ตั้ง `VG = +1 V` บน JFET** — `VGS > 0` นอกขอบเขต
Shockley ของ JFET (Gate junction forward bias) จึงเป็น `WARNING`

![Web UI model limit](outputs/web_model_limit.png)

**Input Invalid — EE01 ตั้ง `VP = +2 V`** — แสดง error และล้าง Q-point/กราฟเดิม
ไม่แสดงผลค้างจาก Input ก่อนหน้า

![Web UI input invalid](outputs/web_invalid.png)

> ภาพหลักฐานรายเคสครบทุกกรณี (ถ่ายจาก Web UI จริง): `outputs/web_EE01.png`,
> `outputs/web_ui.png` (EE02), `outputs/web_EE03.png`, `outputs/web_EE04.png`,
> `outputs/web_EE05.png`, `outputs/web_EE06.png`, `outputs/web_EE07.png`,
> `outputs/web_EE08.png`, `outputs/web_EE09.png` — ทุกภาพแสดงทั้ง Transfer × Bias Line
> และ DC Drain Load Line ที่มีจุด Q ตรงกับตาราง EE01–EE09

---

## ตรวจสมการและข้อจำกัดของแบบจำลอง

```
JFET / d-MOSFET:  ID = IDSS·(1 − VGS/VP)²,  IDSS > 0, VP = VGS(off) < 0
                  d-MOSFET ใช้ VGS บวกได้; JFET ต้องมี VP <= VGS <= 0
e-MOSFET:         ID = K·(VGS − VT)² เมื่อ VGS > VT;  VGS <= VT → Cutoff
                  (ไม่ใช้ Shockley กับ e-MOSFET)

Fixed:      VGS = VG            (Source grounded)
Self:       VG ≈ 0,  VGS = −ID·RS
Divider:    VG = VDD·R2/(R1+R2),  VGS = VG − ID·RS
Feedback:   VG ≈ VD = VDD − ID·RD  (Source grounded, IG ≈ 0)

Nodes:      VS = ID·RS,  VD = VDD − ID·RD,  VDS = VD − VS = VDD − ID·(RD+RS)
Saturation: JFET/d-MOSFET  VDS >= VGS − VP
            e-MOSFET       VDS >= VGS − VT
```

สถานะที่ระบบรายงาน:

| Status | ความหมาย |
|---|---|
| `SATURATION` | Q-point ผ่านสมการอุปกรณ์ + สมการไบอัส + เงื่อนไข Saturation (`VDS >= VGS − VP` หรือ `VGS − VT`) — ใช้ได้ |
| `CUTOFF` | `VGS <= VP` (JFET/d-MOSFET) หรือ `VGS <= VT` (e-MOSFET) → `ID = 0`; รายงานโหนดตามวงจร |
| `WARNING` | แก้สมการได้แต่ไม่ผ่านเงื่อนไข: `VDS <= 0`, `VDS < VGS − VP/VT` (ohmic/triode), หรือ JFET `VGS > 0` (model limit) — **ไม่รับรอง** |
| `INPUT_INVALID` | ค่าผิดช่วง/ไม่ใช่ตัวเลข/ขาดค่า เช่น `VP >= 0`, `IDSS <= 0`, `VT <= 0`, `K <= 0`, `RS <= 0` (self/divider), `RD <= 0` (feedback) |
| `NO_PHYSICAL_ROOT` | physical-root guard: รากไม่อยู่ในช่วงโมเดลหรือไม่สอดคล้องสมการทั้งสอง (ไม่เกิดกับ input ที่ผ่าน validation ใน topology เหล่านี้) |

Sensitivity, Cutoff/Warning และการเชื่อมโยง ER-01–ER-06 อยู่ใน
[`docs/lab06_validation.md`](docs/lab06_validation.md)

---

## โครงสร้างโปรเจกต์

```text
jfet-analyzer/
├── README.md
├── requirements.txt
├── src/
│   ├── __init__.py
│   ├── cases.py          # EE01–EE09, field metadata, หน่วย/ช่วง/default
│   ├── fet_solver.py     # solver รวม 3 ตระกูล FET × 4 วิธีไบอัส + region/root checks + graph data
│   ├── server.py         # HTTP server + JSON API (stdlib)
│   ├── validate_lab06.py # ชุดตรวจ Lab 06 (coverage, consistency, sensitivity, limits)
│   ├── jfet_model.py     # (Lab 05) Shockley transfer model
│   ├── self_bias.py      # (Lab 05) self-bias bisection solver
│   └── main.py           # (Lab 05) CLI: transfer / qpoint / validate
├── web/
│   ├── index.html        # หน้า Web UI
│   ├── style.css         # responsive styles
│   └── app.js            # vanilla JS: forms, schematic SVG, charts SVG, API calls
├── docs/
│   ├── lab06_validation.md  # Lab 06: coverage, hand calcs, sensitivity, limits, ER mapping
│   ├── ideas.md             # (Lab 05) brainstorm + AI review
│   ├── design.md            # (Lab 05) requirements, contract, architecture
│   └── validation.md        # (Lab 05) hand calculations + J1–J6
└── outputs/
    ├── web_ui.png (EE02), web_EE01.png, web_EE03.png, web_EE04.png,
    │   web_EE05.png, web_EE06.png, web_EE07.png, web_EE08.png, web_EE09.png
    ├── web_sensitivity_rs.png
    ├── web_cutoff.png, web_warning.png, web_model_limit.png, web_invalid.png
    └── transfer_curve.png, qpoint.png, qpoint_warning.png   # (Lab 05)
```

---

## ส่วนของ Lab 05 ที่ยังคงใช้งานได้

โค้ด Lab 05 (`src/jfet_model.py`, `src/self_bias.py`, `src/main.py`) ยังอยู่ครบ
และไม่ถูกทำให้เสียหาย — ใช้ `matplotlib` สำหรับกราฟ PNG (ถ้าไม่มีจะ fallback เป็น ASCII)

```bash
python -m pip install -r requirements.txt   # matplotlib (เฉพาะ Lab 05 plots)

python -m src.main transfer --idss 8 --vp -4 --plot outputs/transfer_curve.png
python -m src.main qpoint --vdd 15 --rd 2 --rs 1 --idss 8 --vp -4 --plot outputs/qpoint.png
python -m src.main qpoint --vdd 6  --rd 2 --rs 1 --idss 8 --vp -4 --plot outputs/qpoint_warning.png
python -m src.main validate                  # J1–J6: 6/6 cases PASS
```

Lab 05 hand calculations และผลตรวจ J1–J6: [`docs/validation.md`](docs/validation.md)
และ [`docs/design.md`](docs/design.md)

---

## คำถามสรุปการเรียนรู้ (Lab 06)

1. **จุดตัด Transfer Characteristic กับ Bias Line ให้ผลอะไร?**
   ให้ `(VGSQ, IDQ)` ที่สอดคล้องทั้งสมการอุปกรณ์และสมการวงจรพร้อมกัน —
   เป็นเงื่อนไขจำเป็นของ Q-point แต่ยังต้องตรวจ Operating Region
   (`VDS >= VGS − VP/VT`, `VDS > 0`, ขอบเขต `VGS`) ก่อนจึงจะเป็น Q-point ที่ใช้ได้จริง
2. **ทำไม e-MOSFET ต้องคิด VT และ Gate Bias ต่างจาก JFET?**
   e-MOSFET เป็น enhancement: ไม่มีช่องนำกระแสที่ `VGS = 0` ต้องมี `VGS > VT`
   และใช้ Square-law `ID = K(VGS − VT)²`; ถ้า `VGS <= VT` เป็น Cutoff (EE07 `VG = 1 V`)
   ส่วน JFET/d-MOSFET เป็น depletion: นำกระแสที่ `VGS = 0` (`ID = IDSS`) ใช้ Shockley
   และ JFET ห้าม `VGS > 0` (EE01 warning)
3. **การเปลี่ยน RS ส่งผลต่อ Bias Line และ Q อย่างไร?**
   Self-Bias: `VGS = −ID·RS` → `ID = −VGS/RS` มีความชัน `−1/RS`;
   `RS` เพิ่มขึ้นทำให้เส้นแบนลง (และสำหรับ Divider เส้น `VGS = VG − ID·RS` แบนลงด้วย)
   จึงตัด Transfer ที่ `ID` ต่ำลงและ `VGS` ลบมากขึ้น (EE02: `IDQ 2.000→1.509 mA`,
   `VGSQ −2.000→−2.263 V`) ขณะที่ `VDS` เพิ่มขึ้นเพราะแรงดันตกคร่อม `RD` ลดลง
4. **Feedback Bias กับ Self-Bias ต่างกันอย่างไร?**
   Self-Bias ป้อนกลับจาก **Source** (`VS = ID·RS`, `VG = 0` → `VGS = −ID·RS`)
   เหมาะกับ depletion ที่ทำงานช่วง `VGS <= 0`; Drain-to-Gate Feedback ป้อนกลับจาก
   **Drain** (`VG ≈ VD = VDD − ID·RD`, source grounded → `VGS ≈ VD`)
   เหมาะกับ e-MOSFET เพราะทำให้ `VGS = VDS > VT` ได้ (EE09: `VGSQ = VDSQ = 4 V`)
5. **ทำไม Q จากสมการเดียวอาจไม่ใช่ Q ที่ใช้งานได้จริง?**
   เพราะสมการอาจให้คำตอบคณิตศาสตร์ที่อยู่นอกช่วงที่แบบจำลองใช้ได้ เช่น รากที่ `VGS < VP`
   (EE03: `ID = 11.873 mA` ให้ `VGS = −8.873 V`), `VDS <= 0` เมื่อ `VDD` ต่ำ
   (EE02 `VDD = 6 V`: `VDSQ = 0 V`), `VDS < VGS − VP/VT` (ohmic/triode),
   `VGS > 0` บน JFET, หรือ e-MOSFET ที่ `VGS <= VT` — ระบบจึงต้องตรวจ Region/Physical Root
   และรายงาน Cutoff/Warning แทนการประกาศผลว่าถูกต้อง

---

## เอกสารประกอบ

- [`docs/lab06_validation.md`](docs/lab06_validation.md) — Lab 06 coverage EE01–EE09,
  hand calculations (EE02, EE03, EE06, EE08, EE09), graph/sensitivity/model-limit
  evidence, ER-01–ER-06 mapping
- [`docs/design.md`](docs/design.md) — Lab 05 design และ architecture
- [`docs/validation.md`](docs/validation.md) — Lab 05 J1–J6 validation
- [`docs/ideas.md`](docs/ideas.md) — Lab 05 brainstorm + AI review
