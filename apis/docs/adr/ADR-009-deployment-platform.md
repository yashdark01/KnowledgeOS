# ADR-009: Deployment Platform & CI/CD

- **Status:** Accepted
- **Decision:** Build multi-stage, non-root Python 3.12 images from `apis/Dockerfile` using **GitHub Actions** (GitHub-hosted runners first) in `.github/workflows/ci.yml`. Push images to **AWS ECR** (via OIDC) and deploy containers to **AWS EC2** (with clean migration path to ECS/EKS later). Self-hosted EC2 runner remains an optional future toggle.
