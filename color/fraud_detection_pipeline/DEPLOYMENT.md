# Production Deployment Guide

## Pre-Deployment Checklist

- [ ] Calibrate fraud thresholds on test set
- [ ] Validate accuracy metrics (Precision, Recall, F1)
- [ ] Test on diverse products and conditions
- [ ] Set up monitoring and alerting
- [ ] Prepare fallback strategy
- [ ] Document SLAs and expected performance
- [ ] Create runbook for operations team

---

## Docker Deployment

### Dockerfile
```dockerfile
FROM pytorch/pytorch:2.0.1-cuda11.8-runtime-ubuntu22.04

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    git \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN pip install flask gunicorn

# Copy application
COPY . .

# Create output directories
RUN mkdir -p results/{results,features,visualizations,reports}

# Expose API port
EXPOSE 5000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:5000/health || exit 1

# Run API server
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "4", "--timeout", "120", "api:app"]
```

### Build & Run
```bash
# Build image
docker build -t fraud-detection:latest .

# Run container
docker run -d \
  --name fraud-detection \
  --gpus all \
  -p 5000:5000 \
  -v /path/to/dataset:/app/dataset \
  -v /path/to/results:/app/results \
  fraud-detection:latest

# Check logs
docker logs fraud-detection

# Stop container
docker stop fraud-detection
```

---

## Kubernetes Deployment

### deployment.yaml
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: fraud-detection
  labels:
    app: fraud-detection
spec:
  replicas: 3
  selector:
    matchLabels:
      app: fraud-detection
  template:
    metadata:
      labels:
        app: fraud-detection
    spec:
      containers:
      - name: fraud-detection
        image: fraud-detection:latest
        imagePullPolicy: Always
        ports:
        - containerPort: 5000
          name: api
        
        # Resource requests
        resources:
          requests:
            memory: "4Gi"
            cpu: "2"
            nvidia.com/gpu: "1"
          limits:
            memory: "8Gi"
            cpu: "4"
            nvidia.com/gpu: "1"
        
        # Health checks
        livenessProbe:
          httpGet:
            path: /health
            port: 5000
          initialDelaySeconds: 30
          periodSeconds: 10
        
        readinessProbe:
          httpGet:
            path: /health
            port: 5000
          initialDelaySeconds: 10
          periodSeconds: 5
        
        # Environment
        env:
        - name: CONFIG_PATH
          value: /app/config.yaml
        
        # Volumes
        volumeMounts:
        - name: dataset
          mountPath: /app/dataset
        - name: results
          mountPath: /app/results
        - name: config
          mountPath: /app/config.yaml
          subPath: config.yaml
      
      volumes:
      - name: dataset
        persistentVolumeClaim:
          claimName: dataset-pvc
      - name: results
        persistentVolumeClaim:
          claimName: results-pvc
      - name: config
        configMap:
          name: fraud-detection-config

---
apiVersion: v1
kind: Service
metadata:
  name: fraud-detection-service
spec:
  selector:
    app: fraud-detection
  ports:
  - protocol: TCP
    port: 80
    targetPort: 5000
  type: LoadBalancer

---
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: fraud-detection-hpa
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: fraud-detection
  minReplicas: 2
  maxReplicas: 10
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
  - type: Resource
    resource:
      name: memory
      target:
        type: Utilization
        averageUtilization: 80
```

### Deploy to K8s
```bash
# Create namespace
kubectl create namespace fraud-detection

# Apply configurations
kubectl apply -f deployment.yaml -n fraud-detection

# Check deployment
kubectl get pods -n fraud-detection
kubectl logs -f deployment/fraud-detection -n fraud-detection

# Port forward for testing
kubectl port-forward -n fraud-detection svc/fraud-detection-service 5000:80
```

---

## AWS Lambda Deployment

### requirements-lambda.txt
```
torch==2.0.1
torchvision==0.15.2
Pillow==10.0.0
numpy==1.24.3
opencv-python==4.8.0.74
```

### lambda_handler.py
```python
import json
import boto3
import os
from pathlib import Path
from inference import FraudDetectionInference

# Initialize on cold start
inference = None

def lambda_handler(event, context):
    """AWS Lambda handler for fraud detection."""
    global inference
    
    # Initialize on first call
    if inference is None:
        config_path = os.environ.get('CONFIG_PATH', 's3://bucket/config.yaml')
        inference = FraudDetectionInference(config_path)
    
    try:
        body = json.loads(event.get('body', '{}'))
        
        product_id = body.get('product_id')
        delivery_images = body.get('delivery_images')
        return_images = body.get('return_images')
        
        if not all([product_id, delivery_images, return_images]):
            return {
                'statusCode': 400,
                'body': json.dumps({'error': 'Missing required fields'})
            }
        
        # Run detection
        result = inference.check_product(
            product_id=product_id,
            delivery_images=delivery_images,
            return_images=return_images
        )
        
        return {
            'statusCode': 200,
            'body': json.dumps(result, default=str)
        }
    
    except Exception as e:
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }
```

### Deploy
```bash
# Package
zip -r lambda-deployment.zip . -x '*.git*'

# Upload to AWS
aws lambda create-function \
  --function-name fraud-detection \
  --runtime python3.11 \
  --role arn:aws:iam::ACCOUNT:role/lambda-role \
  --handler lambda_handler.lambda_handler \
  --zip-file fileb://lambda-deployment.zip \
  --timeout 300 \
  --memory-size 3008 \
  --environment Variables="{CONFIG_PATH=s3://bucket/config.yaml}"
```

---

## Performance Tuning

### Load Balancing
```nginx
upstream fraud_detection {
    server localhost:5001;
    server localhost:5002;
    server localhost:5003;
    least_conn;
}

server {
    listen 80;
    server_name api.fraud-detection.local;
    
    location /api/v1/ {
        proxy_pass http://fraud_detection;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_connect_timeout 10s;
        proxy_read_timeout 120s;
    }
}
```

### Caching Layer
```python
# Redis caching for results
import redis

cache = redis.Redis(host='localhost', port=6379)

def check_product_cached(product_id, delivery_paths, return_paths):
    cache_key = f"fraud_detection:{product_id}"
    
    # Check cache
    cached = cache.get(cache_key)
    if cached:
        return json.loads(cached)
    
    # Compute if not cached
    result = inference.check_product(product_id, delivery_paths, return_paths)
    
    # Cache for 24 hours
    cache.setex(cache_key, 86400, json.dumps(result))
    
    return result
```

### Rate Limiting
```python
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

limiter = Limiter(
    app=app,
    key_func=get_remote_address,
    default_limits=["200 per day", "50 per hour"]
)

@app.route("/api/v1/check-fraud", methods=["POST"])
@limiter.limit("10 per minute")
def check_fraud():
    # ...
```

---

## Monitoring & Observability

### Prometheus Metrics
```python
from prometheus_client import Counter, Histogram, generate_latest

fraud_checks = Counter('fraud_detection_checks_total', 'Total checks')
fraud_detected = Counter('fraud_detection_frauds_total', 'Frauds detected')
check_duration = Histogram('fraud_detection_duration_seconds', 'Check duration')
similarity_histogram = Histogram('fraud_detection_similarity', 'Similarity scores')

@check_duration.time()
def check_product_with_metrics(product_id, delivery, return_):
    result = inference.check_product(product_id, delivery, return_)
    
    fraud_checks.inc()
    if result['fraud_status'] == 'fraudulent':
        fraud_detected.inc()
    
    similarity_histogram.observe(result['overall_similarity'])
    
    return result

@app.route('/metrics')
def metrics():
    return generate_latest()
```

### ELK Stack Logging
```python
from elasticsearch import Elasticsearch
import json

es = Elasticsearch(['localhost:9200'])

def log_to_elasticsearch(result):
    doc = {
        'timestamp': datetime.now().isoformat(),
        'product_id': result['product_id'],
        'fraud_status': result['fraud_status'],
        'similarity': result['overall_similarity'],
        'confidence': result['confidence']
    }
    
    es.index(index='fraud-detection', doc_type='_doc', body=doc)
```

### Datadog Integration
```python
from datadog import initialize, api, statsd

options = {
    'api_key': os.environ['DD_API_KEY'],
    'app_key': os.environ['DD_APP_KEY']
}
initialize(**options)

def check_with_monitoring(product_id, delivery, return_):
    with statsd.timer('fraud_detection.check_duration'):
        result = inference.check_product(product_id, delivery, return_)
    
    statsd.gauge('fraud_detection.similarity', result['overall_similarity'])
    
    if result['fraud_status'] == 'fraudulent':
        statsd.increment('fraud_detection.frauds')
    
    return result
```

---

## Health Checks & SLAs

### Health Check Endpoint
```python
@app.route('/health', methods=['GET'])
def health():
    return {
        'status': 'healthy',
        'model': inference.config.model.name,
        'device': str(inference.pipeline.device),
        'timestamp': datetime.now().isoformat()
    }, 200
```

### SLA Targets
```
Response Time:
  P50: < 200ms
  P95: < 500ms
  P99: < 1000ms

Availability:
  Uptime: > 99.9%
  Error Rate: < 0.1%

Accuracy:
  Precision: > 95%
  Recall: > 90%
  F1-Score: > 92%
```

---

## Rollback & Recovery

### Versioning Strategy
```yaml
# version.yaml
current_version: "1.2.0"
previous_version: "1.1.0"
rollback_available: true

models:
  v1.2.0: dinov2_vitb14
  v1.1.0: dinov2_vitb14
  v1.0.0: dinov2_vits14
```

### Canary Deployment
```bash
# Deploy new version to 10% traffic
kubectl set image deployment/fraud-detection \
  fraud-detection=fraud-detection:v1.2.0 \
  --record

# Monitor metrics
kubectl rollout status deployment/fraud-detection

# If successful, rollout to 100%
# If failed, rollback
kubectl rollout undo deployment/fraud-detection
```

---

## Disaster Recovery

### Backup Strategy
```bash
# Backup feature cache
aws s3 sync results/features s3://backup/features --sse AES256

# Backup configuration
aws s3 cp config.yaml s3://backup/config/config-$(date +%Y%m%d).yaml

# Backup results
aws s3 sync results s3://backup/results --sse AES256
```

### Recovery Procedure
```bash
# 1. Restore from backup
aws s3 sync s3://backup/results results --sse AES256

# 2. Verify integrity
python -c "import json; json.load(open('results/fraud_detection_results.json'))"

# 3. Restart services
systemctl restart fraud-detection

# 4. Run health checks
curl http://localhost:5000/health
```

---

## Cost Optimization

### GPU Optimization
```yaml
# Use spot instances for non-critical processing
# Reserve instances for critical API

# Different models for different use cases:
# - Fast models for real-time API (dinov2_vits14)
# - Better models for batch processing (dinov2_vitb14)
# - Best models for important cases (dinov2_vitl14)
```

### Batch Processing
```python
# Process multiple products efficiently
results = inference.batch_check(
    products=large_batch,
    save_results=True
)
# Reduces per-product overhead
```

### Caching Strategy
```python
# Cache extracted features
# Enables fast re-runs without recomputation
# Reduces GPU load
```

---

## Troubleshooting

### High Latency
```bash
# Check GPU utilization
nvidia-smi

# Check CPU/Memory
top

# Profile inference time
python -m cProfile -s cumulative inference.py
```

### High Error Rate
```bash
# Check logs
journalctl -u fraud-detection -f

# Validate inputs
python -c "from config import PipelineConfig; PipelineConfig.from_yaml('config.yaml')"

# Test single product
python example_usage.py
```

### Memory Leaks
```bash
# Monitor memory usage
watch -n 1 'ps aux | grep fraud'

# Use memory profiler
pip install memory-profiler
python -m memory_profiler inference.py
```

---

## Security Considerations

### Input Validation
```python
from pathlib import Path

def validate_image_path(path):
    # Check path doesn't escape root
    resolved = Path(path).resolve()
    dataset_root = Path(os.environ['DATASET_ROOT']).resolve()
    
    if not str(resolved).startswith(str(dataset_root)):
        raise ValueError("Path traversal detected")
    
    # Check file exists and is readable
    if not resolved.exists():
        raise FileNotFoundError(f"File not found: {path}")
    
    return resolved
```

### Authentication
```python
from flask import request
from functools import wraps
import os

def require_api_key(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        api_key = request.headers.get('X-API-Key')
        if api_key != os.environ.get('API_KEY'):
            return {'error': 'Invalid API key'}, 401
        return f(*args, **kwargs)
    return decorated

@app.route("/api/v1/check-fraud", methods=["POST"])
@require_api_key
def check_fraud():
    # ...
```

---

## Maintenance Schedule

### Daily
- Monitor error rates
- Check API availability
- Review logs for anomalies

### Weekly
- Review performance metrics
- Analyze false positive/negative rates
- Check GPU/CPU utilization

### Monthly
- Recalibrate thresholds if needed
- Update dependencies
- Backup results and features

### Quarterly
- Full model evaluation
- A/B testing of new versions
- Performance benchmarking

---

## Support & On-Call

### Escalation Path
1. **Automated Alerts** → Monitoring system
2. **On-Call Engineer** → Page for critical issues
3. **Escalation Lead** → For production outages
4. **Management** → For customer impacts

### Runbook Example
```markdown
# Fraud Detection API - Incident Runbook

## Symptom: High Error Rate

1. Check service status
   `kubectl get pods -n fraud-detection`

2. Check logs
   `kubectl logs -f deployment/fraud-detection -n fraud-detection`

3. Check GPU status
   `nvidia-smi`

4. Restart service if needed
   `kubectl rollout restart deployment/fraud-detection -n fraud-detection`

5. If not resolved: rollback to previous version
   `kubectl rollout undo deployment/fraud-detection -n fraud-detection`

6. Notify team: #fraud-detection-incidents
```

---

## Next Steps

1. **Test Deployment**: Run in staging first
2. **Monitor Metrics**: Track performance in production
3. **Gather Feedback**: Improve based on real-world usage
4. **Optimize**: Fine-tune performance and costs
5. **Document**: Keep runbook and procedures updated
