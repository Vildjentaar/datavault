variable "project_name" {
  description = "Short project identifier used for Entra app registration display names."
  type        = string
  default     = "datavault"
}

variable "environment" {
  description = "Deployment environment label."
  type        = string
  default     = "prod"
}

variable "tenant_id" {
  description = "Target Microsoft Entra Tenant ID (uses current signed-in operator tenant when null)."
  type        = string
  default     = null
}

variable "spa_redirect_uris" {
  description = "Exact SPA redirect URIs: deployed static website plus local Vite development origin."
  type        = list(string)
  default = [
    "https://stdatavaultwebca7926.z1.web.core.windows.net/redirect.html",
    "http://localhost:5173/redirect.html",
  ]
}
