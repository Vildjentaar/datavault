# DataVault

Multi-cloud dataset management application built on **Azure** (React SPA static hosting, Azure Functions Python API, Microsoft Entra ID, Azure Key Vault) and **AWS** (Private S3, Event-triggered Python Lambda CSV profiler, DynamoDB).

## Project Status

Initialized from [DataVault_Cloud_Computing_Implementation_Plan.pdf](./DataVault_Cloud_Computing_Implementation_Plan.pdf).  
Track progress in [TASKS.md](./TASKS.md).

## Repository Layout

```text
.
├── .github/workflows/          # GitHub Actions PR, deploy, and destroy workflows
├── backend/                    # Azure Functions Python v2 REST API
├── docs/                       # Environment evidence, architecture, contracts, verification
├── frontend/                   # React / TypeScript / Vite SPA
├── functions/dataset_profiler/ # AWS Lambda CSV profiler
├── infra/
│   ├── bootstrap/
│   │   ├── aws/                # AWS budget, state bucket, GitHub OIDC trust & roles
│   │   └── azure/              # Azure budget, state storage, Entra OIDC trust & roles
│   ├── aws/                    # Private S3, DynamoDB, Lambda, runtime IAM user
│   └── azure/                  # Static website, Flex Consumption Functions, Key Vault, RBAC
├── tests/
│   ├── fixtures/               # Synthetic CSV test fixtures (no PII)
│   ├── integration/            # Live cloud integration tests
│   └── unit/                   # Unit tests for API and Lambda profiler
├── TASKS.md                    # 12-phase implementation checklist
└── DataVault_Cloud_Computing_Implementation_Plan.pdf
```

## Key Documentation

- [TASKS.md](./TASKS.md) — Phase-by-phase implementation checklist and exit gates
- [docs/environment.md](./docs/environment.md) — Tooling versions, selected regions, account checks, and budget alerts
- [docs/architecture.md](./docs/architecture.md) — Multi-cloud service boundaries and resource ownership
- [docs/contracts.md](./docs/contracts.md) — DynamoDB schema, S3 key pattern, CSV limits, API endpoints, and IAM boundaries

## Local Development & Verification Commands

### Python Backend & CSV Profiler
```powershell
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements-dev.txt
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\ruff.exe format --check .
.\.venv\Scripts\pytest.exe
```

### React / TypeScript Frontend
```powershell
cd frontend
npm ci
npm run lint
npm run typecheck
npm test
npm run build
```

### Terraform Static Checks (Offline / Backend Disabled)
```powershell
terraform fmt -check -recursive infra/
foreach ($s in @('infra/bootstrap/aws', 'infra/bootstrap/azure', 'infra/aws', 'infra/azure')) {
  terraform "-chdir=$s" init -backend=false -lockfile=readonly
  terraform "-chdir=$s" validate
}
```
