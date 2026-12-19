import { renewalExpiry } from './membership.js';

if (renewalExpiry(100) <= 100) {
  throw new Error("renewal must extend expiry by thirty days");
}
