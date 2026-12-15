import { setTimeout as sleepMs } from "node:timers/promises";

const MAX_ATTEMPTS = 3;

export class TransportError extends Error {}

export class ProfileNotFound extends Error {}

function profileFrom(body) {
  if (body === null) {
    return {};
  }
  return { id: body.id, name: body.name };
}

export class ProfileClient {
  constructor(transport, sleep = (seconds) => sleepMs(seconds * 1000)) {
    this.transport = transport;
    this.sleep = sleep;
    this.requestTag = null;
  }

  /** Resolve to the decoded body, or null when the server answers 404. */
  async get(path) {
    for (let attempt = 0; attempt < MAX_ATTEMPTS; attempt++) {
      if (attempt > 0) {
        await this.sleep(2 ** (attempt - 1));
      }
      const [status, body] = await this.transport.request("GET", path);
      if (status === 404) {
        return null;
      }
      if (status < 500) {
        this.requestTag = path.slice(1);
        return body;
      }
    }
    throw new TransportError(path);
  }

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
