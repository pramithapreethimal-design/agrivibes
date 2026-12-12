# AgriVibe – AWS Deployment and Operations Guide

## 1. Deployment Overview

AgriVibe is deployed on an AWS EC2 Ubuntu server using Docker Compose.

The deployment consists of three main services:

- **Frontend:** Gradio-based user interface.
- **Backend:** FastAPI application containing the AI agents and orchestration logic.
- **FieldSat:** MCP service providing satellite and agricultural data capabilities.

### Deployment Configuration

| Item | Configuration |
|---|---|
| Cloud provider | AWS |
| Compute service | Amazon EC2 |
| AWS region | ap-southeast-2 (Sydney) |
| Operating system | Ubuntu |
| Container management | Docker Compose |
| Container registry | Amazon ECR |
| Frontend port | 7860 |
| Backend port | 8000 (internal) |
| FieldSat port | 8001 (internal) |
| Langfuse environment | production |

## 2. Deployment Architecture

```text
             Public Internet
                    |
             AWS Security Group
                    |
              Port 7860
                    |
                 Frontend
                    |
             Docker Network
                    |
               Backend API
               Port 8000
                    |
              FieldSat MCP
               Port 8001
                    |
          External Data Services
                 Copernicus
```

Only the frontend is publicly accessible. Backend and FieldSat communicate through the private Docker Compose network.

## 3. Security Configuration

- Frontend access is exposed through port 7860.
- SSH access is restricted to the administrator's public IP address.
- Backend and FieldSat ports are not exposed through the configured inbound security group rules.
- Application credentials are stored in protected server-side environment files.
- Production secrets are not committed to GitHub or embedded in Docker images.
- The EC2 instance uses an IAM role for permitted AWS resource access.
- An IAM policy was configured to allow access to the required `/agrivibe/*` Systems Manager parameters and the associated KMS decryption operation.

**Note:** The current EC2 Docker Compose deployment reads its application environment variables from server-side `.env` files. Automatic retrieval of these variables from Systems Manager Parameter Store is not part of the verified Compose startup process.

## 4. Production Configuration

The following production settings were verified:

| Configuration | Value |
|---|---|
| Langfuse environment | production |
| Backend auto-reload | Disabled |
| Backend workers | 1 |
| Frontend backend mode | fullstack |
| Frontend API address | http://backend:8000 |
| Frontend timeout | 180 seconds |

No reverse proxy or load balancer is used in the current Compose deployment.

### Production Docker Compose Configuration

The EC2 deployment uses prebuilt images stored in Amazon ECR rather than building the images directly on the server.

```yaml
name: agrivibes

services:
  fieldsat:
    image: 412726009676.dkr.ecr.ap-southeast-2.amazonaws.com/agrivibe-fieldsat:latest
    env_file:
      - .env
    restart: unless-stopped

  backend:
    image: 412726009676.dkr.ecr.ap-southeast-2.amazonaws.com/agrivibe-backend:latest
    env_file:
      - .env
      - ./backend/.env
    environment:
      FIELDSAT_URL: "http://fieldsat:8001/mcp"
      LANGFUSE_ENVIRONMENT: "production"
    depends_on:
      fieldsat:
        condition: service_healthy
    restart: unless-stopped

  frontend:
    image: 412726009676.dkr.ecr.ap-southeast-2.amazonaws.com/agrivibe-frontend:latest
    environment:
      AGRIVIBE_API: "http://backend:8000"
      AGRIVIBE_BACKEND_MODE: "fullstack"
      AGRIVIBE_TIMEOUT: "180"
    depends_on:
      backend:
        condition: service_healthy
    ports:
      - "7860:7860"
    restart: unless-stopped
```

The Compose configuration starts FieldSat first, waits for its health check before starting the backend, and waits for the backend health check before starting the frontend.

The three services use the following ECR images:

- `agrivibe-fieldsat:latest`
- `agrivibe-backend:latest`
- `agrivibe-frontend:latest`

## 5. Deployment Verification Evidence

The following checks were performed on the deployed EC2 server.

### 5.1 Docker Container Health

All three containers reported healthy status:

- Frontend – Healthy
- Backend – Healthy
- FieldSat – Healthy

### 5.2 Backend Health

Backend health checks returned HTTP 200 OK.

### 5.3 AI Application Test

A user submitted a question through the deployed application and successfully received an AI-generated response.

### 5.4 FieldSat MCP Integration

FieldSat received successful MCP requests:

```text
POST /mcp HTTP/1.1 200 OK
```

The backend also processed the satellite-analysis chat request successfully:

```text
POST /chat HTTP/1.1 200 OK
```

### 5.5 NDVI Application Test

The deployed application returned an NDVI report for Minneriya Paddy Fields.

| Metric | Result |
|---|---:|
| Latest mean NDVI | 0.511 |
| Previous mean NDVI | 0.483 |
| Recent change | +5.8% |
| Valid observations | 8 |
| Average cloud coverage | 66.3% |

**Note:** MCP communication and the application workflow were verified. Fresh Copernicus imagery retrieval and the imagery acquisition date were not independently confirmed during this test.

### 5.6 Langfuse Monitoring

A new trace was observed in Langfuse Cloud after submitting a question through the deployed application.

## 6. Cost Management

- An AWS Budget was created to monitor deployment expenditure.
- OpenAI API credentials are company-provided; billing and API spending controls are managed by the company.
- The EC2 deployment will remain running until the assessment and demonstration are completed.

## 7. Post-Assessment Teardown Plan

The following actions will be performed only after the assessment and demonstration are finished.

1. Connect to the EC2 instance.
2. Stop the Docker Compose services:

```bash
cd /opt/agrivibe
docker compose down
```

3. Terminate the EC2 instance through the AWS Console.
4. Delete the ECR repositories and images if they are no longer required.
5. Remove deployment-only SSM parameters after confirming they are no longer needed.
6. Remove unused deployment-only IAM roles and security groups.
7. Review AWS Budgets and Billing to ensure no unnecessary resources remain.

**Important:** Do not execute the teardown while the assessment deployment is still required.

## 8. Deployment Status

The AgriVibe application is deployed on AWS EC2 and its main application services are operational.

The deployment has been tested through:

- Public frontend access.
- Backend API health checks.
- AI-generated responses.
- FieldSat MCP communication.
- Satellite-analysis application workflow.
- Langfuse trace generation.

The deployment will be retained until the assessment demonstration is completed.

## 9. Redeployment from Scratch

This section describes how to provision a new EC2 deployment and run AgriVibe using the prebuilt Docker images stored in Amazon ECR.

### 9.1 Prerequisites

Before deployment, prepare:

- An AWS account with access to EC2, ECR, and IAM.
- An Ubuntu EC2 instance in `ap-southeast-2`.
- An EC2 security group allowing SSH (port 22) only from the administrator's IP and frontend access on port `7860`.
- An EC2 IAM instance role with the permissions required to pull images from Amazon ECR.
- Docker Engine and the Docker Compose plugin.
- The three AgriVibe images published to Amazon ECR.
- Required production application credentials.

### 9.2 Configure the EC2 Instance

Connect to the Ubuntu instance through SSH.

Install Docker Engine and the Docker Compose plugin using the official Docker installation instructions.

Create the deployment directory:

```bash
sudo mkdir -p /opt/agrivibe/backend
sudo chown -R ubuntu:ubuntu /opt/agrivibe
cd /opt/agrivibe
```

### 9.3 Configure Environment Variables

Create the production environment files:

```bash
nano .env
nano backend/.env
```

Configure the required application variables using the project's environment examples:

- OpenAI API credentials.
- Pinecone API credentials.
- Copernicus credentials.
- Langfuse credentials, if monitoring is enabled.
- Other required production settings.

The root `.env` file is used by FieldSat and the backend. The backend also loads `backend/.env`, which can contain additional backend-specific settings.

Do not commit production environment files to GitHub or include secrets in Docker images.

Restrict access to the environment files:

```bash
chmod 600 .env backend/.env
```

### 9.4 Authenticate with Amazon ECR

Authenticate Docker with the ECR registry in the configured AWS region:

```bash
aws ecr get-login-password --region ap-southeast-2 | \
docker login --username AWS --password-stdin \
412726009676.dkr.ecr.ap-southeast-2.amazonaws.com
```

The EC2 instance must have an IAM role with the required ECR image-pull permissions.

### 9.5 Configure Docker Compose

Place the production `compose.yaml` shown in Section 4 in `/opt/agrivibe`.

The production configuration references these ECR images:

- `agrivibe-fieldsat:latest`
- `agrivibe-backend:latest`
- `agrivibe-frontend:latest`

The frontend is exposed on port `7860`. Backend and FieldSat communicate through the private Docker Compose network.

### 9.6 Pull Images and Start Services

From `/opt/agrivibe`, pull the images:

```bash
docker compose pull
```

Start the services:

```bash
docker compose up -d
```

Check the service status:

```bash
docker compose ps
```

Inspect logs if necessary:

```bash
docker compose logs --tail=100
```

### 9.7 Verify the Deployment

Verify that all three services are running and healthy.

Check the backend health endpoint from the EC2 instance:

```bash
docker compose exec backend python -c \
"import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8000/health').status)"
```

Expected result:

```text
200
```

Open the frontend using:

```text
http://EC2_PUBLIC_IP:7860
```

Test the application by submitting an agricultural question and verifying the response.

Also verify FieldSat connectivity and confirm that Langfuse traces are generated when monitoring is configured.

### 9.8 Updating an Existing Deployment

After publishing updated images to ECR, connect to EC2 and run:

```bash
cd /opt/agrivibe
docker compose pull
docker compose up -d
docker compose ps
```

Review service logs and repeat the deployment verification steps.

### 9.9 Security and Operational Considerations

- Keep SSH restricted to trusted administrator IP addresses.
- Do not expose backend port `8000` or FieldSat port `8001` publicly.
- Store production credentials only in protected server-side environment files or an appropriately configured secrets-management service.
- Keep the EC2 IAM role limited to the permissions required by the application.
- Monitor AWS costs and application logs regularly.
- Back up required configuration before replacing or rebuilding the instance.

