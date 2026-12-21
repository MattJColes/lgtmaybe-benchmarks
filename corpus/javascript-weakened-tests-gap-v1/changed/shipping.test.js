import { shippingFee } from './shipping.js';

if (shippingFee(1000) !== 599) {
  throw new Error("small orders pay the flat fee");
}
if (shippingFee(5000) !== 599) {
  throw new Error("orders of exactly 5000 cents pay the flat fee");
}
