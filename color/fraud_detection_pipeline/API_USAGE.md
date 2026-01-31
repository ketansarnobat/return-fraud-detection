# REST API Usage Guide

The fraud detection pipeline is running as a REST API on **http://localhost:5000**

## Starting the API

The API is already running! You should see output like:
```
Running on http://127.0.0.1:5000
Running on http://10.150.142.205:5000
```

## API Endpoints

### 1. Health Check
Check if the API is running.

**Endpoint**: `GET /health`

**Example**:
```bash
curl http://localhost:5000/health
```

**Response**:
```json
{
  "status": "healthy",
  "timestamp": "2026-01-28T19:15:20",
  "model": "dinov2_vitb14"
}
```

---

### 2. Model Information
Get details about the fraud detection model.

**Endpoint**: `GET /api/v1/model-info`

**Example**:
```bash
curl http://localhost:5000/api/v1/model-info
```

**Response**:
```json
{
  "success": true,
  "model_name": "dinov2_vitb14",
  "feature_dim": 768,
  "fraud_threshold": 0.7,
  "warning_threshold": 0.75,
  "device": "cpu",
  "angles": ["top", "bottom", "left", "right", "front", "back"],
  "similarity_metric": "cosine",
  "aggregation_method": "mean"
}
```

---

### 3. Check Single Product
Detect fraud for a single product.

**Endpoint**: `POST /api/v1/check-fraud`

**Request Body**:
```json
{
  "product_id": "order_12345",
  "delivery_images": {
    "top": "/path/to/delivery/top.png",
    "bottom": "/path/to/delivery/bottom.png",
    "front": "/path/to/delivery/front.png",
    "back": "/path/to/delivery/back.png",
    "left": "/path/to/delivery/left.png",
    "right": "/path/to/delivery/right.png"
  },
  "return_images": {
    "top": "/path/to/return/top.png",
    "bottom": "/path/to/return/bottom.png",
    "front": "/path/to/return/front.png",
    "back": "/path/to/return/back.png",
    "left": "/path/to/return/left.png",
    "right": "/path/to/return/right.png"
  }
}
```

**Response**:
```json
{
  "success": true,
  "product_id": "order_12345",
  "fraud_status": "genuine",
  "overall_similarity": 0.8234,
  "angle_similarities": {
    "top": 0.8123,
    "bottom": 0.8456,
    "front": 0.8234,
    "back": 0.8345,
    "left": 0.8123,
    "right": 0.8234
  },
  "confidence": 0.87,
  "flagged_angles": [],
  "timestamp": "2026-01-28T19:15:25"
}
```

---

### 4. Batch Product Check
Check multiple products at once.

**Endpoint**: `POST /api/v1/check-fraud-batch`

**Request Body**:
```json
{
  "products": {
    "order_12345": {
      "delivery_images": {...},
      "return_images": {...}
    },
    "order_12346": {
      "delivery_images": {...},
      "return_images": {...}
    }
  }
}
```

**Response**:
```json
{
  "success": true,
  "batch_size": 2,
  "timestamp": "2026-01-28T19:15:30",
  "summary": {
    "total_products": 2,
    "genuine": 1,
    "suspicious": 0,
    "fraudulent": 1,
    "avg_similarity": 0.7234,
    "min_similarity": 0.6234,
    "max_similarity": 0.8234
  },
  "results": [...]
}
```

---

### 5. Get Saved Result
Retrieve a previously saved result.

**Endpoint**: `GET /api/v1/results/<product_id>`

**Example**:
```bash
curl http://localhost:5000/api/v1/results/order_12345
```

**Response**:
```json
{
  "success": true,
  "product_id": "order_12345",
  "fraud_status": "genuine",
  "overall_similarity": 0.8234,
  ...
}
```

---

## Testing with Python

### Install requests library
```bash
pip install requests
```

### Test the API
```bash
python test_api.py
```

### Manual test in Python
```python
import requests
import json

# Health check
response = requests.get('http://localhost:5000/health')
print(response.json())

# Check fraud
result = requests.post(
    'http://localhost:5000/api/v1/check-fraud',
    json={
        "product_id": "test_123",
        "delivery_images": {...},
        "return_images": {...}
    }
)
print(result.json())
```

---

## Testing with cURL

### Health Check
```bash
curl http://localhost:5000/health
```

### Model Info
```bash
curl http://localhost:5000/api/v1/model-info
```

### Single Product (formatted for readability)
```bash
curl -X POST http://localhost:5000/api/v1/check-fraud ^
  -H "Content-Type: application/json" ^
  -d @payload.json
```

Where `payload.json` contains:
```json
{
  "product_id": "test_001",
  "delivery_images": {
    "top": "c:/path/to/delivery/top.png",
    ...
  },
  "return_images": {
    "top": "c:/path/to/return/top.png",
    ...
  }
}
```

---

## Fraud Status Codes

| Status | Similarity | Meaning | Action |
|--------|-----------|---------|--------|
| **GENUINE** | > 0.75 | Authentic product | ✅ Accept return |
| **SUSPICIOUS** | 0.70-0.75 | Minor differences | ⚠️ Manual review |
| **FRAUDULENT** | < 0.70 | Significant differences | ❌ Reject return |

---

## Error Responses

### Missing Fields
```json
{
  "success": false,
  "error": "Missing required fields: delivery_images, return_images"
}
```

### File Not Found
```json
{
  "success": false,
  "error": "Delivery image not found: /invalid/path.png"
}
```

### Server Error
```json
{
  "success": false,
  "error": "Internal server error"
}
```

---

## Integration Examples

### Express.js / Node.js
```javascript
const axios = require('axios');

const checkFraud = async (productId, deliveryImages, returnImages) => {
  const response = await axios.post(
    'http://localhost:5000/api/v1/check-fraud',
    {
      product_id: productId,
      delivery_images: deliveryImages,
      return_images: returnImages
    }
  );
  
  const { fraud_status, overall_similarity } = response.data;
  
  if (fraud_status === 'genuine') {
    return { accept: true, reason: 'Product is genuine' };
  } else if (fraud_status === 'suspicious') {
    return { accept: null, reason: 'Needs manual review' };
  } else {
    return { accept: false, reason: 'Fraud detected' };
  }
};
```

### Python Flask
```python
import requests

@app.route('/check-return', methods=['POST'])
def check_return():
    data = request.json
    
    response = requests.post(
        'http://localhost:5000/api/v1/check-fraud',
        json={
            'product_id': data['order_id'],
            'delivery_images': data['delivery_images'],
            'return_images': data['return_images']
        }
    )
    
    result = response.json()
    
    return {
        'order_id': data['order_id'],
        'fraud_status': result['fraud_status'],
        'decision': 'ACCEPT' if result['fraud_status'] == 'genuine' else 'REVIEW'
    }
```

### PHP/Laravel
```php
$client = new GuzzleHttp\Client();

$response = $client->post('http://localhost:5000/api/v1/check-fraud', [
    'json' => [
        'product_id' => $orderId,
        'delivery_images' => $deliveryImages,
        'return_images' => $returnImages
    ]
]);

$result = json_decode($response->getBody(), true);

if ($result['fraud_status'] === 'genuine') {
    acceptReturn($orderId);
} else if ($result['fraud_status'] === 'suspicious') {
    flagForReview($orderId);
} else {
    rejectReturn($orderId);
}
```

---

## Performance Tips

1. **Batch Processing** - Use `/check-fraud-batch` for multiple products
2. **Reuse Results** - Cache results to avoid recomputation
3. **Timeout** - Set appropriate timeout for client requests (30-60 seconds on CPU)

---

## Monitoring

### Check Server Logs
The terminal running the API shows all requests and responses:
```
2026-01-28 19:15:25 - Processed check-fraud request for product_001
2026-01-28 19:15:26 - Result: genuine (0.8234)
```

### Results Storage
All results saved to: `results/fraud_detection_results.json`

---

## Stopping the API

Press `CTRL+C` in the terminal running the API server.

---

## Next Steps

1. Test endpoints with `test_api.py`
2. Integrate with your system
3. Monitor results in `results/` folder
4. Deploy to production (see DEPLOYMENT.md)

