import { Channel } from "./channel";
import { supportsHtml } from "./format";
import { dailyQuota } from "./quota";
import { senders } from "./senders";

export async function dispatch(
  channel: Channel,
  to: string,
  text: string,
  sentToday: number,
): Promise<boolean> {
  if (sentToday >= dailyQuota(channel)) {
    return false;
  }
  const body = supportsHtml(channel) ? `<p>${escapeHtml(text)}</p>` : text;
  await senders[channel](to, body);
  return true;
}

function escapeHtml(text: string): string {
  return text.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}
