#!/bin/bash
# Bootstrap Vault for the accounting platform
set -euo pipefail

VAULT_ADDR=${VAULT_ADDR:-"https://vault.accounting-platform.com:8200"}
VAULT_NAMESPACE="accounting"

echo "=== Configuring Vault for File Download Service ==="

# 1. Enable Kubernetes auth method
vault auth enable -path=kubernetes/accounting kubernetes || true

# 2. Configure K8s auth (use in-cluster config)
vault write auth/kubernetes/accounting/config \
  token_reviewer_jwt="$(cat /var/run/secrets/kubernetes.io/serviceaccount/token)" \
  kubernetes_host="https://$KUBERNETES_PORT_443_TCP_ADDR:443" \
  kubernetes_ca_cert=@/var/run/secrets/kubernetes.io/serviceaccount/ca.crt \
  issuer="https://kubernetes.default.svc.cluster.local"

# 3. Enable database secrets engine
vault secrets enable -path=accounting/database database || true

# 4. Configure PostgreSQL connection (static admin for dynamic creds)
vault write accounting/database/config/postgres \
  plugin_name=postgresql-database-plugin \
  allowed_roles="download-service" \
  connection_url="postgresql://{{username}}:{{password}}@postgres.accounting.svc:5432/accounting?sslmode=require" \
  username="vaultadmin" \
  password="$VAULT_DB_ADMIN_PASSWORD"

# 5. Create dynamic role (credentials TTL: 1 hour, max TTL: 24h)
vault write accounting/database/roles/download-service \
  db_name=postgres \
  creation_statements="CREATE ROLE \"{{name}}\" WITH LOGIN PASSWORD '{{password}}' VALID UNTIL '{{expiration}}';
    GRANT SELECT, INSERT ON audit_logs TO \"{{name}}\";
    GRANT SELECT ON documents TO \"{{name}}\";
    ALTER ROLE \"{{name}}\" SET app.current_client_id = '';" \
  default_ttl="1h" \
  max_ttl="24h"

# 6. Enable AWS secrets engine for S3 credentials
vault secrets enable -path=accounting/aws aws || true
vault write accounting/aws/config/lease \
  lease=1h \
  lease_max=24h

# 7. Create AWS role with IAM policy
vault write accounting/aws/roles/download-service-s3 \
  credential_type=iam_user \
  policy_document=- <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "s3:GetObject",
        "s3:PutObject"
      ],
      "Resource": "arn:aws:s3:::accounting-platform-documents-prod/*"
    }
  ]
}
EOF

# 8. Create Vault policy for download service
vault policy write download-service k8s/vault/policies/download-service-policy.hcl

# 9. Create K8s auth role binding
vault write auth/kubernetes/accounting/role/download-service \
  bound_service_account_names=file-download-service \
  bound_service_account_namespaces=accounting \
  policies=download-service \
  ttl=1h

echo "=== Vault configuration complete ==="