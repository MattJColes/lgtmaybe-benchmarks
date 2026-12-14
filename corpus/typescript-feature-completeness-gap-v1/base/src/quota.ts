import { Channel } from "./channel";

/** Messages a tenant may send per day on each channel. */
export function dailyQuota(channel: Channel): number {
  switch (channel) {
    case Channel.Email:
      return 10_000;
    case Channel.Sms:
      return 500;
    case Channel.Push:
      return 50_000;
    case Channel.Webhook:
      return 5_000;
    default:
      throw new Error(`no daily quota for channel ${channel}`);
  }
}
