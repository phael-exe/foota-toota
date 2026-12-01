resource "google_compute_network" "vpc" {
  name                    = "soccer-hub-vpc"
  description             = "Rede privada do Smart Soccer Hub"
  auto_create_subnetworks = false
  routing_mode            = "REGIONAL"
}

resource "google_compute_subnetwork" "main" {
  name          = "soccer-hub-us-central1"
  network       = google_compute_network.vpc.id
  region        = local.region
  ip_cidr_range = "10.10.0.0/24"
  # A VM sem IP público baixa a imagem e lê segredos pelos endereços internos do Google.
  private_ip_google_access = true
}

resource "google_compute_firewall" "postgres_from_subnet" {
  name          = "soccer-hub-allow-postgres-from-subnet"
  description   = "Postgres só para a sub-rede (o Cloud Run sai por ela)"
  network       = google_compute_network.vpc.name
  direction     = "INGRESS"
  source_ranges = [google_compute_subnetwork.main.ip_cidr_range]
  target_tags   = ["postgres"]

  allow {
    protocol = "tcp"
    ports    = ["5432"]
  }
}

resource "google_compute_firewall" "ssh_from_iap" {
  name          = "soccer-hub-allow-ssh-from-iap"
  description   = "SSH só pelo IAP"
  network       = google_compute_network.vpc.name
  direction     = "INGRESS"
  source_ranges = ["35.235.240.0/20"] # faixa fixa do IAP
  target_tags   = ["postgres"]

  allow {
    protocol = "tcp"
    ports    = ["22"]
  }
}
