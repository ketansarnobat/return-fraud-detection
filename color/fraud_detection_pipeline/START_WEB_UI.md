# Quick Start - Web UI

## 30-Second Setup

### Step 1: Install Flask (if not done)
```bash
pip install flask flask-cors
```

### Step 2: Start Web UI
```bash
python web_ui.py
```

### Step 3: Open Browser
Go to: **http://localhost:5001**

**Done!** Web UI is ready.

---

## Using the Web UI

1. **Enter Product ID** → Click Next
2. **Upload 6 delivery images** (top, bottom, front, back, left, right) → Click Next
3. **Upload 6 return images** (same angles) → Click Analyze
4. **Get Results** in seconds!

---

## Image Requirements

- **6 per product** (delivery + return)
- **Angles**: top, bottom, front, back, left, right
- **Format**: JPG, PNG, GIF, BMP
- **Size**: Max 10MB per image
- **Quality**: Clear, well-lit, whole product visible

---

## Results Explained

| Result | Meaning |
|--------|---------|
| ✅ GENUINE | Same product - Accept return |
| ⚠️ SUSPICIOUS | Minor differences - Manual review |
| ❌ FRAUDULENT | Different product - Reject return |

---

## Troubleshooting

**Port already in use?**
```bash
python web_ui.py
# Then use: http://localhost:5002
```

**Module not found?**
```bash
pip install flask flask-cors
```

**Model download slow?**
- First run downloads DINOv2 model (~2GB)
- Takes 2-5 minutes
- Automatic, just wait

---

## That's It!

Enjoy testing fraud detection visually! 🎉

See **WEB_UI_GUIDE.md** for detailed guide.
