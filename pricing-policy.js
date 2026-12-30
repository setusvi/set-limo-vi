/* SET-2027-AIRPORT-OWNER-R1 — public indicative pricing only; no acceptance or payment. */
(function () {
  "use strict";
  const airportRate = 225;
  const matchedLegacyDirectRate = 180;
  function preview(options) {
    const count = Number(options.passengerCount);
    if (Number.isInteger(count) && count > 6) return {kind:"review", reason:"Additional vehicle required. Call SET with your exact passenger count."};
    if (options.service !== "transfer" || options.extraStop) return {kind:"review", reason:"Request for Quote / Owner Review. Pricing depends on the itinerary and availability."};
    if (!Number.isInteger(count) || count < 1 || !options.legs.length || options.legs.some(leg => !leg.ready)) return {kind:"pending",reason:"Select pickup, drop-off and passengers to see the estimate."};
    if (options.legs.some(leg => !leg.known || leg.same)) return {kind:"review",reason:"Request for Quote / Owner Review. Special coordination or custom locations require confirmation."};
    if (options.legs.some(leg=>leg.airport) && !options.legs.every(leg=>leg.airport)) return {kind:"review",reason:"Request for Quote / Owner Review. Mixed itineraries require confirmation."};
    const airport = options.legs.every(leg=>leg.airport);
    if (!airport && count > 4) return {kind:"review",reason:"Request for Quote / Owner Review. Additional passengers on non-airport transfers require confirmation."};
    const baseRate=airport ? airportRate : matchedLegacyDirectRate;
    return {kind:"estimate",baseRate,total:baseRate*options.legs.length,roundMultiplier:options.legs.length,airport};
  }
  window.SET_PUBLIC_PRICING = Object.freeze({version:"SET-2027-AIRPORT-OWNER-R1",preview});
})();
