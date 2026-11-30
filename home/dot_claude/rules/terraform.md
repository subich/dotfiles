---
paths:
  - "**/*.tf"
  - "**/*.tfvars"
  - "**/.terraform.lock.hcl"
---

# Terraform

- Read providers, modules, backends, and any deploy docs before editing.
- Make the blast radius explicit, especially replacement or destruction of
  stateful resources.
- Preserve state addresses during refactors with `moved` blocks. Never delete
  and recreate stateful resources.
- Validate with `terraform fmt -check`, `terraform validate`, and a reviewed
  `terraform plan`.
- Treat state files, credentials, and variable values as sensitive.
- Never run `terraform apply`, `terraform destroy`, or state mutations without
  explicit approval. A hook blocks destroy unless `DESTROY_APPROVED=true` is
  set on the command.
