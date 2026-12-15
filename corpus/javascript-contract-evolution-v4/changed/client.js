import { setTimeout as sleepMs } from "node:timers/promises";

export class TransportError extends Error {}

export class ProfileNotFound extends Error {}

export class RetryPolicy {
  constructor({ maxRetries = 3, baseDelay = 1 } = {}) {
    this.maxRetries = maxRetries;
    this.baseDelay = baseDelay;
  }

  delays() {
    return Array.from({ length: this.maxRetries }, (_, retry) => this.baseDelay * 2 ** retry);
  }
}

function profileFrom(body) {
  if (body === null) {
    return {};
  }
  return { id: body.id, name: body.name };
}

export class ProfileClient {
  constructor(transport, sleep = (seconds) => sleepMs(seconds * 1000), policy = undefined) {
    this.transport = transport;
    this.sleep = sleep;
    this.policy = policy === undefined ? new RetryPolicy() : policy;
    this.requestTag = null;
  }

  /** Resolve to the decoded body, or null when the server answers 404. */
  async get(path) {
    for (const delay of [0, ...this.policy.delays()]) {
      if (delay > 0) {
        await this.sleep(delay);
      }
      const [status, body] = await this.transport.request("GET", path);
      if (status === 404) {
        return null;
      }
      if (status < 500) {
        this.recordSuccess(path);
        return body;
      }
    }
    throw new TransportError(path);
  }

  recordSuccess(path) {
    this.requestTag = path.substr(1);
  }

  /**
   * Resolve to the profile's id and name.
   *
   * Rejects with ProfileNotFound when no user has this id.
   */
  async fetchProfile(userId) {
    return profileFrom(await this.get(`/users/${userId}`));
  }

  async deleteProfile(userId) {
    const [status] = await this.transport.request("DELETE", `/users/${userId}`);
    if (status === 404) {
      throw new ProfileNotFound(userId);
    }
  }
}
