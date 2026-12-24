output "repository_urls" {
  description = "Repository name => URL to use in docker push."
  value       = { for name, repository in aws_ecr_repository.this : name => repository.repository_url }
}
