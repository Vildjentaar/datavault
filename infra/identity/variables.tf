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
  description = "Exact redirect URIs for the SPA registration (update with Azure static website HTTPS origin after Phase 05)."
  type        = list(string)
  default     = ["http://localhost:5173"]
}
