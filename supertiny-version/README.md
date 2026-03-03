# WebPredictor API - Supertiny Edition

Versión ultra-liviana de la API para ejecutar en Raspberry Pi con k3s.

## Características

- **Autenticación JWT** completa con scopes
- **Rate limiting** con Redis
- **PostgreSQL** para almacenamiento de usuarios
- **Regresión lineal** implementada en Python puro (sin numpy/pandas/sklearn)
- **Frontend completo** incluido
- **Seguridad** con headers CSP, HSTS, etc.
- **Imagen ~80MB** vs ~1.5GB de la versión completa

## Dependencias eliminadas (ahorro ~200MB RAM)

- pandas, numpy, scikit-learn, joblib
- celery
- Solo se mantiene `LinearRegression` (implementación pura Python)

## Modelos disponibles

| Modelo | Descripción |
|--------|-------------|
| LinearRegression | Regresión lineal OLS implementada en Python puro |

## Build de la imagen

```bash
cd supertiny-version
docker build -t webpredictor-api:tiny .
```

## Transfer a Raspberry Pi

```bash
# En tu máquina local
docker save webpredictor-api:tiny | gzip > webpredictor-api-tiny.tar.gz
scp webpredictor-api-tiny.tar.gz pi@<IP_RASPBERRY>:/tmp/

# En la Raspberry Pi
gunzip -c /tmp/webpredictor-api-tiny.tar.gz | sudo k3s ctr images import -
```

## Despliegue en k3s

```bash
# 1. Crear namespace
kubectl create namespace webpredictor

# 2. Crear secretos
kubectl -n webpredictor create secret generic api-secrets \
  --from-literal=API_HOST_SECRET_KEY='tu-clave-secreta-32chars' \
  --from-literal=IP_KEY_SALT='salt-para-hash-ips' \
  --from-literal=ADMIN_PASSWORD='password-admin'

kubectl -n webpredictor create secret generic postgres-secrets \
  --from-literal=POSTGRES_DB=webusers \
  --from-literal=POSTGRES_USER=admin \
  --from-literal=POSTGRES_PASSWORD=1234

# 3. Desplegar Redis y PostgreSQL
kubectl apply -f k8s/redis.yaml
kubectl apply -f k8s/postgres.yaml

# 4. Esperar a que estén listos
kubectl -n webpredictor get pods -w

# 5. Desplegar la API
kubectl apply -f k8s/api.yaml

# 6. Verificar
kubectl -n webpredictor get pods
kubectl -n webpredictor get svc
```

## Acceso

La API estará disponible en `http://<IP_RASPBERRY>:30080`

## Endpoints

### Públicos
- `GET /` - Welcome message
- `GET /health` - Health check
- `GET /docs` - Swagger UI

### Autenticación
- `POST /auth/login` - Obtener token JWT
- `GET /auth/scopes` - Ver scopes disponibles

### Admin (requiere scope `admin`)
- `POST /admin/create_user` - Crear usuario
- `POST /admin/delete_user` - Eliminar usuario
- `POST /admin/change_password` - Cambiar contraseña
- `GET /admin/users` - Listar usuarios

### Tabular Regressor (requiere scope `client`)
- `POST /tabular_regressor/train_predict` - Entrenar y predecir
- `POST /tabular_regressor/available_models` - Ver modelos disponibles

## Frontend

Accede a `http://<IP_RASPBERRY>:30080/frontend/index.html` para usar la interfaz web.

## Uso de RAM estimado

| Componente | Memoria |
|------------|---------|
| Redis      | ~20-30 MB |
| PostgreSQL | ~50-80 MB |
| API        | ~40-60 MB |
| **Total**  | ~110-170 MB |
