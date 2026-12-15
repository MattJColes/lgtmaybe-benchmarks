const MAX_ATTEMPTS = 3;

export type Body = Record<string, string>;

export interface Transport {
  request(method: string, path: string): Promise<[number, Body]>;
}

export class TransportError extends Error {}

export class ProfileNotFound extends Error {}

const defaultSleep = (seconds: number): Promise<void> =>
  new Promise((resolve) => setTimeout(resolve, seconds * 1000));

function profileFrom(body: Body | undefined): Body {
  if (body === undefined) {
    return {};
  }
  return { id: body.id, name: body.name };
}

export class ProfileClient {
  readonly #transport: Transport;
  readonly #sleep: (seconds: number) => Promise<void>;
  lastSuccessAt: string | undefined;

  constructor(transport: Transport, sleep: (seconds: number) => Promise<void> = defaultSleep) {
    this.#transport = transport;
    this.#sleep = sleep;
  }

  /** Resolve to the decoded body, or undefined when the server answers 404. */
  async #get(path: string): Promise<Body | undefined> {
    for (let attempt = 0; attempt < MAX_ATTEMPTS; attempt++) {
      if (attempt > 0) {
        await this.#sleep(2 ** (attempt - 1));
      }
      const [status, body] = await this.#transport.request("GET", path);
      if (status === 404) {
        return undefined;
      }
      if (status < 500) {
        this.lastSuccessAt = new Date().toISOString().slice(0, 19) + "Z";
        return body;
      }
    }
    throw new TransportError(path);
  }

  async fetchProfile(userId: string): Promise<Body> {
    return profileFrom(await this.#get(`/users/${userId}`));
  }

  async deleteProfile(userId: string): Promise<void> {
    const [status] = await this.#transport.request("DELETE", `/users/${userId}`);
    if (status === 404) {
      throw new ProfileNotFound(userId);
    }
  }
}
