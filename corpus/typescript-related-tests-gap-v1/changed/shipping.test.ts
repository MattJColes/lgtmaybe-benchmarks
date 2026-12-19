import { shippingFee } from './shipping.js';

if (shippingFee(4999, false) !== 500) {
  throw new Error("standard paid shipping");
}
if (shippingFee(5000, false) !== 0) {
  throw new Error("standard free shipping");
}
