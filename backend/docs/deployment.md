# AgriVibe – AWS Deployment and Operations Guide

## 1. Deployment Overview

AgriVibe is deployed on an AWS EC2 Ubuntu server using Docker Compose.

The deployment consists of three main services:

- **Frontend:** Gradio-based user interface.
- **Backend:** FastAPI application containing the AI agents and orchestration logic.
- **FieldSat:** MCP service providing satellite and agricultural data capabilities.

### Deployment configuration

| Item | Configuration |
|---|---|
| Cloud provider | AWS |
| Compute service | Amazon EC2 |
| Region | ap-southeast-2 (Sydney) |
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
             (Copernicus)
```

Only the frontend is publicly accessible. Backend and FieldSat communicate through the private Docker Compose network.

## 3. Security Configuration

- Frontend access is exposed through port 7860.
- SSH access is restricted to the administrator's public IP address.
- Backend and FieldSat ports are not exposed through the configured inbound security group rules.
- Application secrets are stored in server-side environment files and AWS Systems Manager Parameter Store.
- Secrets are not intended to be committed to GitHub or embedded in Docker images.
- The EC2 instance uses an IAM role for permitted AWS resource access.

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

## 5. Deployment Verification Evidence

The following checks were performed on the deployed EC2 server.

### 5.1 Docker container health

All three containers reported healthy status:

- Frontend – Healthy
- Backend – Healthy
- FieldSat – Healthy

### 5.2 Backend health

Backend health checks returned HTTP 200 OK.

### 5.3 AI application test

A user submitted a question through the deployed application and successfully received an AI-generated response.

### 5.4 FieldSat MCP integration

FieldSat received successful MCP requests:

```text
POST /mcp HTTP/1.1 200 OK
```

The backend also processed the satellite-analysis chat request successfully:

```text
POST /chat HTTP/1.1 200 OK
```

### 5.5 NDVI application test

The deployed application returned an NDVI report for Minneriya Paddy Fields.

| Metric | Result |
|---|---:|
| Latest mean NDVI | 0.511 |
| Previous mean NDVI | 0.483 |
| Recent change | +5.8% |
| Valid observations | 8 |
| Average cloud coverage | 66.3% |

Note: The MCP communication and application workflow were verified. Fresh Copernicus imagery retrieval and imagery acquisition date were not independently confirmed during this test.

### 5.6 Langfuse monitoring

A new trace was observed in Langfuse Cloud after submitting a question through the deployed application.

## 6. Cost Management

- AWS Budget has been created to monitor deployment expenditure.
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

The AgriVibe application is deployed on AWS EC2 and its main application services are operational. The deployment has been tested through the public frontend, backend API, FieldSat MCP communication and Langfuse tracing.

The deployment will be retained until the assessment demonstration is completed.