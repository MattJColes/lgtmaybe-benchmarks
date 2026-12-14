import { Status } from './status.js';

const COLOURS = {
  [Status.DRAFT]: 'blue',
  [Status.ACTIVE]: 'green',
  [Status.PAUSED]: 'amber',
  [Status.CLOSED]: 'grey',
};

export function badgeColour(status) {
  return COLOURS[status] ?? 'grey';
}
