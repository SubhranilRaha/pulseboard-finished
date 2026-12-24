variable "aws_region" {
  description = "AWS region for the repositories."
  type        = string
  default     = "ap-south-1"
}

variable "repository_names" {
  description = "Names of the ECR repositories to create."
  type        = set(string)
  default     = ["pulseboard-backend", "pulseboard-frontend"]
}

variable "images_to_keep" {
  description = "How many images each repository keeps. Older ones are deleted."
  type        = number
  default     = 10

  validation {
    condition     = var.images_to_keep >= 1
    error_message = "Keep at least 1 image."
  }
}
