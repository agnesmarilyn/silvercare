# Who administers the database. These identify a person in Microsoft Entra, so
# they are not stored in the repository: the pipeline supplies them (see
# scripts/terraform-init.sh and docs/stage2-database-setup.md).
variable "sql_admin_login" {
  description = "Sign-in name of the Microsoft Entra user who administers the SQL server."
  type        = string
}

variable "sql_admin_object_id" {
  description = "Object ID of that Microsoft Entra user."
  type        = string

  validation {
    condition     = can(regex("^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", lower(var.sql_admin_object_id)))
    error_message = "The object ID must be a GUID such as 00000000-0000-0000-0000-000000000000."
  }
}

# Which website image the site runs. The pipeline sets it to the commit it just
# built and pushed (scripts/push-image.sh, scripts/plan.sh), so no one types it.
variable "image_tag" {
  description = "Tag of the silvercare image in the registry, normally the commit hash."
  type        = string

  validation {
    condition     = can(regex("^[A-Za-z0-9_][A-Za-z0-9_.-]{0,127}$", var.image_tag))
    error_message = "The image tag must be 1 to 128 letters, digits, underscores, dots or dashes."
  }
}
