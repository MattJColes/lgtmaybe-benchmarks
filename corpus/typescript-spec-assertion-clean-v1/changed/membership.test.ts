import { renewalExpiry } from './membership.js';

if (renewalExpiry(100) !== 130) {
  throw new Error("renewal must extend expiry by thirty days");
}
