# jfet-analyzer

Lab 05 — Individual JFET Project (ENG29 2121)
เครื่องมือ Python ขนาดเล็กสำหรับวิเคราะห์ **N-channel JFET แบบ DC**:

1. **Transfer Characteristic** — `ID` (mA) เทียบ `VGS` (V) ตามสมการ Shockley
2. **Self-Bias Q-point** — แก้สมการไบอัสด้วย bisection แล้วรายงาน
   `IDQ`, `VGSQ`, `VDSQ` พร้อมตรวจ Operating Region

ทุกผลลัพธ์มีหน่วยกำกับ และโปรแกรมจะ **เตือน/ปฏิเสธ** เมื่อคำตอบอยู่นอก
ขอบเขตของแบบจำลอง แทนที่จะคืนตัวเลขที่ดูถูกต้องแต่ใช้ไม่ได้

---

## Scope

- N-channel JFET หนึ่งตัว, โมเดล DC แบบ Shockley (อุดมคติ)
- หน่วยที่ใช้ทั้งโปรแกรม: **mA, kΩ, V** (ดังนั้น `V = I[mA] × R[kΩ]`)
- ไม่รวม: AC analysis, MOSFET, P-channel, SPICE, Web UI/GUI

## Requirements

- Python 3.10 ขึ้นไป (ทดสอบด้วย 3.12.7)
- `matplotlib` สำหรับกราฟ (ถ้าไม่มี โปรแกรมจะ fallback เป็นกราฟ ASCII)

```bash
python -m pip install -r requirements.txt
```

## วิธีรัน

### 1) Transfer Curve + กราฟ

```bash
python -m src.main transfer --idss 8 --vp -4 --plot outputs/transfer_curve.png
```

ตัวอย่างผลลัพธ์:

```text
N-channel JFET transfer curve | IDSS = 8 mA, VP = -4 V
   VGS [V]    ID [mA]  region
    -4.000     0.0000  cutoff
    -3.600     0.0800  saturation
    ...
     0.000     8.0000  saturation
Plot saved to outputs\transfer_curve.png
```

ตัวเลือกเพิ่มเติม: `--points 201` (จำนวนจุด), `--csv outputs/curve.csv`
(บันทึกข้อมูลดิบ)

### 2) Self-Bias Q-point (เคสปกติ)

```bash
python -m src.main qpoint --vdd 15 --rd 2 --rs 1 --idss 8 --vp -4 --plot outputs/qpoint.png
```

```text
N-channel JFET self-bias Q-point (mV, kOhm, V units)
  VDD = 15 V, RD = 2 kOhm, RS = 1 kOhm
  IDSS = 8 mA, VP = -4 V
  IDQ  = 2.0000 mA
  VGSQ = -2.0000 V
  VDSQ = 9.0000 V
  VD   = 11.0000 V, VS = 2.0000 V
  Check VDS >= VGS - VP : 9.0000 >= 2.0000 V [PASS]
  STATUS : SATURATION (saturation)
Plot saved to outputs\qpoint.png
```

กราฟที่ได้แสดงเส้น Transfer, เส้นไบอัส `VGS = −ID·RS` และจุด Q พร้อมค่า
`IDQ/VGSQ/VDSQ` ในกล่องข้อความ (ใช้เป็นหลักฐานว่า Q-point คือจุดตัดจริง)

### 3) เคสที่โมเดลใช้ไม่ได้ (ต้องมี Warning)

```bash
python -m src.main qpoint --vdd 6 --rd 2 --rs 1 --idss 8 --vp -4 --plot outputs/qpoint_warning.png
```

```text
  ...
  VDSQ = 0.0000 V
  Check VDS >= VGS - VP : 0.0000 >= 2.0000 V [FAIL]
  STATUS : WARNING (invalid (VDS <= 0))
  MESSAGE: VDS <= 0 V: the transistor is not biased in saturation.
           Shockley saturation model not applicable.
Plot saved to outputs\qpoint_warning.png
```

Exit code = `2` เมื่อผลไม่ผ่านการตรวจ (ใช้ต่อในสคริปต์/CI ได้)

### 4) รันชุดตรวจ J1–J6

```bash
python -m src.main validate
```

```text
Case   Condition                    Result  Observed
J1     VGS = 0 V                    PASS    ID = 8.0000 mA (expected 8.0000 mA)
J2     VGS = VP = -4 V              PASS    ID = 0.0000 mA, region = cutoff
J3     VGS = -2 V                  PASS    ID = 2.0000 mA (expected 2.0000 mA)
J4     VDD = 15 V, RD = 2k, RS = 1k PASS   IDQ = 2.0000 mA, ...
J5     VDD = 6 V (same RD, RS)      PASS    VDSQ = 0.0000 V, STATUS = WARNING
J6     VP >= 0 and VGS > 0          PASS    VP >= 0: rejected; VGS > 0: rejected

6/6 cases PASS
```

## กราฟผลลัพธ์ (สร้างจากโค้ดจริงใน `outputs/`)

**Transfer Characteristic** — `ID` (mA) เทียบ `VGS` (V) จาก `VP = −4 V` ถึง `0 V`
พร้อมจุด `IDSS = 8 mA` และ `VP = −4 V`

![Transfer characteristic](outputs/transfer_curve.png)

**Self-Bias Q-point (เคส J4: VDD = 15 V)** — จุดตัดของเส้น Transfer กับเส้นไบอัส
`VGS = −ID·RS` ให้ `IDQ = 2 mA`, `VGSQ = −2 V`, `VDSQ = 9 V` (STATUS: SATURATION)

![Self-bias Q-point](outputs/qpoint.png)

**เคส J5 (VDD = 6 V)** — ค่า Q-point ยังคำนวณได้ แต่ `VDSQ = 0 V < VGS − VP = 2 V`
โปรแกรมจึงทำเครื่องหมายเป็น WARNING ไม่ใช่ Q-point ที่เชื่อถือได้

![Self-bias warning case](outputs/qpoint_warning.png)

## โครงสร้างโปรเจกต์

```text
jfet-analyzer/
├── README.md
├── requirements.txt
├── src/
│   ├── __init__.py
│   ├── jfet_model.py    # Shockley transfer current + curve samples
│   ├── self_bias.py     # bisection Q-point + operating-region check
│   └── main.py          # CLI: transfer / qpoint / validate
├── docs/
│   ├── ideas.md         # student brainstorm + AI review
│   ├── design.md        # requirements, contract, architecture
│   └── validation.md    # hand calculations + J1–J6 results
└── outputs/
    ├── transfer_curve.png     # Transfer characteristic
    ├── qpoint.png             # Q-point + self-bias load line
    └── qpoint_warning.png     # เคส VDD = 6 V ที่ต้องเตือน
```

## สมการที่ใช้

```
Transfer (VP <= VGS <= 0):   ID = IDSS · (1 − VGS/VP)²
Cutoff (VGS <= VP):          ID ≈ 0

Self-bias:  VG ≈ 0, VS = ID·RS, VGS = −ID·RS
            VD = VDD − ID·RD, VDS = VDD − ID·(RD + RS)

Physical root:  VP <= VGS <= 0
Saturation:     VDS >= VGS − VP
```

`VP` เป็นค่าลบ (`VP = VGS(off) < 0`) ตามที่ใบงานกำหนด

## โมดูลและหน้าที่

| ไฟล์ | ฟังก์ชัน | รับ | คืน |
|---|---|---|---|
| `src/jfet_model.py` | `JfetParams.validate()` | `IDSS`, `VP` | raise `ModelError` ถ้าผิดช่วง |
| | `transfer_current()` | `VGS`, `JfetParams` | `{vgs_v, id_ma, region, note}` |
| | `transfer_curve()` | `JfetParams`, จำนวนจุด | list ของจุดบนเส้นโค้ง |
| `src/self_bias.py` | `solve_qpoint()` | `BiasParams` | Q-point + `status` + `message` |
| `src/main.py` | `cmd_*()` | CLI arguments | ข้อความ/stdout/ไฟล์ |

## ข้อจำกัดของแบบจำลอง

- เป็นโมเดล DC อุดมคติสำหรับการสอน ไม่ใช่การรับรองอุปกรณ์จริง
- ใช้ Shockley ได้เฉพาะบริเวณ Saturation; ถ้า `VDS < VGS − VP`
  โปรแกรมจะรายงาน Warning และไม่ถือว่าค่านั้นเป็น Q-point ที่เชื่อถือได้
- ไม่รวม Early effect, ความคลาดเคลื่อนของอุปกรณ์, อุณหภูมิ และ AC behavior

## ทบทวนตัวเองก่อนส่ง (Self-check)

1. **ข้อเสนอใดคิดเองก่อนใช้ AI?** — หน่วย mA/kΩ/V, การใช้ `VP` ค่าลบ,
   การแยก `Transfer` กับ `Self-Bias`, และการเลือก bisection แทนสูตรกำลังสอง
   (บันทึกใน `docs/ideas.md` หัวข้อ Before AI และ Decision Log)
2. **ฟังก์ชันใดรับพารามิเตอร์ JFET และคืนอะไร?** — `transfer_current(vgs, JfetParams)`
   คืน `{vgs_v, id_ma, region, note}`; `solve_qpoint(BiasParams)` คืน Q-point
   พร้อม `status`/`message`; `transfer_curve(JfetParams, points)` คืนชุดจุดกราฟ
3. **ทำไมใช้ Shockley ไม่ได้ทุกสภาวะ?** — สมการนี้ใช้เฉพาะบริเวณ
   Saturation ที่ `VP <= VGS <= 0` และ `VDS >= VGS - VP`; ถ้า `VGS <= VP`
   เป็น cutoff, ถ้า `VGS > 0` อยู่นอกโมเดลของ Lab นี้, และถ้า `VDS` ต่ำเกิน
   อุปกรณ์อยู่ใน ohmic ซึ่งสมการไม่อธิบาย (เคส J5)
4. **รู้ได้อย่างไรว่าเป็น Physical Root?** — รากต้องอยู่ใน `VP <= VGS <= 0`
   (J4 มีสองราก 2 mA และ 8 mA; ราก 8 mA ให้ `VGS = -8 V` ซึ่งต่ำกว่า `VP`
   จึงถูกปฏิเสธ) และต้องผ่าน `VDS >= VGS - VP` → ตรวจด้วยมือใน `docs/validation.md`
   และเห็นเป็นจุดตัดบนกราฟ `outputs/qpoint.png`
5. **Acceptance Criteria ตรวจจากหลักฐานใด?** — AC-01…AC-03 จาก `validate`
   และ `docs/validation.md` หัวข้อ 2; AC-04/AC-05 จากตาราง validation
   และกราฟ `qpoint.png`/`qpoint_warning.png`; AC-06 จากข้อความ error
   ที่พิมพ์ออกมาทาง stderr

## เอกสารประกอบ

- [`docs/ideas.md`](docs/ideas.md) — แนวคิดก่อนใช้ AI และผลการ review
- [`docs/design.md`](docs/design.md) — Requirements, Data Contract, Architecture
- [`docs/validation.md`](docs/validation.md) — การคำนวณมือและผลทดสอบ J1–J6
