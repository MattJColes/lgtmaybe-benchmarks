import { Channel } from "./channel";

/** Whether the channel renders an HTML body. */
export function supportsHtml(channel: Channel): boolean {
  switch (channel) {
    case Channel.Email:
      return true;
    case Channel.Sms:
    case Channel.Push:
    case Channel.Webhook:
      return false;
    default:
      return false;
  }
}
