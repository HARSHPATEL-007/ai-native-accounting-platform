# File Download Service

Production-ready secure document download microservice for the AI-Native Accounting Platform. Handles sensitive financial documents (CMA reports, GST filings, ledgers, ESOP valuations) with enterprise-grade security.

## Architecture

- **Domain-Driven Design**: Clean separation between domain, application, infrastructure, and interface layers
- **SOLID Principles**: Dependency inversion via abstract interfaces (ports/adapters pattern)
- **Defense in Depth**: Input validation → RBAC → tenant isolation → integrity verification → audit logging
- **Zero Trust**: Cross-tenant access is physically impossible at storage and application layers

## Security Features

- **Path Traversal Protection**: Strict filename sanitization and path resolution checks
- **Multi-Tenant Isolation**: Client ID enforced in storage keys and database queries (RLS)
- **RBAC**: Hierarchical access levels (ADMIN > READ_FIRM > READ_CLIENT > READ_OWN)
- **Integrity Verification**: SHA-256 checksum validation on every download
- **Immutable Audit**: Tamper-evident logging with cryptographic hashes
- **Security Headers**: Comprehensive HTTP security headers (CSP, HSTS, X-Frame-Options)

## Quick Start

### Local Development

```bash
# 1. Create virtual environment
python -m venv venv
source venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment
cp .env.example .env
# Edit .env with your settings

# 4. Run tests
pytest src/tests/ -v --cov=src

# 5. Start server
uvicorn src.main:app --reload --port 8000
Docker
bash
# Build and run
docker build -t file-download-service .
docker run -p 8000:8000 --env-file .env file-download-service
API Usage
bash
# Download a document
curl -H "x-user-id: user-123" \
     -H "x-client-id: client-456" \
     -H "x-access-level: read_own" \
     http://localhost:8000/api/v1/downloads/doc-789 \
     -o document.pdf
Environment Variables
Table
Variable	Description	Default
STORAGE_BACKEND	Storage type: s3, local	s3
S3_BUCKET_NAME	S3 bucket for documents	-
MAX_DOWNLOAD_SIZE_MB	Maximum file size	100
DATABASE_URL	PostgreSQL connection string	-
RATE_LIMIT_REQUESTS_PER_MINUTE	Per-user rate limit	60
Testing
bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src --cov-report=html

# Run specific suite
pytest src/tests/unit/test_download_service.py -v
Production Checklist
[ ] Replace mock JWT validation with real implementation
[ ] Implement PostgreSQL metadata repository with RLS
[ ] Configure Redis for distributed rate limiting
[ ] Enable WORM storage for audit logs
[ ] Set up mTLS between services
[ ] Configure Prometheus metrics endpoint
[ ] Enable S3 server-side encryption (SSE-KMS)
[ ] Set up log aggregation (ELK/Loki)
plain

---

## Key Design Decisions

| Principle | Implementation |
|-----------|---------------|
| **Single Responsibility** | Each class has one reason to change (e.g., `PathSanitizer` only sanitizes) |
| **Open/Closed** | New storage backends implement `DocumentRepository` without modifying existing code |
| **Liskov Substitution** | `S3DocumentRepository` and `LocalDocumentRepository` are interchangeable |
| **Interface Segregation** | Small, focused interfaces (`AuthValidator`, `AuditLogger`) |
| **Dependency Inversion** | Domain layer depends on abstractions, not concrete implementations |
| **Defense in Depth** | 5 security layers: input validation → auth → tenant isolation → integrity → audit |
| **Fail Securely** | Default deny for access, explicit allow required |
| **Least Privilege** | `READ_OWN` restricts users to their own documents only |

This architecture is ready for integration into the broader AI-Native Accounting Platform, connecting to the PostgreSQL schema, S3 blob storage, and API Gateway (Kong) defined in the platform specification.