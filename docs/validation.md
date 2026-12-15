# Validation — JFET Analyzer (Lab 05)

หลักฐานการตรวจผลจริง: รัน `python -m src.main validate` เมื่อ
2026-12-15 บน Windows, Python 3.12.7, matplotlib 3.11.2

คำสั่งที่ใช้สร้างหลักฐานทั้งหมด:

```bash
python -m src.main validate
python -m src.main transfer --idss 8 --vp -4 --plot outputs/transfer_curve.png
python -m src.main qpoint --vdd 15 --rd 2 --rs 1 --idss 8 --vp -4
python -m src.main qpoint --vdd 6  --rd 2 --rs 1 --idss 8 --vp -4
```

---

## 1. ตารางผลตรวจ (Input → Expected → Observed → Result)

ค่าอ้างอิง Transfer ใช้ `IDSS = 8 mA`, `VP = −4 V` ทุกเคส

| Case | อินพุตหรือเงื่อนไข | Expected | Observed (จากโปรแกรม) | Result |
|---|---|---|---|---|
| J1 | `VGS = 0 V` | `ID = 8.0000 mA` | `ID = 8.0000 mA` | **PASS** |
| J2 | `VGS = VP = −4 V` | `ID ≈ 0 mA`, cutoff | `ID = 0.0000 mA`, region = `cutoff` | **PASS** |
| J3 | `VGS = −2 V` | `ID = 2.0000 mA` | `ID = 2.0000 mA` | **PASS** |
| J4 | `VDD = 15 V, RD = 2 kΩ, RS = 1 kΩ, IDSS = 8 mA, VP = −4 V` | `IDQ = 2.0000 mA, VGSQ = −2.0000 V, VDSQ = 9.0000 V`, `SATURATION` | `IDQ = 2.0000 mA, VGSQ = −2.0000 V, VDSQ = 9.0000 V`, `SATURATION` | **PASS** |
| J5 | เปลี่ยนเฉพาะ `VDD = 6 V` | ต้องมี `WARNING` ไม่ใช่ Q-point ที่เชื่อถือได้ | `VDSQ = 0.0000 V`, `STATUS = WARNING (invalid (VDS <= 0))` | **PASS** |
| J6 | `VP = +2 V` (>= 0) และ `VGS = +1 V` (> 0) | ปฏิเสธทั้งสองกรณีพร้อมข้อความ | `VP >= 0: rejected`, `VGS > 0: rejected` | **PASS** |

ผลสรุปจากคำสั่ง `validate`: **6/6 cases PASS**

---

## 2. การคำนวณอ้างอิงด้วยมือ (Transfer)

### Case J3: `VGS = −2 V`, `IDSS = 8 mA`, `VP = −4 V`

```
ID = IDSS × (1 − VGS/VP)²
   = 8 mA × (1 − (−2)/(−4))²
   = 8 mA × (1 − 0.5)²
   = 8 mA × 0.25
   = 2.000 mA
```

โปรแกรมรายงาน `ID = 2.0000 mA` → ตรงกับ式计算มือ

### Case J1 / J2 (จุดปลายของเส้นโค้ง)

```
J1: VGS = 0      → ID = 8 × (1 − 0)²     = 8.000 mA  (= IDSS)
J2: VGS = −4 V   → VGS <= VP → cutoff    → ID = 0 mA
```

---

## 3. การคำนวณอ้างอิงด้วยมือ (Self-Bias)

### Case J4: `VDD = 15 V, RD = 2 kΩ, RS = 1 kΩ, IDSS = 8 mA, VP = −4 V`

Gate ต่อกราวด์ → `VG = 0`, `VGS = −ID·RS = −ID` (หน่วย mA·kΩ = V)

นำไปแทนใน Shockley:

```
ID = 8 × (1 − VGS/(−4))²
   = 8 × (1 − ID/4)²
   = 8 × (1 − ID/2 + ID²/16)
   = 8 − 4·ID + 0.5·ID²

⇒ 0.5·ID² − 5·ID + 8 = 0
⇒ ID² − 10·ID + 16 = 0
⇒ (ID − 2)(ID − 8) = 0
⇒ ID = 2 mA หรือ ID = 8 mA
```

**การเลือกราก (Physical Root):**

| ราก | `VGS = −ID·RS` | อยู่ในช่วง `−4 <= VGS <= 0`? | สรุป |
|---|---|---|---|
| `ID = 8 mA` | `VGS = −8 V` | ไม่ (ต่ำกว่า VP) | **ปฏิเสธ** |
| `ID = 2 mA` | `VGS = −2 V` | ใช่ | **เลือก** |

```
IDQ  = 2 mA
VGSQ = −2 V
VD   = VDD − IDQ·RD = 15 − 2×2 = 11 V
VS   = IDQ·RS       = 2×1     = 2 V
VDSQ = VD − VS      = 11 − 2  = 9 V   (หรือ 15 − 2×(2+1) = 9 V)

ตรวจ Saturation: VDS >= VGS − VP
                 9 V  >= −2 − (−4) = 2 V  → ผ่าน
```

ผลจากโปรแกรม: `IDQ = 2.0000 mA, VGSQ = −2.0000 V, VDSQ = 9.0000 V,
VD = 11.0000 V, VS = 2.0000 V, STATUS = SATURATION` → ตรงกัน

### Case J5: เปลี่ยนเฉพาะ `VDD = 6 V`

เส้นไบอัสและ Transfer ไม่เปลี่ยน (ไม่ขึ้นกับ `VDD`) จึงยังได้ `IDQ = 2 mA`,
`VGSQ = −2 V` แต่

```
VDSQ = 6 − 2×(2 + 1) = 0 V
ตรวจ Saturation: 0 V >= 2 V  → ไม่ผ่าน
```

โปรแกรมต้อง **ไม่** รายงานว่าเป็น Q-point ที่ใช้ได้ → แสดง
`WARNING (invalid (VDS <= 0))` พร้อมข้อความว่า Shockley saturation model
ใช้ไม่ได้ในสภาวะนี้ ซึ่งเป็นพฤติกรรมที่ต้องการ (JFET อยู่บริเวณขอบ ohmic)

---

## 4. ข้อสังเกตและข้อจำกัด

- โปรแกรมแก้สมการด้วย **bisection** บนช่วง `[0, min(IDSS, |VP|/RS)]`
  โดยไม่พึ่งการเลือกรากจากสูตรกำลังสอง ทำให้ได้รากที่อยู่ในช่วงฟิสิกส์เสมอ
  (ตรวจยืนยันด้วยมือในหัวข้อ 3 แล้ว)
- การตรวจ Saturation ใช้ `VDS >= VGS − VP` ตามสมการในใบงาน; ค่าที่ได้จาก
  โมเดล DC อุดมคตินี้ไม่รวมผลของ Early effect หรือความต้านทานจริง
- J5 เป็นเคสที่ตัวเลข Q-point ยังคำนวณได้ แต่ **เงื่อนไขโมเดลไม่ผ่าน**
  จึงต้องรายงาน Warning — ห้ามใช้ตัวเลขนั้นเป็นคำตอบสุดท้าย
- หากติดตั้ง `matplotlib` ไม่ได้ คำสั่ง `transfer --plot` จะพิมพ์กราฟ ASCII
  แทนและยังคงมีหลักฐานการรัน (แต่กราฟใน `outputs/` สร้างจาก matplotlib)

---

## 5. หลักฐานไฟล์

| ไฟล์ | มาจากคำสั่ง |
|---|---|
| `outputs/transfer_curve.png` | `python -m src.main transfer --idss 8 --vp -4 --plot outputs/transfer_curve.png` |
| `outputs/qpoint.png` | `python -m src.main qpoint --vdd 15 --rd 2 --rs 1 --idss 8 --vp -4 --plot outputs/qpoint.png` |
| `outputs/qpoint_warning.png` | `python -m src.main qpoint --vdd 6 --rd 2 --rs 1 --idss 8 --vp -4 --plot outputs/qpoint_warning.png` |
| ตาราง J1–J6 | `python -m src.main validate` |

กราฟ Q-point ทั้งสองภาพแสดงเส้น Transfer, เส้นไบอัส `VGS = −ID·RS` และจุด Q
พร้อมกล่อง `IDQ/VGSQ/VDSQ/VGS−VP/STATUS` — ใช้ยืนยันว่าคำตอบ J4 คือจุดตัดจริง
และเคส J5 ถูกทำเครื่องหมายเป็น WARNING ไม่ใช่ Q-point ที่เชื่อถือได้
