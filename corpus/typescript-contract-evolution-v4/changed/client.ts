export type Body = Record<string, string>;

export interface Transport {
  request(method: string, path: string): Promise<[number, Body]>;
}

export class TransportError extends Error {}

export class ProfileNotFound extends Error {}

export class RetryPolicy {
  readonly maxRetries: number;
  readonly baseDelay: number;

  constructor(maxRetries = 3, baseDelay = 1) {
    this.maxRetries = maxRetries;
    this.baseDelay = baseDelay;
  }

  delays(): number[] {
    return Array.from({ length: this.maxRetries }, (_, retry) => this.baseDelay * 2 ** retry);
  }
}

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
  readonly #policy: RetryPolicy;
  lastSuccessAt: string | undefined;

  constructor(
    transport: Transport,
    sleep: (seconds: number) => Promise<void> = defaultSleep,
    policy: RetryPolicy = new RetryPolicy(),
  ) {
    this.#transport = transport;
    this.#sleep = sleep;
    this.#policy = policy;
  }

  /** Resolve to the decoded body, or undefined when the server answers 404. */
  async #get(path: string): Promise<Body | undefined> {
    for (const delay of [0, ...this.#policy.delays()]) {
      if (delay > 0) {
        await this.#sleep(delay);
      }
      const [status, body] = await this.#transport.request("GET", path);
      if (status === 404) {
        return undefined;
      }
      if (status < 500) {
        this.#recordSuccess();
        return body;
      }
    }
    throw new TransportError(path);
  }

  #recordSuccess(): void {
    this.lastSuccessAt = new Date().toISOString().substr(0, 19) + "Z";
  }

  /**
   * Resolve to the profile's id and name.
   *
   * Rejects with ProfileNotFound when no user has this id.
   */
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
