- Create a namespace:
```bash
kubectl create namespace webpredictor
```

- Create a secret with the necessary keys and values:
```bash
kubectl -n webpredictor create secret generic api-secrets \
  --from-literal=API_HOST_SECRET_KEY=hello \
  --from-literal=IP_KEY_SALT=hello \
  --from-literal=ADMIN_PASSWORD=1234
```

- Create secrets for the database credentials:
```bash
kubectl -n webpredictor create secret generic postgres-secrets \
  --from-literal=POSTGRES_DB=webusers \
  --from-literal=POSTGRES_USER=admin \
  --from-literal=POSTGRES_PASSWORD=1234
```

- Create redis yaml with the service and deployment:
```yaml
apiVersion: v1
kind: Service
metadata:
  name: redis
  namespace: webpredictor
spec:
  selector:
    app: redis
  ports:
    - port: 6379
      targetPort: 6379
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: redis
  namespace: webpredictor
spec:
  replicas: 1
  selector:
    matchLabels:
      app: redis
  template:
    metadata:
      labels:
        app: redis
    spec:
      containers:
        - name: redis
          image: redis:7-alpine
          ports:
            - containerPort: 6379
          args:
            - "--save"
            - ""
            - "--appendonly"
            - "no"
          resources:
            requests:
              cpu: 50m
              memory: 8Mi
            limits:
              cpu: 250m
              memory: 16Mi
```

- Create postgres yaml with the service and deployment:
```yaml
apiVersion: v1
kind: Service
metadata:
  name: postgres
  namespace: webpredictor
spec:
  selector:
    app: postgres
  ports:
    - port: 5432
      targetPort: 5432
---
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: postgres
  namespace: webpredictor
spec:
  serviceName: postgres
  replicas: 1
  selector:
    matchLabels:
      app: postgres
  template:
    metadata:
      labels:
        app: postgres
    spec:
      containers:
        - name: postgres
          image: postgres:16-alpine
          ports:
            - containerPort: 5432
          envFrom:
            - secretRef:
                name: postgres-secrets
          env:
            - name: PGDATA
              value: /var/lib/postgresql/data/pgdata
          volumeMounts:
            - name: postgres-data
              mountPath: /var/lib/postgresql/data
          resources:
            requests:
              cpu: 20m
              memory: 32Mi
            limits:
              cpu: 100m
              memory: 64Mi
  volumeClaimTemplates:
    - metadata:
        name: postgres-data
      spec:
        accessModes: ["ReadWriteOnce"]
        storageClassName: local-path
        resources:
          requests:
            storage: 100Mi
```

- Apply the yaml files:
```bash
kubectl apply -n webpredictor -f <root-path>/redis.yml
kubectl apply -n webpredictor -f <root-path>/postgres.yml
```

- Create the API Docker image:
64-bit:
```bash
docker buildx build --platform linux/arm64 -t tiny-webpredictor:latest .
```
32-bit:
```bash
docker buildx build --platform linux/arm/v7 -t tiny-webpredictor:latest .
```
Save the image to a tar file:
```bash
docker save -o tiny-webpredictor.tar tiny-webpredictor:latest
```

- Create transfer the image to the Raspberry Pi, then load it into k3s:
```bash
sudo ctr -n k8s.io images import <root-path>/tiny-webpredictor.tar
```

- Create the API deployment yaml:
```yaml
apiVersion: v1
kind: Service
metadata:
  name: api
  namespace: webpredictor
spec:
  type: NodePort
  selector:
    app: api
  ports:
    - port: 8000
      targetPort: 8000
      nodePort: 30800
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: api
  namespace: webpredictor
spec:
  replicas: 1
  selector:
    matchLabels:
      app: api
  template:
    metadata:
      labels:
        app: api
    spec:
      containers:
        - name: api
          image: tiny-webpredictor:latest
          imagePullPolicy: Never
          ports:
            - containerPort: 8000
          env:
            - name: API_HOST_SECRET_KEY
              valueFrom:
                secretKeyRef:
                  name: api-secrets
                  key: API_HOST_SECRET_KEY
            - name: IP_KEY_SALT
              valueFrom:
                secretKeyRef:
                  name: api-secrets
                  key: IP_KEY_SALT
            - name: ADMIN_PASSWORD
              valueFrom:
                secretKeyRef:
                  name: api-secrets
                  key: ADMIN_PASSWORD
            - name: REDIS_URL
              value: "redis://redis:6379"
            - name: POSTGRES_USER
              valueFrom:
                secretKeyRef:
                  name: postgres-secrets
                  key: POSTGRES_USER
            - name: POSTGRES_PASSWORD
              valueFrom:
                secretKeyRef:
                  name: postgres-secrets
                  key: POSTGRES_PASSWORD
            - name: POSTGRES_DB
              valueFrom:
                secretKeyRef:
                  name: postgres-secrets
                  key: POSTGRES_DB
            - name: USERS_DB_URL
              value: "postgresql://$(POSTGRES_USER):$(POSTGRES_PASSWORD)@postgres:5432/$(POSTGRES_DB)"
          resources:
            requests:
              cpu: 50m
              memory: 64Mi
            limits:
              cpu: 500m
              memory: 128Mi
          readinessProbe:
            httpGet:
              path: /health
              port: 8000
            initialDelaySeconds: 5
            periodSeconds: 10
          livenessProbe:
            httpGet:
              path: /health
              port: 8000
            initialDelaySeconds: 10
            periodSeconds: 30
```

- Apply the API deployment:
```bash
kubectl apply -n webpredictor -f <root-path>/api.yml
```

- (OPTIONAL) Get https certificate:
  - Download `openssl.cnf` from Github `openssl` repo.
  - Run the following command to generate a self-signed certificate:
  ```bash
  openssl req -x509 -newkey rsa:4096 -keyout key.pem -out cert.pem -days 365 -nodes -config openssl.cnf
  ```
  - Create TLS secret in Kubernetes:
  ```bash
  kubectl create secret tls webpredictor-tls --cert=/home/admin/web-predictor-deployment/cert.pem --key=/home/admin/web-predictor-deployment/key.pem -n webpredictor
  ```

  - Change the API deployment to use ClusterIP instead of NodePort:
  ```yaml
  apiVersion: v1
  kind: Service
  metadata:
    name: api # (*)
    namespace: webpredictor
  spec:
    selector:
      app: api
    ports:
      - port: 8000 # (**)
        targetPort: 8000
  ---
  ```

  - Create an Ingress resource to expose the API with TLS:
  ```yaml
  apiVersion: networking.k8s.io/v1
  kind: Ingress
  metadata:
    name: webpredictor-ingress
    namespace: webpredictor
    annotations:
      traefik.ingress.kubernetes.io/router.entrypoints: websecure
  spec:
    tls:
      - hosts:
          - web-predictor.local
        secretName: webpredictor-tls # Name of the TLS secret created before
    rules:
      - host: web-predictor.local
        http:
          paths:
            - path: /
              pathType: Prefix
              backend:
                service:
                  name: api # Name of the Service created for the API (*)
                  port:
                    number: 8000 # Port defined in the Service for the API (**)
  ```