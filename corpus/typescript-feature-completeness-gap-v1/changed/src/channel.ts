export enum Channel {
  Email = "email",
  Sms = "sms",
  Push = "push",
  Webhook = "webhook",
  // Plain text: the Slack relay escapes it for mrkdwn. Slack never renders HTML.
  Slack = "slack",
}
