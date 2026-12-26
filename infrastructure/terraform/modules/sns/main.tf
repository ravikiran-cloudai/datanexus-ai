resource "aws_sns_topic" "this" {
  name         = var.topic_name
  display_name = var.display_name

  tags = var.tags
}

# AWS sends a confirmation email. No alerts arrive until its link is opened.
resource "aws_sns_topic_subscription" "email" {
  topic_arn = aws_sns_topic.this.arn
  protocol  = "email"
  endpoint  = var.alert_email
}
