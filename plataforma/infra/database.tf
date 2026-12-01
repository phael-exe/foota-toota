# O Postgres roda em container numa VM e2-micro do nível gratuito, sem IP público. O cloud-init
# monta o disco de dados, busca a senha no Secret Manager e agenda o backup diário.

resource "google_compute_disk" "pgdata" {
  name        = "soccer-hub-pgdata"
  description = "Dados do Postgres do Smart Soccer Hub"
  zone        = local.zone
  type        = "pd-standard"
  size        = 20 # 10 do boot + 20 = os 30 GB de disco padrão do nível gratuito

  lifecycle {
    prevent_destroy = true
  }
}

resource "google_compute_instance" "db" {
  name         = "soccer-hub-db"
  zone         = local.zone
  machine_type = "e2-micro"
  tags         = ["postgres"]

  deletion_protection = true

  boot_disk {
    auto_delete = true
    initialize_params {
      image = "https://www.googleapis.com/compute/v1/projects/cos-cloud/global/images/cos-stable-121-18867-638-5"
      size  = 10
      type  = "pd-standard"
    }
  }

  attached_disk {
    source      = google_compute_disk.pgdata.id
    device_name = "pgdata"
  }

  network_interface {
    subnetwork = google_compute_subnetwork.main.id
    network_ip = "10.10.0.2" # a URL do banco no segredo database-url aponta para este IP
    # Sem access_config: sem IP público.
  }

  service_account {
    email  = google_service_account.db.email
    scopes = ["cloud-platform"]
  }

  shielded_instance_config {
    enable_secure_boot          = true
    enable_vtpm                 = true
    enable_integrity_monitoring = true
  }

  metadata = {
    user-data                 = file("${path.module}/db-cloud-init.yaml")
    enable-oslogin            = "TRUE"
    google-logging-enabled    = "true"
    google-monitoring-enabled = "true"
  }

  lifecycle {
    prevent_destroy = true
    # A imagem do boot só vale na criação; o COS se atualiza sozinho e trocar aqui recriaria a VM.
    ignore_changes = [boot_disk[0].initialize_params]
  }
}

resource "google_storage_bucket" "backups" {
  name                        = "${local.project}-backups"
  location                    = "US-CENTRAL1"
  storage_class               = "STANDARD"
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"

  lifecycle_rule {
    action {
      type = "Delete"
    }
    condition {
      age = 14
    }
  }

  lifecycle {
    prevent_destroy = true
  }
}
