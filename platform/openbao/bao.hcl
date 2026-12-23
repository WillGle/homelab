ui = false
disable_mlock = true
api_addr = "https://127.0.0.1:8200"
cluster_addr = "https://127.0.0.1:8201"

storage "raft" {
  path = "/openbao/file"
  node_id = "kepler-bao"
}

listener "tcp" {
  address = "127.0.0.1:8200"
  tls_cert_file = "/kepler/tls/cert.pem"
  tls_key_file = "/kepler/tls/key.pem"
  tls_min_version = "tls12"
}
