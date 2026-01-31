# Web UI - Image Upload & Testing Guide

## Overview

A beautiful web interface to upload and test fraud detection with your own images.

**Features:**
- ✅ Step-by-step upload flow
- ✅ 6 angles per product (delivery & return)
- ✅ Image preview
- ✅ Instant fraud detection
- ✅ Detailed results visualization
- ✅ Mobile-friendly design

---

## Installation

### Step 1: Install Flask
```bash
pip install flask flask-cors
```

### Step 2: Verify Files
Check you have:
- `web_ui.py` (main Flask app)
- `templates/index.html` (web interface)

---

## Running the Web UI

### Option 1: Simple Start
```bash
cd "c:\Users\Hp\OneDrive\Desktop\dataset main\fraud_detection_pipeline"
python web_ui.py
```

### Expected Output:
```
Starting Web UI on http://localhost:5001
```

### Option 2: With Gunicorn (Production)
```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5001 web_ui:app
```

---

## Accessing the Web UI

### In Browser:
1. Open your browser
2. Go to: **http://localhost:5001**
3. You should see the upload interface

---

## Using the Web UI

### Step 1: Enter Product Info
- **Product ID**: Give your test a name (e.g., "ORD-12345")
- **Product Name**: Optional description (e.g., "Blue Shirt")
- Click **"Next"**

### Step 2: Upload Delivery Images
Upload 6 images of the original product:
- **Top**: Camera above looking down
- **Bottom**: Flip and photograph from above
- **Front**: Face of product
- **Back**: Back of product
- **Left**: Left side
- **Right**: Right side

Click on each box or drag & drop image.

**Requirements:**
- File size: Max 10MB
- Formats: JPG, PNG, GIF, BMP
- All 6 angles required

Click **"Next"** when all 6 uploaded.

### Step 3: Upload Return Images
Upload 6 images of the returned product:
- **Same angles** as delivery
- **Same lighting** and perspective
- All 6 angles required

Click **"Analyze"** to test.

### Step 4: View Results
Instant results show:
- ✅ **Fraud Status**: GENUINE / SUSPICIOUS / FRAUDULENT
- ✅ **Similarity Score**: 0-1 (higher = more similar)
- ✅ **Confidence**: How sure the model is
- ✅ **Angle Breakdown**: Score for each angle
- ✅ **Verdict**: Accept or reject recommendation

---

## Understanding Results

### Status Meanings

| Status | Similarity | Meaning | Action |
|--------|-----------|---------|--------|
| ✅ GENUINE | > 0.55 | Same product | Accept return |
| ⚠️ SUSPICIOUS | 0.50-0.55 | Possible fraud | Manual review |
| ❌ FRAUDULENT | < 0.50 | Different product | Reject return |

### Similarity Score

```
0.9-1.0  ████████ Identical (same product)
0.8-0.9  ███████░ Very similar
0.7-0.8  ██████░░ Similar
0.6-0.7  █████░░░ Somewhat similar
0.5-0.6  ████░░░░ Low similarity (borderline)
0.3-0.5  ░░░░░░░░ Very low (fraud)
```

---

## Example Scenarios

### Example 1: Same Product (No Fraud)
```
Delivery images: Original brand new product
Return images: Same product, same angles

Result: GENUINE (0.85)
Action: Accept return
```

### Example 2: Same Product with Wear
```
Delivery images: Original product
Return images: Same product with wear/dust

Result: SUSPICIOUS (0.62)
Action: Manual review (wear detected)
```

### Example 3: Product Swap (Fraud)
```
Delivery images: Product A
Return images: Product B (different)

Result: FRAUDULENT (0.28)
Action: Reject return
```

---

## Image Quality Tips

### ✅ Good Images
- Clear, sharp
- Good lighting (no dark shadows)
- Plain white/neutral background
- Entire product visible
- Consistent distance from camera
- Same angle in delivery and return

### ❌ Bad Images
- Blurry
- Dark or shadowed
- Cluttered background
- Partial product hidden
- Inconsistent distance
- Different angles

---

## Troubleshooting

### Web UI Won't Start

**Error: Address already in use**
```
Solution: Use different port
python web_ui.py --port 5002
```

**Error: Module not found**
```
Solution: Install Flask
pip install flask flask-cors
```

### Upload Issues

**File too large**
- Max file size: 10MB
- Compress image if needed

**Invalid file type**
- Supported: JPG, PNG, GIF, BMP
- Convert if using other format

**Upload fails**
- Check internet connection
- Try different image
- Check file permissions

### Analysis Issues

**"Inference engine not ready"**
- Make sure DINOv2 model downloaded
- Run: `python test_setup.py`
- Model downloads automatically on first run

**"Missing images"**
- Ensure all 6 angles uploaded
- Verify file names have angle in them

---

## Features Explained

### Step Progress
- Colored steps show progress
- Green = completed
- Blue = current
- Hover to jump to step

### Image Preview
- Thumbnail shown when uploaded
- Click box to replace image
- All 6 angles required to proceed

### Real-time Validation
- File type checked
- File size checked
- Image validity checked
- Feedback on each upload

### Results Display
- Color-coded status (green/orange/red)
- Similarity visualization
- Angle-by-angle breakdown
- Confidence percentage

---

## API Endpoints

If integrating with other systems:

### Health Check
```bash
curl http://localhost:5001/health
```

### Upload Images
```bash
curl -X POST http://localhost:5001/api/upload \
  -F "type=delivery" \
  -F "session_id=123" \
  -F "files[]=@image1.jpg"
```

### Run Analysis
```bash
curl -X POST http://localhost:5001/api/test \
  -H "Content-Type: application/json" \
  -d '{"product_id": "test", "session_id": "123"}'
```

---

## Performance

- **Upload**: 1-5 seconds per image
- **Analysis**: 5-10 seconds per product
- **Result Display**: Instant
- **File Cleanup**: Automatic after analysis

---

## Browser Compatibility

✅ Chrome/Chromium  
✅ Firefox  
✅ Safari  
✅ Edge  
✅ Mobile browsers  

---

## Security Notes

- Files stored in temp directory
- Automatically cleaned up after analysis
- Max 10MB file size limit
- Only image files accepted
- No persistent storage

---

## Tips for Best Results

1. **Consistent Photography**
   - Same camera/phone for both sets
   - Same distance from product
   - Same lighting conditions

2. **Angle Coverage**
   - All 6 angles required
   - Each angle different perspective
   - No duplicate angles

3. **Image Quality**
   - Sharp, clear photos
   - Good lighting
   - Plain background
   - Full product visible

4. **Immediate Testing**
   - Test with same product first
   - Verify high similarity (0.8+)
   - Then test with different products
   - Verify low similarity (0.2-0.4)

---

## Common Workflows

### Test 1: Verify System Works
1. Upload images of product A (delivery)
2. Upload SAME images of product A (return)
3. Expected: GENUINE (> 0.8)
4. If not: check image quality

### Test 2: Real Fraud Detection
1. Upload images of product A (delivery)
2. Upload images of product B (return)
3. Expected: FRAUDULENT (< 0.5)
4. Confirms fraud detection working

### Test 3: Wear Detection
1. Upload new product photos (delivery)
2. Upload worn product photos (return)
3. Expected: SUSPICIOUS (0.5-0.7)
4. Detects normal wear appropriately

---

## Support

### If Something Goes Wrong

1. **Check logs**
   - Terminal shows detailed messages
   - Save error message

2. **Try basic test**
   - Run: `python test_setup.py`
   - Verify system working

3. **Restart web UI**
   - Stop: Ctrl+C
   - Start: `python web_ui.py`

4. **Check file permissions**
   - Ensure write access to temp folder
   - Check disk space

---

## Next Steps

1. **Test with sample images**
   - Use images from existing products
   - Verify results make sense

2. **Integrate with system**
   - API endpoints available
   - Can embed in other apps
   - REST API compatible

3. **Customize**
   - Modify HTML for branding
   - Adjust thresholds in config
   - Add custom fields

4. **Deploy**
   - See DEPLOYMENT.md
   - Docker support available
   - Kubernetes ready

---

**You're ready to test fraud detection visually! Enjoy.** 🚀
