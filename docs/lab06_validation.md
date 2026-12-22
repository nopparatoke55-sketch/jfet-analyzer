# Lab 06 Validation — FET Bias & Q-Point Analyzer

หลักฐานการตรวจผลจริงของส่วนต่อยอด Lab 06 (JFET, d-MOSFET, e-MOSFET × EE01–EE09)
รันบน Windows, Python 3.12.7, matplotlib 3.11.2 เมื่อ 2026-12-22

คำสั่งที่ใช้สร้างหลักฐานทั้งหมด (รันจาก root ของ repository):

```bash
python -m src.validate_lab06
python -m src.server --port 8000
# เปิด http://127.0.0.1:8000/ (หรือ deep-link เช่น /?case=EE09, /?case=EE07&vg=1)
```

ภาพหน้าจอ Web UI ใน `outputs/web_*.png` ถูกถ่ายจากเซิร์ฟเวอร์จริงด้วย
Chrome headless (`--dump-dom` / `--screenshot`) โดยให้หน้าเว็บเรียก `/api/analyze`
ตามค่าที่แสดงใน URL ของแต่ละภาพ

---

## 1. Coverage — EE01–EE09

หน่วย: V, kΩ, mA, K ใน mA/V² — ผลจาก `python -m src.validate_lab06`
(ทุกแถวผ่านการตรวจสมการโหนด สมการไบอัส สมการอุปกรณ์ และตำแหน่ง Q บนกราฟทั้งสองด้วย)

| Case | Device | Bias | ค่าที่ใช้ (reference / เลือกเอง) | IDQ [mA] | VGSQ [V] | VDSQ [V] | VG / VS / VD [V] | VGS−VP หรือ VGS−VT [V] | Status |
|---|---|---|---|---|---|---|---|---:|---|
| EE01 | JFET | Fixed | VDD=15, RD=2, VG=−2, IDSS=8, VP=−4 | 2.0000 | −2.0000 | 11.0000 | −2.000 / 0.000 / 11.000 | 2.0000 | **SATURATION** |
| EE02 | JFET | Self | VDD=15, RD=2, RS=1, IDSS=8, VP=−4 | 2.0000 | −2.0000 | 9.0000 | 0.000 / 2.000 / 11.000 | 2.0000 | **SATURATION** |
| EE03 | JFET | Divider | VDD=15, RD=1, RS=1, R1=400, R2=100, IDSS=8, VP=−4 | 4.1270 | −1.1270 | 6.7460 | 3.000 / 4.127 / 10.873 | 2.8730 | **SATURATION** |
| EE04 | d-MOSFET | Fixed | VDD=15, RD=0.5, VG=+1, IDSS=8, VP=−4 | 12.5000 | 1.0000 | 8.7500 | 1.000 / 0.000 / 8.750 | 5.0000 | **SATURATION** |
| EE05 | d-MOSFET | Self | VDD=15, RD=1, RS=1, IDSS=8, VP=−4 | 2.0000 | −2.0000 | 11.0000 | 0.000 / 2.000 / 13.000 | 2.0000 | **SATURATION** |
| EE06 | d-MOSFET | Divider | VDD=15, RD=0.5, RS=0.2, R1=400, R2=100, IDSS=8, VP=−4 | 11.2660 | 0.7468 | 7.1138 | 3.000 / 2.253 / 9.367 | 4.7468 | **SATURATION** |
| EE07 | e-MOSFET | Fixed | VDD=15, RD=2, VG=4, VT=2, K=1 | 4.0000 | 4.0000 | 7.0000 | 4.000 / 0.000 / 7.000 | 2.0000 | **SATURATION** |
| EE08 | e-MOSFET | Divider | VDD=15, RD=2, RS=0.5, R1=200, R2=100, VT=2, K=0.5 | 2.0000 | 4.0000 | 10.0000 | 5.000 / 1.000 / 11.000 | 2.0000 | **SATURATION** |
| EE09 | e-MOSFET | Drain Feedback | VDD=12, RD=2, VT=2, K=1 | 4.0000 | 4.0000 | 4.0000 | 4.000 / 0.000 / 4.000 | 2.0000 | **SATURATION** |

**การเลือกค่าของ EE01 และ EE05 (กรณีที่ใบงานให้เลือกเอง):**

- **EE01 (JFET Fixed):** เลือก `VG = −2 V` เพราะเป็นค่า `VGS` เดียวกับจุด Q ของ
  EE02 (JFET Self) ทำให้เทียบได้ตรง ๆ ว่า Fixed Bias ที่กำหนด `VGS` คงที่ให้
  `IDQ = 2 mA` เท่ากัน แต่ EE01 ไม่มี `RS` จึงได้ `VDSQ = 11 V` มากกว่า EE02 (`9 V`)
- **EE05 (d-MOSFET Self):** ใช้ `IDSS = 8 mA, VP = −4 V, RS = 1 kΩ` ชุดเดียวกับ
  EE02 แต่ลด `RD` เป็น `1 kΩ` เพื่อให้ได้กระแส/แรงดันเกตเหมือน EE02
  (`IDQ = 2 mA, VGSQ = −2 V`) และเห็นผลของ `RD` ต่อ `VD`/`VDS` อย่างชัดเจน
  (`VD = 13 V, VDS = 11 V`)

**สรุป coverage:** ครบ 9/9 กรณี ครอบคลุม 3 ตระกูลอุปกรณ์ และ 4 วิธีไบอัส
(Fixed, Self, Voltage-Divider, Drain-to-Gate Feedback) — `ALL CHECKS PASSED`

---

## 2. Equation Consistency — ตรวจสมการกับมืออย่างน้อย 3 ตระกูล

สมการที่ใช้ (DC Ideal Model):

```
JFET / d-MOSFET (Shockley):  ID = IDSS·(1 − VGS/VP)²,  IDSS > 0, VP = VGS(off) < 0
e-MOSFET (Square-law):       ID = K·(VGS − VT)²,  เมื่อ VGS > VT;  VGS <= VT → Cutoff

Fixed:     VGS = VG
Self:      VG = 0,  VGS = −ID·RS
Divider:   VG = VDD·R2/(R1+R2),  VGS = VG − ID·RS
Feedback:  VG = VD = VDD − ID·RD  (Source grounded, IG ≈ 0)

Nodes:     VS = ID·RS,  VD = VDD − ID·RD,  VDS = VD − VS = VDD − ID·(RD+RS)
Saturation: JFET/d-MOSFET  VDS >= VGS − VP;  e-MOSFET  VDS >= VGS − VT
```

### สรุป Equation Consistency (เทียบค่าคำนวณมือกับผลโปรแกรม)

| Case | ตระกูล FET | สมการอุปกรณ์ | IDQ มือ = โปรแกรม [mA] | VGSQ มือ = โปรแกรม [V] | VDSQ มือ = โปรแกรม [V] | ผล |
|---|---|---|---:|---:|---:|---|
| EE02 | JFET (Self) | Shockley | 2.0000 = 2.0000 | −2.0000 = −2.0000 | 9.0000 = 9.0000 | PASS |
| EE06 | d-MOSFET (Divider) | Shockley (VGS บวกได้) | 11.2660 = 11.2660 | 0.7468 = 0.7468 | 7.1138 = 7.1138 | PASS |
| EE08 | e-MOSFET (Divider) | Square-law | 2.0000 = 2.0000 | 4.0000 = 4.0000 | 10.0000 = 10.0000 | PASS |
| EE09 | e-MOSFET (Feedback) | Square-law | 4.0000 = 4.0000 | 4.0000 = 4.0000 | 4.0000 = 4.0000 | PASS |

### 2.1 EE02 — JFET Self-Bias (Shockley)

`VDD=15 V, RD=2 kΩ, RS=1 kΩ, IDSS=8 mA, VP=−4 V` → `VG=0`, `VGS=−ID·RS=−ID`

```
ID = 8·(1 − (−ID)/(−4))² = 8·(1 − ID/4)²
   = 8 − 4·ID + 0.5·ID²
⇒ ID² − 10·ID + 16 = 0 ⇒ (ID − 2)(ID − 8) = 0 ⇒ ID = 2 mA หรือ 8 mA
```

| ราก | VGS = −ID·RS | อยู่ในช่วง −4 <= VGS <= 0? | สรุป |
|---|---|---|---|
| 8 mA | −8 V | ไม่ (ต่ำกว่า VP) | ปฏิเสธ (ไม่ใช่ physical root) |
| **2 mA** | **−2 V** | **ใช่** | **เลือก** |

```
VD = 15 − 2×2 = 11 V,  VS = 2×1 = 2 V,  VDS = 11 − 2 = 9 V
Saturation: VDS = 9 V >= VGS − VP = −2 − (−4) = 2 V  → ผ่าน
```

โปรแกรมรายงาน `IDQ = 2.000 mA, VGSQ = −2.000 V, VDSQ = 9.000 V, VG=0, VS=2, VD=11 V`
ตรงกับ式计算มือ → ภาพ `outputs/web_ui.png`

### 2.2 EE03 — JFET Voltage-Divider (Physical Root)

`VDD=15 V, RD=1 kΩ, RS=1 kΩ, R1=400 kΩ, R2=100 kΩ, IDSS=8 mA, VP=−4 V`

```
VG = 15 × 100/(400 + 100) = 3.000 V
VGS = 3 − ID×1 = 3 − ID
ID = 8·(1 − (3 − ID)/(−4))² = 8·((7 − ID)/4)² = 0.5·(7 − ID)²
⇒ ID² − 16·ID + 49 = 0 ⇒ ID = 8 ± √15 = 8 ± 3.8730
⇒ ID = 11.8730 mA หรือ 4.1270 mA
```

| ราก | VGS = 3 − ID | ตรวจ physical root | สรุป |
|---|---|---|---|
| 11.8730 mA | −8.873 V | `VGS < VP = −4 V` (อุปกรณ์จะ cutoff) | ปฏิเสธ |
| **4.1270 mA** | **−1.127 V** | `−4 <= VGS <= 0` | **เลือก** |

```
VS = 4.127×1 = 4.127 V
VD = 15 − 4.127×1 = 10.873 V
VDS = 10.873 − 4.127 = 6.746 V  (หรือ 15 − 4.127×(1+1) = 6.746 V)
VGS − VP = −1.127 − (−4) = 2.873 V;  VDS = 6.746 V >= 2.873 V → ผ่าน
```

ข้อสังเกตตามใบงาน: `VG = 3 V` **ไม่เท่ากับ** `VGSQ = −1.127 V` เพราะมี `RS`
สร้าง `VS = ID·RS`; โปรแกรมแสดงทั้ง `VG` และ `VGSQ` แยกกัน

### 2.3 EE06 — d-MOSFET Voltage-Divider (Shockley, VGS บวกได้)

`VDD=15 V, RD=0.5 kΩ, RS=0.2 kΩ, R1=400 kΩ, R2=100 kΩ, IDSS=8 mA, VP=−4 V`

```
VG = 15 × 100/500 = 3.000 V
VGS = 3 − 0.2·ID
ID = 8·(1 − VGS/(−4))² = 8·(1 + VGS/4)²
⇒ ID = (35 − ID)² / 50
⇒ ID² − 120·ID + 1225 = 0
⇒ ID = 60 ± √2375 = 60 ± 48.7340  ⇒ 108.7340 mA หรือ 11.2660 mA
```

| ราก | VGS = 3 − 0.2·ID | ตรวจ physical root | สรุป |
|---|---|---|---|
| 108.7340 mA | −18.747 V | `VGS < VP = −4 V` | ปฏิเสธ |
| **11.2660 mA** | **+0.7468 V** | `VP < VGS` (d-MOSFET ทำงานที่ VGS บวกได้) | **เลือก** |

```
VS = 11.266×0.2 = 2.253 V
VD = 15 − 11.266×0.5 = 9.367 V
VDS = 9.367 − 2.253 = 7.114 V
VGS − VP = 0.7468 − (−4) = 4.7468 V;  VDS = 7.114 V >= 4.7468 V → ผ่าน
```

ยืนยันว่า d-MOSFET ใช้ Shockley เดียวกับ JFET แต่ยอมให้ `VGS > 0`
(ต่างจาก EE01 ที่ JFET ต้องเตือนเมื่อ `VGS > 0`)

### 2.4 EE08 — e-MOSFET Voltage-Divider (Square-law)

`VDD=15 V, RD=2 kΩ, RS=0.5 kΩ, R1=200 kΩ, R2=100 kΩ, VT=2 V, K=0.5 mA/V²`

```
VG = 15 × 100/(200 + 100) = 5.000 V
VGS = 5 − 0.5·ID   ⇒   ID = (5 − VGS)/0.5 = 10 − 2·VGS
ให้ x = VGS − VT = VGS − 2  ⇒  VGS = x + 2,  ID = 10 − 2(x + 2) = 6 − 2x
Square-law: ID = 0.5·x²
⇒ 0.5·x² = 6 − 2x ⇒ x² + 4x − 12 = 0 ⇒ (x + 6)(x − 2) = 0
⇒ x = 2 (VGS = 4 V) หรือ x = −6 (VGS = −4 V < VT → device ถูก cutoff)
```

เลือก `VGSQ = 4.000 V` (`> VT = 2 V`):

```
IDQ = 0.5 × (4 − 2)² = 0.5 × 4 = 2.000 mA
ตรวจ bias: VGS = 5 − 0.5×2 = 4.000 V ✓
VS = 2×0.5 = 1.000 V,  VD = 15 − 2×2 = 11.000 V,  VDS = 10.000 V
Saturation: VDS = 10 V >= VGS − VT = 4 − 2 = 2 V → ผ่าน
```

### 2.5 EE09 — e-MOSFET Drain-to-Gate Feedback

`VDD=12 V, RD=2 kΩ, VT=2 V, K=1 mA/V²`, Source grounded, Gate ต่อ Drain ผ่าน RG
(`IG ≈ 0` ⇒ `VG ≈ VD` ⇒ `VGS ≈ VD`)

```
VGS = VD = VDD − ID·RD = 12 − 2·ID
ให้ x = VGS − 2  ⇒  ID = (12 − (x + 2))/2 = 5 − 0.5·x
Square-law: ID = 1·x²
⇒ x² = 5 − 0.5·x ⇒ 2·x² + x − 10 = 0 ⇒ (2x + 5)(x − 2) = 0
⇒ x = 2 (VGS = VDS = 4 V) หรือ x = −2.5 (VGS = −0.5 V < VT ไม่นำกระแส)
```

ราก physical: `VG = VD = VGSQ = 4.000 V`, `VS = 0`, `IDQ = (4 − 2)² = 4.000 mA`,
`VDSQ = 12 − 4×2 = 4.000 V`; ตรวจ Saturation: `4 V >= VGS − VT = 2 V` → ผ่าน

### 2.6 e-MOSFET Fixed (EE07) และ d-MOSFET Fixed (EE04)

```
EE07: VGS = VG = 4 V; ID = 1×(4 − 2)² = 4.000 mA
      VD = 15 − 4×2 = 7.000 V; VDS = 7 V >= 4 − 2 = 2 V → SATURATION
EE04: VGS = VG = +1 V (Source grounded); ID = 8×(1 − 1/(−4))² = 8×1.25² = 12.500 mA
      VD = 15 − 12.5×0.5 = 8.750 V; VDS = 8.75 V >= 1 − (−4) = 5 V → SATURATION
```

---

## 3. Graphical Q-point

กราฟสองกราฟของแต่ละเคสถูกสร้างจาก **ผลคำนวณชุดเดียวกัน** กับตารางด้านบน
(ตรวจอัตโนมัติใน `validate_lab06`: `transfer.q == (VGSQ, IDQ)` และ
`load.q == (VDSQ, IDQ)`):

1. **Transfer Characteristic × Bias Line** — แกน `VGS (V)` (แนวนอน) และ `ID (mA)`
   (แนวตั้ง) ใช้สมการอุปกรณ์ตามชนิด FET (Shockley หรือ Square-law) และเส้นไบอัส
   ของวงจรนั้น (เส้นตั้งสำหรับ Fixed, เส้นเฉียงสำหรับ Self/Divider/Feedback)
   จุด Q คือจุดตัด:
   - EE02 (`outputs/web_ui.png`): Shockley ตัด `VGS = −ID·RS` ที่ `(−2 V, 2 mA)`
   - EE06 (`outputs/web_EE06.png`): Shockley (d-MOSFET) ตัด `VGS = 3 − 0.2ID`
     ที่ `(0.747 V, 11.266 mA)` — เห็นชัดว่า VGS บวกได้
   - EE09 (`outputs/web_EE09.png`): Square-law ตัด `VGS = 12 − 2ID`
     ที่ `(4 V, 4 mA)` — Q ตรงกับ `VGSQ = VDSQ = VG = VD = 4 V`
2. **DC Drain Load Line** — แกน `VDS (V)` และ `ID (mA)` เส้น `VDS = VDD − ID·(RD+RS)`
   มีจุดตัดแกนที่ `(VDD, 0)` และ `(0, VDD/(RD+RS))` และมี Q `(VDSQ, IDQ)` อยู่บนเส้น:
   - EE02: เส้นจาก `(0, 5 mA)` ถึง `(15 V, 0)` ผ่าน Q `(9 V, 2 mA)`
   - EE06: เส้นจาก `(0, 21.43 mA)` ถึง `(15 V, 0)` ผ่าน Q `(7.114 V, 11.266 mA)`
   - EE09: เส้นจาก `(0, 6 mA)` ถึง `(12 V, 0)` ผ่าน Q `(4 V, 4 mA)`

ไม่มีการนำ Shockley ไปตัดกับ Drain Load Line บนแกนคนละชนิด (ER-04) — กราฟซ้ายใช้
`VGS–ID` และกราฟขวาใช้ `VDS–ID` แยกกัน โดย Q มาจากคำตอบเดียวกัน

ภาพหลักฐานรายเคส (ครบ EE01–EE09): `outputs/web_EE01.png`,
`outputs/web_ui.png` (EE02), `outputs/web_EE03.png`, `outputs/web_EE04.png`,
`outputs/web_EE05.png`, `outputs/web_EE06.png`, `outputs/web_EE07.png`,
`outputs/web_EE08.png`, `outputs/web_EE09.png`
ภาพกรณีทดสอบพิเศษ: `outputs/web_sensitivity_rs.png` (EE02, `RS = 1.5 kΩ`)

---

## 4. Sensitivity — เปลี่ยนพารามิเตอร์แล้ว Q เปลี่ยนตามสมการ

ผลจาก `python -m src.validate_lab06` (ทุกข้อ PASS) และหลักฐานภาพ
`outputs/web_sensitivity_rs.png` (EE02, `RS = 1.5 kΩ`)

| การเปลี่ยน | Case | ก่อน | หลัง | ทิศทางและเหตุผลทางอิเล็กทรอนิกส์ |
|---|---|---|---|---|
| `RS` 1 → 1.5 kΩ | EE02 | IDQ=2.000 mA, VGSQ=−2.000 V, VDSQ=9.000 V | IDQ=1.509 mA, VGSQ=−2.263 V, VDSQ=9.720 V | เส้นไบอัส `ID = −VGS/RS` มีความชัน `−1/RS` แบนลง (ที่ VGS เดียวกันกระแสที่ RS รองรับลดลง) จึงตัด Shockley ที่ ID ต่ำลงและ VGS ลบมากขึ้น; `VS = ID·RS` เพิ่มขึ้นเป็น 2.263 V และ `VD` เพิ่มขึ้นเพราะ `ID·RD` ลดลง → VDS เพิ่มขึ้น |
| `VDD` 15 → 12 V | EE02 | IDQ=2.000 mA, VDSQ=9.000 V | IDQ=2.000 mA (ไม่เปลี่ยน), VDSQ=6.000 V | ใน Self-Bias สมการ `VGS = −ID·RS` กับ Shockley ไม่มี VDD จึงได้ `IDQ, VGSQ` เดิม; VDD เปลี่ยนเฉพาะเส้นโหลด Drain (จุดตัดแกนเลื่อนเข้า) ทำให้ `VDSQ = VDD − IDQ(RD+RS)` ลดลง 3 V |
| `VG` 4 → 3 V | EE07 | IDQ=4.000 mA, VDSQ=7.000 V | IDQ=1.000 mA, VDSQ=13.000 V | Fixed Bias เส้นไบอัสเป็นเส้นตั้ง `VGS = VG`; ลด VG ทำให้เส้นเลื่อนซ้ายไปตัด Square-law ที่ `K(3−2)² = 1 mA`; กระแสลดลงทำให้แรงดันตกคร่อม RD ลดลง → VD/VDS เพิ่มขึ้น |
| `VT` 2 → 3 V | EE08 | IDQ=2.000 mA, VGSQ=4.000 V, VDSQ=10.000 V | IDQ=1.072 mA, VGSQ=4.464 V, VDSQ=12.321 V | เพิ่ม Threshold ทำให้กราฟ Square-law เลื่อนขวา (ต้องใช้ VGS สูงขึ้นจึงจะนำกระแสเท่าเดิม) จุดตัดกับเส้นไบอัส Divider เลื่อนไปทาง VGS สูง/ID ต่ำ; ตรวจ `0.5×(4.464−3)² = 1.072 mA` |
| `R2` 100 → 200 kΩ | EE03 | VG=3.000 V, IDQ=4.127 mA, VGSQ=−1.127 V, VDSQ=6.746 V | VG=5.000 V, IDQ=5.641 mA, VGSQ=−0.641 V, VDSQ=3.718 V | เพิ่ม R2 ทำให้ `VG = VDD·R2/(R1+R2)` สูงขึ้น 2 V → เส้นไบอัส `VGS = VG − ID·RS` เลื่อนขวาขึ้น → ตัด Shockley ที่ ID สูงขึ้นและ VGS ลบน้อยลง; VDS ลดลงเพราะกระแสเพิ่ม (ยังผ่าน Saturation: 3.718 V >= 3.359 V) |

---

## 5. Model Limits — Cutoff / Warning / Input Invalid

| กรณีทดสอบ | ผลจากโปรแกรม | คำอธิบายทางวิศวกรรม |
|---|---|---|
| EE07 ลด `VG` 4 → 1 V (`VG < VT = 2 V`) | `CUTOFF`: IDQ=0 mA, VGSQ=1 V, VDSQ=15 V, VG=1, VS=0, VD=15 | ไม่มีช่องนำกระแส (enhancement ต้องมี `VGS > VT`); กระแสเป็นศูนย์จึงไม่มีแรงดันตกคร่อม RD → `VD = VDD = 15 V` และ `VDS = 15 V`; โปรแกรมไม่ใช้ Shockley กับ e-MOSFET และไม่รายงานเป็น Saturation Q-point |
| EE02 ลด `VDD` 15 → 6 V | `WARNING` (`invalid (VDS <= 0)`): IDQ=2.000 mA, VGSQ=−2.000 V, VDSQ=0.000 V | สมการ Shockley + Self-Bias ยังแก้ได้ `ID=2 mA` แต่ `VDSQ = 0 V < VGS−VP = 2 V` แสดงว่าจุดนั้นไม่สามารถอยู่ใน Saturation ได้จริง (อยู่ที่ขอบ ohmic/triode) โมเดล Shockley saturation จึงไม่เพียงพอ — ต้องเตือน ไม่ประกาศ MODEL_VALID |
| EE01 ตั้ง `VG = +1 V` (JFET) | `WARNING` (`model_limit (VGS > 0)`): VGSQ=1 V, IDQ=12.5 mA, VDSQ=−10 V | N-channel JFET ใช้ได้ในช่วง `VP <= VGS <= 0`; `VGS > 0` ทำให้ Gate–Channel diode forward bias ผิดโมเดล Lab 06 จึงไม่รับรองผล (contrast: EE04 d-MOSFET ที่ VGS=+1 V ผ่าน เพราะ d-MOSFET ทำงาน VGS บวกได้) |
| EE04 ลด `VDD` 15 → 3 V | `WARNING` (`invalid (VDS <= 0)`): VGSQ=1 V, IDQ=12.5 mA, VDSQ=−3.25 V | ที่ VDD ต่ำเกินไป กระแส 12.5 mA ที่สมการ Shockley กำหนดทำให้ RD ตกคร่อม 6.25 V มากกว่า VDD → VDS ติดลบ ซึ่งเป็นไปไม่ได้ทางกายภาพ → เตือน |
| EE01 ตั้ง `VP = +2 V` (ค่าผิดช่วง) | `INPUT_INVALID`: `VP = VGS(off) must be < 0 V for N-channel JFET / d-MOSFET.` | ค่า `VP >= 0` ขัดกับนิยาม `VP = VGS(off) < 0` ของ N-channel JFET/d-MOSFET; UI ล้างค่า Q-point/กราฟเดิมและแสดง error ทันที ไม่แสดงผลค้างจาก input ก่อนหน้า (`outputs/web_invalid.png`) |

**No physical root:** สำหรับ topology ที่ตรวจสอบได้ (input ผ่าน validation) สมการ
อุปกรณ์เป็นฟังก์ชันเพิ่มตาม `VGS` เหนือ Threshold ส่วนสมการไบอัสเป็นฟังก์ชันลดตาม
`VGS` (`VGS = V0 − ID·R_eff`) จึงมีรากเดียวในช่วง `(threshold, V0]` เมื่อ `V0 > threshold`
และโปรแกรมแก้ด้วย bisection บนช่วงนี้โดยตรง ไม่ได้เลือกรากจากสูตรกำลังสองที่อาจอยู่นอกช่วง
ฟิสิกส์ (ดูตัวอย่างการปฏิเสธรากใน EE03, EE06, EE08, EE09 ด้านบน) หาก `V0 <= threshold`
จะรายงาน `CUTOFF` แทน และโค้ดยังมี physical-root guard ที่คืน `NO_PHYSICAL_ROOT`
หากรากที่แก้ได้ไม่อยู่ในช่วงหรือไม่สอดคล้องสมการทั้งสอง

ภาพหลักฐาน: `outputs/web_cutoff.png` (EE07 VG=1), `outputs/web_warning.png`
(EE02 VDD=6), `outputs/web_model_limit.png` (EE01 VG=+1), `outputs/web_invalid.png`
(EE01 VP=+2)

---

## 6. การเชื่อมโยงกับ ER-01 ถึง ER-06

| ข้อกำหนด | หลักฐานในระบบ |
|---|---|
| ER-01 ผลผูกกับ Input ปัจจุบัน | UI ส่งค่าปัจจุบันทุกครั้งที่แก้ช่อง input ไป `/api/analyze` (debounce 140 ms + sequence กันคำตอบเก่าทับ); ไม่มีค่า Q-point ตายตัวในฝั่ง client; ภาพ `web_sensitivity_rs.png` แสดงการเปลี่ยน Q/กราฟเมื่อแก้ RS |
| ER-02 ไม่รับรองผลนอกโมเดล | Status แยก `SATURATION`, `CUTOFF`, `WARNING`, `INPUT_INVALID`, `NO_PHYSICAL_ROOT`; ทุกเคสตรวจ Operating Region และ model limit ก่อนรายงาน; UI ล้างผลเดิมเมื่อ input ผิด |
| ER-03 หน่วยและผลชุดเดียวกัน | ทุกช่องมีหน่วย V, kΩ, mA, mA/V²; Node `VG/VS/VD`, `IDQ/VGSQ/VDSQ`, สมการแทนค่า และกราฟทั้งสองสร้างจากผล `solve_case` ชุดเดียวกัน; `validate_lab06` ตรวจ Q บนกราฟตรงกับค่าตาราง |
| ER-04 กราฟ Q-point ถูกต้อง | Transfer × Bias บนแกน `VGS–ID` และ Drain Load Line บนแกน `VDS–ID` แยกกัน; Q มาจากผลคำนวณจริง; แสดงข้อความ Region/Model limit |
| ER-05 Web UI ใช้งานได้จริง | เลือก EE01–EE09 (จัดกลุ่มตามชนิด FET: JFET / d-MOSFET / e-MOSFET), ปรับพารามิเตอร์, ดู Schematic ตามชนิด/ไบอัส, อ่าน Q-point/Node/สมการ, เห็นกราฟและสถานะอัปเดตสด |
| ER-06 เหตุผลทางวิศวกรรม | เอกสารนี้แสดงการคำนวณมือ การเลือกรากทางฟิสิกส์ ทิศทาง sensitivity และเหตุผลของ Warning/Cutoff ทุกกรณี ไม่ได้สรุปเพียง PASS |

---

## 7. หลักฐานไฟล์

| ไฟล์ | คำอธิบาย |
|---|---|
| `src/cases.py` | นิยาม EE01–EE09, พารามิเตอร์ตั้งต้น, หน่วย/ช่วงของ input |
| `src/fet_solver.py` | ตัวแก้ Q-point รวม 3 ตระกูล FET × 4 วิธีไบอัส, ตรวจ Region, สร้างข้อมูลกราฟ |
| `src/server.py` | HTTP server (Python stdlib) + JSON API `/api/cases`, `/api/analyze`, `/api/health` |
| `web/index.html`, `web/style.css`, `web/app.js` | Web UI (vanilla HTML/CSS/JS + inline SVG graphs/schematic) |
| `src/validate_lab06.py` | ชุดตรวจ coverage, equation/graph consistency, sensitivity, model limits |
| `outputs/web_ui.png` | Web UI EE02 (JFET Self-Bias) พร้อม Q-point และกราฟทั้งสอง |
| `outputs/web_EE01.png` | Web UI EE01 (JFET Fixed Bias) |
| `outputs/web_EE03.png` | Web UI EE03 (JFET Voltage-Divider, physical root) |
| `outputs/web_EE04.png` | Web UI EE04 (d-MOSFET Fixed, VGS=+1 V) |
| `outputs/web_EE05.png` | Web UI EE05 (d-MOSFET Self-Bias) |
| `outputs/web_EE06.png` | Web UI EE06 (d-MOSFET Divider) |
| `outputs/web_EE07.png` | Web UI EE07 (e-MOSFET Fixed) |
| `outputs/web_EE08.png` | Web UI EE08 (e-MOSFET Divider) |
| `outputs/web_EE09.png` | Web UI EE09 (e-MOSFET Drain Feedback) |
| `outputs/web_sensitivity_rs.png` | Web UI EE02 เมื่อเปลี่ยน RS = 1.5 kΩ |
| `outputs/web_cutoff.png` | Web UI EE07 เมื่อ VG = 1 V (< VT) → CUTOFF |
| `outputs/web_warning.png` | Web UI EE02 เมื่อ VDD = 6 V → WARNING (VDS <= 0) |
| `outputs/web_model_limit.png` | Web UI EE01 เมื่อ VG = +1 V → WARNING (JFET VGS > 0) |
| `outputs/web_invalid.png` | Web UI EE01 เมื่อ VP = +2 V → INPUT_INVALID (ไม่ค้างผลเดิม) |
