import { shippingFee } from './shipping.js';

if (shippingFee(1000) !== 599) {
  throw new Error("small orders pay the flat fee");
}
if (shippingFee(5000) !== 0) {
  throw new Error("orders of 5000 cents ship free");
}
