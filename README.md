## Flask + MySQL + Docker + Kubernetes (Minikube)

Production-style example project:

- **Flask application** exposing `/users` and `/health`
- **MySQL database** with persistent storage
- **Docker** containerization and **docker-compose** for local dev
- **Kubernetes** manifests (MySQL, Flask app, Ingress) for Minikube
- **Ingress** with host `flask.local`
- **LoadBalancer** service for MySQL

---

### 1. Project Structure

- **`app/app.py`**: Flask REST API (`/users`, `/health`)
- **`app/db.py`**: MySQL connection pooling using `mysql-connector-python`
- **`app/requirements.txt`**: Python dependencies
- **`Dockerfile`**: Container image for Flask app
- **`docker-compose.yml`**: Local development stack (Flask + MySQL)
- **`k8s/mysql-deployment.yaml`**: MySQL `Deployment`, `PV`, `PVC`, and `Secret`
- **`k8s/mysql-service.yaml`**: MySQL `Service` (type `LoadBalancer`)
- **`k8s/flask-deployment.yaml`**: Flask `Deployment` (3 replicas)
- **`k8s/flask-service.yaml`**: Flask `Service` (type `ClusterIP`)
- **`k8s/ingress.yaml`**: Ingress for `flask.local`

---

### 2. Flask Application

#### 2.1 Environment variables

The Flask app reads DB config from environment variables:

- **`DB_HOST`**
- **`DB_USER`**
- **`DB_PASSWORD`**
- **`DB_NAME`**
- **`DB_POOL_SIZE`** (optional, default `10`)

#### 2.2 REST API

- **`GET /users`**: returns JSON list of users
- **`POST /users`**: creates a user
  - Request body JSON:

```json
{
  "name": "Alice",
  "email": "alice@example.com"
}
```

- **`GET /health`**: healthcheck endpoint for k8s probes

---

### 3. SQL Schema

Run this SQL against the `flaskdb` database (e.g., via `mysql` CLI, a client UI, or an init script):

```sql
CREATE TABLE IF NOT EXISTS users (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(255) NOT NULL,
  email VARCHAR(255) NOT NULL
);
```

---

### 4. Local Development with Docker Compose

#### 4.1 Start the stack

From the project root:

```bash
docker-compose up -d --build
```

This starts:

- `mysql` (MySQL 8) on `localhost:3306`
- `web` (Flask app) on `http://localhost:5000`

#### 4.2 Create the schema

Once MySQL is healthy:

```bash
docker exec -it flask_mysql mysql -uflaskuser -p flaskdb
```

Then run:

```sql
CREATE TABLE IF NOT EXISTS users (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(255) NOT NULL,
  email VARCHAR(255) NOT NULL
);
```

#### 4.3 Test the API

```bash
# List users
curl http://localhost:5000/users

# Create a user
curl -X POST http://localhost:5000/users \
  -H "Content-Type: application/json" \
  -d '{"name": "Alice", "email": "alice@example.com"}'
```

---

### 5. Build and Push Docker Image

Update `your-dockerhub-username` everywhere with your Docker Hub username.

#### 5.1 Build

```bash
docker build -t your-dockerhub-username/flask-mysql-app:latest .
```

#### 5.2 Login and push

```bash
docker login
docker push your-dockerhub-username/flask-mysql-app:latest
```

#### 5.3 Update the image in Kubernetes

In `k8s/flask-deployment.yaml`, make sure:

```yaml
image: your-dockerhub-username/flask-mysql-app:latest
```

If you rebuild with a new tag (e.g. `v1`), update both:

```bash
docker build -t your-dockerhub-username/flask-mysql-app:v1 .
docker push your-dockerhub-username/flask-mysql-app:v1
```

```yaml
image: your-dockerhub-username/flask-mysql-app:v1
```

Then apply:

```bash
kubectl apply -f k8s/flask-deployment.yaml
```

---

### 6. Minikube Setup & Kubernetes Deployment

#### 6.1 Start Minikube

```bash
minikube start
```

#### 6.2 Enable Ingress addon

```bash
minikube addons enable ingress
```

Wait for the NGINX ingress controller pods to be `Running` in the `ingress-nginx` namespace.

#### 6.3 Apply manifests

From the project root:

```bash
kubectl apply -f k8s/mysql-deployment.yaml
kubectl apply -f k8s/mysql-service.yaml
kubectl apply -f k8s/flask-deployment.yaml
kubectl apply -f k8s/flask-service.yaml
kubectl apply -f k8s/ingress.yaml
```

#### 6.4 Create the schema in Kubernetes MySQL

Get the MySQL pod name:

```bash
kubectl get pods
```

Exec into the pod (replace `mysql-XXXX` with the actual name):

```bash
kubectl exec -it mysql-XXXX -- mysql -uflaskuser -p flaskdb
```

Password is `flaskpass` (from the secret).

Then run:

```sql
CREATE TABLE IF NOT EXISTS users (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(255) NOT NULL,
  email VARCHAR(255) NOT NULL
);
```

---

### 7. Accessing the App in Minikube

#### 7.1 Check resources

```bash
kubectl get pods
kubectl get svc
kubectl get ingress
```

You should see:

- `mysql` pod and `mysql-service` `LoadBalancer`
- `flask-app` pods and `flask-service` `ClusterIP`
- `flask-ingress` with host `flask.local`

#### 7.2 Configure `/etc/hosts`

Get Minikube IP:

```bash
minikube ip
```

Add an entry to your hosts file (on Windows, `C:\Windows\System32\drivers\etc\hosts`):

```text
<MINIKUBE_IP>  flask.local
```

#### 7.3 (Optional) Minikube tunnel for LoadBalancer

To expose `LoadBalancer` services:

```bash
minikube tunnel
```

This will allocate external IPs for services like `mysql-service`, but the Flask app is served via Ingress.

#### 7.4 Test the API via Ingress

```bash
# List users
curl http://flask.local/users

# Create a user
curl -X POST http://flask.local/users \
  -H "Content-Type: application/json" \
  -d '{"name": "Alice", "email": "alice@example.com"}'
```

---

### 8. Summary of Key Commands

- **Minikube / Kubernetes**
  - `minikube start`
  - `minikube addons enable ingress`
  - `kubectl apply -f k8s/mysql-deployment.yaml`
  - `kubectl apply -f k8s/mysql-service.yaml`
  - `kubectl apply -f k8s/flask-deployment.yaml`
  - `kubectl apply -f k8s/flask-service.yaml`
  - `kubectl apply -f k8s/ingress.yaml`
  - `kubectl get pods`
  - `kubectl get svc`
  - `kubectl get ingress`

- **Docker / Docker Hub**
  - `docker build -t your-dockerhub-username/flask-mysql-app:latest .`
  - `docker push your-dockerhub-username/flask-mysql-app:latest`

- **Local docker-compose**
  - `docker-compose up -d --build`
  - `curl http://localhost:5000/users`

