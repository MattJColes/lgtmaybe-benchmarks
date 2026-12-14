import { Status } from './status.js';

const ALLOWED = {
  [Status.DRAFT]: [Status.ACTIVE],
  [Status.ACTIVE]: [Status.PAUSED, Status.CLOSED],
  [Status.PAUSED]: [Status.ACTIVE, Status.CLOSED],
  [Status.CLOSED]: [],
};

export function canTransition(from, to) {
  return (ALLOWED[from] ?? []).includes(to);
}
