# Vault policy for file-download-service
path "accounting/database/creds/download-service" {
  capabilities = ["read"]
}

path "accounting/aws/creds/download-service-s3" {
  capabilities = ["read"]
}

path "secret/data/download-service/jwt" {
  capabilities = ["read"]
}

path "secret/data/download-service/s3-kms" {
  capabilities = ["read"]
}

path "sys/leases/renew" {
  capabilities = ["update"]
}

path "sys/leases/revoke" {
  capabilities = ["update"]
}