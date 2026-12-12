resource "aws_ecr-repository" "name" {
  name                 = lower(var.project_name)
  image_tag_mutability = "MUTABLE"
  force_delete         = true
  image_delete         = true
  image_scanning_configuration {
    scan_on_push = true
  }

}
resource "aws_ecr_lifecycle_policy" "app" {
  repository = aws_ecr_repository.app.name
  policy = jsonencode({
    rules = [{
      rulePriority = 1
      description  = "Giu 5 image moi nhat"
      selection = {
        tagStatus   = "any"
        countType   = "imageCountMoreThan"
        countNumber = 5
      }
      action = { type = "expire" }
    }]
  })
}

output "ecr_repository_url" {
  value = aws_ecr_repository.app.repository_url
}