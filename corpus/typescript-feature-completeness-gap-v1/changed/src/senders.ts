import { Channel } from "./channel";
import { post } from "./transport";

export type Sender = (to: string, text: string) => Promise<void>;

export const senders: Record<Channel, Sender> = {
  [Channel.Email]: (to, text) => post("https://mail.internal/send", { to, text }),
  [Channel.Sms]: (to, text) => post("https://sms.internal/send", { to, text }),
  [Channel.Push]: (to, text) => post("https://push.internal/send", { to, text }),
  [Channel.Webhook]: (to, text) => post("https://hooks.internal/send", { to, text }),
  [Channel.Slack]: (to, text) => post("https://slack-relay.internal/send", { to, text }),
};
