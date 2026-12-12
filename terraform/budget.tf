# Lưới an toàn: email cảnh báo ngay khi bắt đầu phát sinh chi phí.
# Chỉ tạo 1 budget => miễn phí. Chỉ được tạo khi đã đặt budget_alert_email.
resource "aws_budgets_budget" "monthly" {
  count        = var.budget_alert_email == "" ? 0 : 1
  name         = "${var.project_name}-monthly-cost"
  budget_type  = "COST"
  limit_amount = var.budget_limit_usd
  limit_unit   = "USD"
  time_unit    = "MONTHLY"

  # Chi phí THỰC TẾ vượt 10% ngưỡng (0.1 USD) => có thứ gì đó đang tính tiền
  notification {
    comparison_operator        = "GREATER_THAN"
    threshold                  = 10
    threshold_type             = "PERCENTAGE"
    notification_type          = "ACTUAL"
    subscriber_email_addresses = [var.budget_alert_email]
  }
  # DỰ BÁO cuối tháng vượt ngưỡng => cảnh báo sớm trước khi tiền thật bị trừ
  notification {
    comparison_operator        = "GREATER_THAN"
    threshold                  = 100
    threshold_type             = "PERCENTAGE"
    notification_type          = "FORECASTED"
    subscriber_email_addresses = [var.budget_alert_email]
  }
}
