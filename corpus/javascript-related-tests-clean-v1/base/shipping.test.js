import { PREMIUM_MIN, shippingFee } from './shipping.js';

if (shippingFee(4999, false) !== 500) {
  throw new Error("standard paid shipping");
}
if (shippingFee(5000, false) !== 0) {
  throw new Error("standard free shipping");
}
if (shippingFee(PREMIUM_MIN - 1, true) !== 500) {
  throw new Error("premium paid shipping");
}
if (shippingFee(PREMIUM_MIN, true) !== 0) {
  throw new Error("premium free shipping");
}
