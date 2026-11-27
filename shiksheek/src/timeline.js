// Single source of truth for timing (seconds), shared by scene.html (picture)
// and scripts/make_audio.py (music + SFX) so they always stay in sync.
// Keep the object body valid JSON.
window.TL = {
  "fps": 30,
  "duration": 30,
  "width": 1080,
  "height": 1920,
  "scenes": {
    "hook":     [0.0, 4.05],
    "pain":     [3.85, 8.75],
    "reveal":   [8.4, 11.75],
    "features": [11.35, 21.75],
    "benefit":  [21.35, 24.45],
    "cta":      [24.05, 30.01]
  },
  "hook":     { "cal": 0.12, "flips": [0.55, 0.85, 1.15], "line1": 0.5, "calOut": 1.85, "wallet": 2.0,
                "open": 2.35, "moth": 2.45, "line2": 2.65, "out": 3.85 },
  "pain":     { "in": 3.85, "title": 4.0, "coins": [4.45, 5.0, 5.55, 6.1, 6.65], "dizzy": 7.1, "line": 7.15, "suck": 8.05 },
  "reveal":   { "wipe": 8.4, "letters": [8.7, 8.82, 8.94, 9.06, 9.18], "latin": 9.35, "tag": 9.65,
                "mascot": 9.95, "wink": 10.6, "out": 11.35 },
  "features": { "in": 11.35, "phone": 11.5, "f": [11.8, 15.05, 18.3], "out": 21.35,
                "f1": { "cap": 0.0, "type": [0.35, 1.05], "send": 1.15, "typing": 1.4, "reply": 1.85 },
                "f2": { "cap": 0.0, "typing": 0.3, "card": 0.75, "donut": 0.95, "legend": [1.5, 1.7, 1.9, 2.1] },
                "f3": { "cap": 0.0, "typing": 0.3, "card": 0.75, "bar": 0.95, "bell": 1.6 } },
  "benefit":  { "in": 21.35, "wallet": 21.5, "rain": [21.6, 22.9], "line1": 21.7, "line2": 22.2, "spark": 22.3, "out": 24.05 },
  "cta":      { "in": 24.05, "head": 24.25, "sub": 24.65, "qr": 25.05, "button": 25.75, "hand": 26.25, "tap": 26.7,
                "added": 26.85, "hint": 27.4, "url": 27.8, "end": 28.8 },
  "voice": [
    { "t": 0.3,   "end": 3.7,   "text": "สิ้นเดือนทีไร... เงินหายไปไหนหมดเนี่ย" },
    { "t": 4.0,   "end": 6.9,   "text": "ชานมบ้าง ค่าส่งบ้าง ช้อปนิดช้อปหน่อย" },
    { "t": 7.1,   "end": 8.3,   "text": "จำไม่ได้เลยอ่ะ" },
    { "t": 8.7,   "end": 11.2,  "text": "ให้ชิกชิกช่วยดูเรื่องเงินให้สิ" },
    { "t": 11.8,  "end": 14.9,  "text": "ใช้อะไรไป แค่พิมพ์บอกในไลน์" },
    { "t": 15.05, "end": 18.1,  "text": "สรุปให้เลยว่าเงินไปไหนบ้าง" },
    { "t": 18.3,  "end": 21.2,  "text": "ใกล้หมดงบเมื่อไหร่ ก็เตือนก่อน" },
    { "t": 21.6,  "end": 23.9,  "text": "สิ้นเดือนนี้ รู้ทุกบาท มีเงินเหลือ" },
    { "t": 24.25, "end": 27.2,  "text": "แอดไลน์ชิกชิกไว้เลย" },
    { "t": 27.4,  "end": 29.6,  "text": "กดปุ่มด้านล่าง หรือสแกน QR ได้เลยนะ" }
  ]
};
